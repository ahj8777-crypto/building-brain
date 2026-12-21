"""매매사례 한 건의 칼럼용 근거 자료를 뽑는다.

  python3 tools/column/comps.py "서울특별시 강남구 역삼동 766-15"   (주소로 찾기)
  python3 tools/column/comps.py --list 20                          (칼럼 후보 목록)

출력(JSON):
  case    : 매매사례(site/sales.json) 원자료
  deal    : 국토교통부 실거래(site/deals.csv)에서 같은 거래로 보이는 행 (용도지역·주용도·건축년도·계약일·연면적)
  floors  : 건축물대장 지상층수(site/jibun.csv에 있을 때)
  dong    : 같은 동 상업·업무용 최근 3년 거래 수, 대지 평당가 중앙값, 연도별 중앙값
  gu      : 같은 구 상업·업무용 최근 12개월 대지 평당가 중앙값
  near    : 같은 동에서 대지면적이 비슷한 최근 3년 거래 6건(지번은 실거래 공개 그대로 가려짐)
"""
import csv, json, os, statistics, sys
from datetime import date

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "site")
PY = 3.305785


def load():
    sales = json.load(open(os.path.join(ROOT, "sales.json"), encoding="utf-8"))["items"]
    with open(os.path.join(ROOT, "deals.csv"), encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        next(r), next(r)
        deals = [x for x in r if len(x) >= 12 and x[1] not in ("단독", "다가구")]
    jib = {}
    with open(os.path.join(ROOT, "jibun.csv"), encoding="utf-8-sig", newline="") as f:
        for x in csv.DictReader(f):
            jib[x["거래키"]] = x
    return sales, deals, jib


def num(s):
    try:
        return float(str(s).replace(",", ""))
    except ValueError:
        return 0.0


def unit(d):  # 대지 평당가(만원)
    L = num(d[6]) / PY
    return num(d[7]) / L if L else 0


def info(case, deals, jib):
    parts = case["a"].replace("서울특별시 ", "").split()
    gu, dong = parts[0], parts[1]
    sgg = f"서울특별시 {gu} {dong}"
    price = case["p"] * 10000
    land = case.get("L", 0) * PY
    deal = None
    for d in deals:
        if d[0] == sgg and abs(num(d[7]) - price) <= price * 0.01 and (not land or abs(num(d[6]) - land) <= land * 0.03):
            deal = d
            break
    floors = None
    if deal:
        key = "|".join([deal[0], deal[2], deal[8], deal[9], deal[7], deal[6]])
        j = jib.get(key)
        if j and j.get("지상층수"):
            floors = j["지상층수"]
    now = date.today()
    ym3 = f"{now.year - 3}{now.month:02d}"
    ym1 = f"{now.year - 1}{now.month:02d}"
    same = [d for d in deals if d[0] == sgg and d[8] >= ym3 and unit(d) > 0]
    by_year = {}
    for d in deals:
        if d[0] == sgg and d[8] >= f"{now.year - 5}01" and unit(d) > 0:
            by_year.setdefault(d[8][:4], []).append(unit(d))
    gu_rows = [unit(d) for d in deals if d[0].startswith(f"서울특별시 {gu} ") and d[8] >= ym1 and unit(d) > 0]
    near = sorted([d for d in same if d is not deal], key=lambda d: abs(num(d[6]) - land))[:6]
    near.sort(key=lambda d: d[8] + d[9].zfill(2), reverse=True)
    row = lambda d: {"계약": f"{d[8][:4]}.{d[8][4:]}", "지번": d[2], "용도지역": d[3], "주용도": d[4],
                     "대지평": round(num(d[6]) / PY, 1), "연면적평": round(num(d[5]) / PY, 1),
                     "금액억": round(num(d[7]) / 10000, 2), "대지평당만원": round(unit(d)), "건축년도": d[10]}
    med = lambda a: round(statistics.median(a)) if a else None
    geo = {}
    with open(os.path.join(ROOT, "geo.csv"), encoding="utf-8-sig", newline="") as f:
        for x in csv.reader(f):
            geo[x[0]] = x[1:3]
    ll = geo.get(case["a"].split(",")[0].split(" 외")[0].strip())
    return {
        "case": case,
        "lat": float(ll[0]) if ll else None, "lng": float(ll[1]) if ll else None,
        "deal": row(deal) | {"계약일": deal[9], "거래유형": deal[11]} if deal else None,
        "floors": floors,
        "dong": {"이름": dong, "최근3년건수": len(same), "대지평당중앙값": med([unit(d) for d in same]),
                 "연도별중앙값": {y: [len(v), med(v)] for y, v in sorted(by_year.items())}},
        "gu": {"이름": gu, "최근12개월건수": len(gu_rows), "대지평당중앙값": med(gu_rows)},
        "near": [row(d) for d in near],
        "출처": "국토교통부 실거래가 공개시스템(상업·업무용 매매), 건축물대장, 빌딩브레인 매매사례 조사",
    }


def main():
    sales, deals, jib = load()
    if sys.argv[1:2] == ["--list"]:
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        done = set()
        p = os.path.join(ROOT, "columns.json")
        if os.path.exists(p):
            done = {c["addr"] for c in json.load(open(p, encoding="utf-8"))}
        for c in list(reversed(sales))[:400]:
            if c["a"] in done or not c.get("L"):
                continue
            print(c["w"], c["a"], c["n"], f'{c["p"]}억', f'대지 {c["L"]}평', f'평당 {c.get("u")}만', "추정가" if c.get("e") else "")
            n -= 1
            if not n:
                break
        return
    addr = " ".join(sys.argv[1:])
    case = next((c for c in sales if c["a"] == addr or addr in c["a"]), None)
    if not case:
        sys.exit("sales.json에서 그 주소를 찾지 못했습니다")
    print(json.dumps(info(case, deals, jib), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
