"""가려진 실거래 지번(예: 4**)을 건축물대장과 맞춰 실제 지번을 찾는다.

국토교통부 실거래 자료는 지번 앞자리만 보여준다. 같은 동 건축물대장(표제부)에서
  ① 본번 자릿수와 앞자리가 같고
  ② 대지면적이 거의 같고(±1% 또는 ±1㎡)
  ③ 연면적(±3%)·사용승인연도(건축년도)·건축물주용도가 모두 맞는
필지를 먼저 찾는다. 그런 필지가 없으면 연면적 또는 준공연도 중 하나만
맞는 필지로 넓혀 후보를 남긴다. 후보가 여러 곳이면 도로명, 주건축물 사용승인연도,
용도지역, 주용도, 층수 타당성(연면적÷층수가 대지면적을 넘지 않는지),
주차 타당성(연면적 대비 주차대수가 과하지 않은지) 순으로 좁힌다.
그래도 없으면 강한 조건만으로 단계를 넓힌다: ① 여러 필지 거래(연면적·연도·
주용도·용도지역이 정확히 맞고 대지면적이 대표 필지보다 큰 경우)
② 증축 등으로 연면적이 달라진 경우(대지·연도·주용도·용도지역 정확 일치,
연면적 ±10%) ③ 건축년도가 사용승인연도와 1년 어긋난 경우
(대지·연면적 소수점 일치, 주용도·용도지역 일치).
실거래 자료에는 층수·주차대수가 없어 직접 대조는 못 하므로, 이 둘은
후보를 버리는 기준이 아니라 여러 후보 중 맞는 쪽을 고르는 기준으로만 쓴다.
후보가 하나면 '대장 일치', 여러 개면 후보 수를 남긴다.
상업·업무용 거래에만 적용한다. 단독·다가구(주거)는 동까지만 공개한다.

입력: site/deals.csv, site/dong.geojson   출력: site/jibun.csv
건축물대장은 동 단위로 data/bld/<법정동코드>.json 에 저장해 두고 30일마다 새로 받는다.
인증키는 환경변수 DATA_GO_KR_KEY (실거래와 같은 공공데이터포털 키)로만 받는다.
"""
import csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("BLD_BASE", "https://apis.data.go.kr/1613000/BldRgstHubService")
CACHE = os.path.join(ROOT, "data", "bld")
DEALS = os.path.join(ROOT, "site", "deals.csv")
OUT = os.path.join(ROOT, "site", "jibun.csv")
ROWS, MAX_AGE = int(os.environ.get("BLD_ROWS", "100")), 30 * 86400
BUDGET = int(os.environ.get("BLD_BUDGET", "8000"))  # 한 번 실행에 쓸 최대 호출 수 (하루 한도 10,000)
calls = 0


class Fatal(Exception):
    pass


