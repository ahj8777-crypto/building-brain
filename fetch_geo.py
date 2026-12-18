"""건축물대장과 맞춘 지번(site/jibun.csv, 후보 1곳)을 카카오 주소 검색으로 좌표로 바꾼다.

출력: site/geo.csv (주소, 위도, 경도). 한 번 찾은 좌표는 data/geo.json에 남겨 다시 묻지 않는다.
인증키는 환경변수 KAKAO_REST_KEY로만 받는다. 키가 없으면 아무것도 하지 않는다.
"""
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
JIBUN = os.path.join(ROOT, "site", "jibun.csv")
SALES = os.path.join(ROOT, "site", "sales.json")  # 매매사례 주소도 함께 좌표로 바꾼다
OUT = os.path.join(ROOT, "site", "geo.csv")
CACHE = os.path.join(ROOT, "data", "geo.json")
API = os.environ.get("KAKAO_BASE", "https://dapi.kakao.com") + "/v2/local/search/address.json"
BUDGET = int(os.environ.get("GEO_BUDGET", "20000"))
LIMIT = int(os.environ.get("GEO_SECONDS", "480"))  # 한 번에 8분까지만, 나머지는 다음 실행에서


def look(key, q):
    url = API + "?" + urllib.parse.urlencode({"query": q, "analyze_type": "exact", "size": 1})
    for n in range(3):
        if n:
            time.sleep(2 ** n)
        try:
            req = urllib.request.Request(url, headers={"Authorization": "KakaoAK " + key})
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read())
            doc = (d.get("documents") or [None])[0]
            if not doc:
                return None
            return [round(float(doc["y"]), 6), round(float(doc["x"]), 6)]
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                sys.exit(f"::warning::카카오 키가 거절됐습니다 (HTTP {e.code}). 좌표 변환을 건너뜁니다.")
            if e.code == 429:
                return "stop"
        except (OSError, ValueError):
            pass
    return "skip"


def main():
    key = os.environ.get("KAKAO_REST_KEY", "").strip()
    if not key:
        print("카카오 키가 없어 좌표 변환을 건너뜁니다.")
        return
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    want, first = set(), set()
    if os.path.exists(JIBUN):
        for r in list(csv.reader(open(JIBUN, encoding="utf-8")))[1:]:
            if len(r) >= 3 and r[2] == "1":
                sgg = r[0].split("|")[0].strip()
                want.add(f"{sgg} {r[1]}")
    if os.path.exists(SALES):
        for x in json.load(open(SALES, encoding="utf-8")).get("items", []):
            first.add(x["a"].split(",")[0].split(" 외")[0].strip())  # 여러 필지면 첫 필지
    want |= first
    calls, t0 = 0, time.time()
    todo = sorted(first - set(cache)) + sorted(want - first - set(cache))  # 매매사례 주소 먼저
    for q in todo:
        if calls >= BUDGET or time.time() - t0 > LIMIT:
            print(f"시간·횟수 한도로 {len(todo) - calls}곳은 다음 실행에서 이어서 합니다.")
            break
        calls += 1
        g = look(key, q)
        if g == "stop":
            print("::warning::카카오 호출 한도에 걸려 다음에 이어서 합니다.")
            break
        if g != "skip":
            cache[q] = g  # None도 남겨서 없는 주소를 매번 묻지 않는다
        time.sleep(0.05)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(cache, open(CACHE + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(CACHE + ".tmp", CACHE)
    with open(OUT + ".tmp", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["주소", "위도", "경도"])
        for q in sorted(want):
            if cache.get(q):
                w.writerow([q, *cache[q]])
    os.replace(OUT + ".tmp", OUT)
    print(f"지번 {len(want)}곳 중 좌표 {sum(1 for q in want if cache.get(q))}곳 (이번 호출 {calls}회)")


if __name__ == "__main__":
    main()