def get(key, code, page):
    global calls
    calls += 1
    q = urllib.parse.urlencode({"serviceKey": key, "sigunguCd": code[:5], "bjdongCd": code[5:], "platGbCd": "0",
                                "numOfRows": ROWS, "pageNo": page, "_type": "json"})
    why = ""
    for n in range(4):
        if n:
            time.sleep(2 ** n)
        try:
            req = urllib.request.Request(f"{HOST}/getBrTitleInfo?{q}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            d = json.loads(raw)
        except urllib.error.HTTPError as e:
            why = f"HTTP {e.code}"
            if e.code == 429:
                raise Fatal("하루 호출 한도(10,000회)를 다 썼습니다. 내일 이어서 받습니다.")
            if e.code in (401, 403):
                raise Fatal(f"{why}: 건축물대장정보 서비스 활용신청이 아직 승인되지 않았거나 키가 다릅니다.")
            continue
        except (OSError, ValueError) as e:
            why = type(e).__name__
            continue
        h = d.get("response", {}).get("header", {})
        rc = str(h.get("resultCode", ""))
        if rc and set(rc) == {"0"}:
            b = d["response"].get("body", {})
            it = (b.get("items") or {}).get("item") or []
            return (it if isinstance(it, list) else [it]), int(b.get("totalCount") or 0)
        why = f"응답코드 {rc}"
        if rc in ("20", "22", "30", "31", "32"):
            raise Fatal(why)
    raise RuntimeError(f"{code} {page}쪽 실패 ({why})")


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def parcels(items):
    """표제부 여러 동(棟)을 필지(본번-부번) 단위로 묶는다."""
    out = {}
    for it in items:
        bun, ji = int(num(it.get("bun"))), int(num(it.get("ji")))
        if not bun:
            continue
        p = out.setdefault(f"{bun}-{ji}", {"bun": bun, "ji": ji, "plat": 0, "tot": 0, "yr": [], "nm": "", "fl": 0, "ug": 0, "arch": 0, "pkng": 0, "yr_main": 0, "use": "", "zone": "", "road": ""})
        p["plat"] = max(p["plat"], num(it.get("platArea")))
        p["tot"] += num(it.get("totArea"))
        p["arch"] += num(it.get("archArea"))
        p["pkng"] += int(num(it.get("totPkngCnt")))
        y = str(it.get("useAprDay") or "")[:4]
        if y.isdigit():
            p["yr"].append(int(y))
        if num(it.get("totArea")) >= p.get("_big", 0):
            p["_big"] = num(it.get("totArea"))
            p["nm"] = (it.get("bldNm") or "").strip()
            p["fl"] = int(num(it.get("grndFlrCnt")))
            p["ug"] = int(num(it.get("ugrndFlrCnt")))
            p["yr_main"] = int(y) if y.isdigit() else 0
            p["use"] = (it.get("mainPurpsCdNm") or "").strip()
            p["zone"] = (it.get("jiyukCdNm") or "").strip()
            # 새주소(도로명주소)에서 도로명만 뽑는다. 실거래 자료의 도로명과 대조한다.
            toks = (it.get("newPlatPlc") or "").split()
            p["road"] = next((t for t in toks if re.search(r"(로|길)$", t)), "")
    for p in out.values():
        p.pop("_big", None)
    return list(out.values())


def load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def dong(key, code):
    path = os.path.join(CACHE, f"{code}.json")
    old = load(path)
    # 도로명 필드가 없는 옛 보관본은 한 번 새로 받아 도로명 대조를 바로 켠다 (호출 한도 안에서는 거래 많은 동부터).
    has_road = bool(old and (not old["p"] or "road" in old["p"][0]))
    if old and has_road and time.time() - old["t"] < MAX_AGE + (int(code[-5:-2]) % 10) * 86400:  # 갱신일을 동마다 흩어 놓는다
        return old["p"]
    items, total, page = [], None, 1
    while total is None or len(items) < total:
        if calls >= BUDGET:
            return old["p"] if old else None
        got, total = get(key, code, page)
        if not got:
            break
        items += got
        page += 1
    ps = parcels(items)
    os.makedirs(CACHE, exist_ok=True)
    tmp = path + ".tmp"
    json.dump({"t": time.time(), "p": ps}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)
    return ps


def near(a, b, pct, absol=0.0):
    return a > 0 and b > 0 and abs(a - b) <= max(absol, b * pct)


def use_match(deal_use, ledger_use):
    def norm(s):
        return re.sub(r"[\s·]", "", (s or "")).replace("시설", "")
    a, b = norm(deal_use), norm(ledger_use)
    return bool(a and b and a == b)


def zone_match(deal_zone, ledger_zone):
    """실거래는 '제3종일반주거', 대장은 '제3종일반주거지역'으로 적혀 접미사를 떼고 맞춘다."""
    def norm(s):
        return re.sub(r"[\s·]", "", (s or "")).removesuffix("지역")
    a, b = norm(deal_zone), norm(ledger_zone)
    return bool(a and b and a == b)


def floor_plausible(p, land, floor):
    """층수 타당성: 평균 층면적(연면적÷지상+지하층수)이 대지면적을 크게 넘으면 불가능하다."""
    fl = (p.get("fl") or 0) + (p.get("ug") or 0)
    if not fl or not land or not floor:
        return True  # 정보가 없으면 버리지 않는다
    return floor / fl <= land * 1.1


def parking_plausible(p, floor, year):
    """주차 타당성: 연면적 대비 주차대수가 과하거나, 큰 신축인데 0대면 의심한다."""
    pk = p.get("pkng")
    if pk is None or not floor:
        return True
    if pk > max(20, floor / 25):
        return False
    if pk == 0 and year >= 2000 and floor >= 2000:
        return False
    return True


def narrow(cands, land, floor, year, use, zone, road=""):
    """후보가 여러 곳일 때만, 맞는 쪽 부분집합이 있으면 그쪽으로 좁힌다. 전부 탈락하면 원래 후보 유지."""
    steps = [
        lambda p: bool(road and p.get("road") and road.strip() == p["road"]),
        lambda p: bool(year and p.get("yr_main") == year),
        lambda p: bool(year and year in p.get("yr", [])),
        lambda p: zone_match(zone, p.get("zone", "")),
        lambda p: use_match(use, p.get("use", "")),
        lambda p: floor_plausible(p, land, floor),
        lambda p: parking_plausible(p, floor, year),
    ]
    for step in steps:
        if len(cands) <= 1:
            break
        sub = [p for p in cands if step(p)]
        if sub:
            cands = sub
    return cands


def match(mask, land, floor, year, use, ps, zone="", road=""):
    m = re.fullmatch(r"(\d)(\**)", mask.strip())
    if not m:
        return []
    head, width = m.group(1), 1 + len(m.group(2))
    same_bun = [p for p in ps if len(str(p["bun"])) == width and str(p["bun"])[0] == head]
    c = [p for p in same_bun if near(p["plat"], land, 0.01, 1)]

    def zone_ok(p):
        return not zone or zone in ("기타", "용도미지정") or not p.get("zone") or zone_match(zone, p["zone"])

    def road_ok(p):
        return not road or not p.get("road") or road.strip() == p["road"]

    exact = [p for p in c
             if land and abs(p["plat"] - land) <= 0.01
             and floor and abs(p["tot"] - floor) <= 0.01
             and (not year or year in p["yr"])
             and (not use or use_match(use, p.get("use", "")))
             and zone_ok(p) and road_ok(p)]
    if exact:
        return narrow(exact, land, floor, year, use, zone, road)
    strict = [p for p in c
              if (not floor or near(p["tot"], floor, 0.03, 1))
              and (not year or year in p["yr"])
              and (not use or use_match(use, p.get("use", "")))]
    if strict:
        return narrow(strict, land, floor, year, use, zone, road)
    # 여기부터는 대지면적이 어긋나 표시 없음이 되던 건을 강한 조건으로만 되살린다.
    # ① 여러 필지 거래: 실거래 대지면적은 필지 합계라 대표 필지보다 크다.
    #    연면적 소수점·연도·주용도·용도지역·도로명이 모두 맞아야 한다.
    multi = [p for p in same_bun
             if land and floor and year and use
             and abs(p["tot"] - floor) <= 0.01
             and year in p["yr"] and (use == "기타" or use_match(use, p.get("use", "")))
             and zone_ok(p) and road_ok(p)
             and land * 0.3 <= p["plat"] < land * 0.99]
    if multi:
        return narrow(multi, land, floor, year, use, zone, road)
    # ② 증축·일부 멸실: 대지 소수점·연도·주용도·용도지역·도로명이 맞고 연면적만 ±10% 안.
    changed = [p for p in c
               if land and floor and year and use
               and abs(p["plat"] - land) <= 0.01
               and near(p["tot"], floor, 0.10, 1)
               and year in p["yr"] and (use == "기타" or use_match(use, p.get("use", "")))
               and zone_ok(p) and road_ok(p)]
    if changed:
        return narrow(changed, land, floor, year, use, zone, road)
    # ③ 건축년도가 사용승인연도와 1년 어긋난 경우: 대지·연면적 소수점과 주용도·용도지역·도로명 일치.
    year_off = [p for p in c
                if land and floor and year and use
                and abs(p["plat"] - land) <= 0.01
                and abs(p["tot"] - floor) <= 0.01
                and any(abs(y - year) == 1 for y in p["yr"])
                and (use == "기타" or use_match(use, p.get("use", "")))
                and zone_ok(p) and road_ok(p)]
    if year_off:
        return narrow(year_off, land, floor, year, use, zone, road)
    good = [p for p in c if near(p["tot"], floor, 0.03, 1) or (year and year in p["yr"])]
    if good:
        return narrow(good, land, floor, year, use, zone, road)
    return [] if floor or year else narrow(c, land, floor, year, use, zone, road)


def deal_key(r):
    return "|".join([r[0], r[2], r[8], r[9], r[7], r[6]])


def main():
    key = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if not key:
        print("DATA_GO_KR_KEY 가 없어 지번 확인을 건너뜁니다.")
        return
    codes = {}
    for f in json.load(open(os.path.join(ROOT, "site", "dong.geojson"), encoding="utf-8"))["features"]:
        p = f["properties"]
        codes[(p["gu"], p["dong"])] = p["code"]
    rows = list(csv.reader(open(DEALS, encoding="utf-8")))[2:]
    work = {}
    for r in rows:
        if r[1] != "일반":
            continue
        s = r[0].split()
        c = codes.get((s[1], s[2])) if len(s) > 2 else None
        if c:
            work.setdefault(c, []).append(r)
    # 거래가 많은 동부터 받는다 (호출 한도에 걸려도 많이 맞추도록)
    order = sorted(work, key=lambda c: -len(work[c]))
    cache = {}
    try:
        with ThreadPoolExecutor(8) as ex:
            for c, ps in zip(order, ex.map(lambda c: dong(key, c), order)):
                cache[c] = ps
    except (Fatal, RuntimeError) as e:
        print(f"::warning::{e} 지금까지 받은 건축물대장으로 대조합니다.")
        cache = {c: (load(os.path.join(CACHE, f"{c}.json")) or {}).get("p") for c in order}
    out, one, many = [], 0, 0
    for c, rs in work.items():
        ps = cache.get(c)
        if not ps:
            continue
        for r in rs:
            yr = int(r[10]) if r[10].isdigit() and int(r[10]) > 1900 else 0
            hit = match(r[2], num(r[6]), num(r[5]), yr, r[4], ps, r[3], r[12] if len(r) > 12 else "")
            if not hit:
                continue
            if len(hit) == 1:
                p = hit[0]
                one += 1
                out.append([deal_key(r), f"{p['bun']}" + (f"-{p['ji']}" if p["ji"] else ""), 1, p["nm"], p["fl"], p["use"]])
            elif len(hit) <= 5:
                many += 1
                out.append([deal_key(r), " / ".join(f"{p['bun']}" + (f"-{p['ji']}" if p["ji"] else "") for p in hit), len(hit), "", "", ""])
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["거래키", "지번", "후보수", "건물명", "지상층수", "대장주용도"])
        w.writerows(sorted(out))
    os.replace(tmp, OUT)
    n = sum(len(v) for v in work.values())
    print(f"상업·업무용 {n}건 중 지번 확정 {one}건, 후보 2~5곳 {many}건 (호출 {calls}회)")


if __name__ == "__main__":
    try:
        main()
    except (Fatal, RuntimeError) as e:
        print(f"::warning::지번 확인 중단: {e}")
