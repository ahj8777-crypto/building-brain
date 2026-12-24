"""서울 25개 구 상업업무용·단독다가구 매매 실거래를 공공데이터포털 오픈API로 받아 site/deals.csv에 저장한다.
인증키는 환경변수 DATA_GO_KR_KEY로만 받는다. 코드나 로그에 남기지 않는다.
사용: python fetch_deals.py        최근 4개월만 다시 받기 (파일이 없으면 36개월 전부)
      python fetch_deals.py --full  최근 48개월 다시 받기(그 이전은 유지)
"""
import csv, os, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

HOST = os.environ.get("API_BASE", "https://apis.data.go.kr/1613000")
API = {"상업업무용": "RTMSDataSvcNrgTrade/getRTMSDataSvcNrgTrade", "단독다가구": "RTMSDataSvcSHTrade/getRTMSDataSvcSHTrade"}
HOUSE = ("단독", "다가구")
OUT = os.environ.get("OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "site", "deals.csv"))
START, RECENT, PAGE, NEWMAX = 200601, 4, 1000, 110  # 2006년 1월부터. 비어 있는 옛 달은 한 번에 NEWMAX개월씩 채운다
WAIT = float(os.environ.get("WAIT", "0.15"))
GU = {"11110": "종로구", "11140": "중구", "11170": "용산구", "11200": "성동구", "11215": "광진구", "11230": "동대문구",
      "11260": "중랑구", "11290": "성북구", "11305": "강북구", "11320": "도봉구", "11350": "노원구", "11380": "은평구",
      "11410": "서대문구", "11440": "마포구", "11470": "양천구", "11500": "강서구", "11530": "구로구", "11545": "금천구",
      "11560": "영등포구", "11590": "동작구", "11620": "관악구", "11650": "서초구", "11680": "강남구", "11710": "송파구",
      "11740": "강동구"}
HEAD = ["시군구", "유형", "지번", "용도지역", "건축물주용도", "연면적(㎡)", "대지면적(㎡)", "거래금액(만원)",
        "계약년월", "계약일", "건축년도", "거래유형", "도로명"]


class Fatal(Exception):
    """다시 시도해도 소용없는 오류 (키 미등록, 한도 초과 등)"""


def call(key, kind, code, ym, page):
    q = urllib.parse.urlencode({"serviceKey": key, "LAWD_CD": code, "DEAL_YMD": ym, "pageNo": page, "numOfRows": PAGE})
    why = ""
    for n in range(6):
        if n:
            time.sleep(min(60, WAIT * 20 * 2 ** n))
        try:
            req = urllib.request.Request(f"{HOST}/{API[kind]}?{q}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                root = ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            why = f"HTTP {e.code}"
            if e.code in (401, 403):
                raise Fatal(f"{why}: 인증키가 틀렸거나 '{kind}' 매매 실거래가 자료의 활용신청이 승인되지 않았습니다.")
            continue
        except (OSError, ET.ParseError) as e:  # 주소에 키가 들어 있으므로 예외 내용은 출력하지 않는다
            why = type(e).__name__
            continue
        rc = (root.findtext(".//resultCode") or root.findtext(".//returnReasonCode") or "").strip()
        if rc and set(rc) == {"0"}:
            return root
        why = f"응답코드 {rc or '없음'}"
        if rc in ("20", "22", "30", "31", "32"):
            raise Fatal(f"{why}: 20·30은 키나 활용신청, 22는 하루 호출 한도 문제입니다.")
    raise RuntimeError(f"{kind} {GU[code]} {ym} 수집 실패 ({why})")


def month(key, kind, code, ym):
    rows, page = [], 1
    while True:
        root = call(key, kind, code, ym, page)
        items = root.findall(".//item")
        for it in items:
            g = lambda t: (it.findtext(t) or "").strip()
            # 건물 전체 거래만: 집합건물, 지분, 해제 거래는 뺀다
            if g("buildingType") == "집합" or g("shareDealingType") not in ("", "-") or g("cdealType") or g("cdealDay"):
                continue
            house = kind == "단독다가구"  # 이 자료에는 용도지역과 지분 여부가 없다
            typ = ("다가구" if "다가구" in g("houseType") else "단독") if house else g("buildingType") or "일반"
            year = "" if g("buildYear") == "1900" else g("buildYear")  # 1900은 미상
            rows.append([f"서울특별시 {GU[code]} {g('umdNm')}", typ, g("jibun"), g("landUse"), g("houseType") if house else g("buildingUse"),
                         g("totalFloorAr") if house else g("buildingAr"), g("plottageAr"), g("dealAmount"), ym, g("dealDay"), year, g("dealingGbn"), g("roadNm")])
        if not items or page * PAGE >= int(root.findtext(".//totalCount") or 0):
            return rows
        page += 1
        time.sleep(WAIT)


def main():
    key = urllib.parse.unquote(os.environ.get("DATA_GO_KR_KEY", "").strip())  # Encoding·Decoding 키 모두 허용
    if not key:
        print("DATA_GO_KR_KEY가 없어 수집을 건너뜁니다.")
        return
    now = datetime.now(timezone(timedelta(hours=9)))
    t = now.year * 12 + now.month - 1
    s0 = (START // 100) * 12 + START % 100 - 1
    allm = [f"{m // 12}{m % 12 + 1:02d}" for m in range(t, s0 - 1, -1)]
    old = []
    recent = 48 if "--full" in sys.argv else RECENT  # 일요일엔 최근 4년을 다시 받고, 그 이전 자료는 그대로 둔다
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8-sig", newline="") as f:
            old = [(r + [""] * len(HEAD))[:len(HEAD)] for r in csv.reader(f) if len(r) >= 12 and r[8].isdigit()]
    rows = []
    t0 = time.time()
    budget = int(os.environ.get("DEAL_SECONDS", "6600"))  # 받기는 최대 110분, 넘으면 받은 만큼 저장하고 나머지는 다음 날
    with ThreadPoolExecutor(6) as pool:  # 응답이 한 건에 몇 초씩 걸려 여러 구를 동시에 받는다
        for kind in API:
            had = [r for r in old if (r[1] in HOUSE) == (kind == "단독다가구") and r[8] in allm]
            have = {r[8] for r in had}
            miss = [m for m in allm[recent:] if m not in have][:NEWMAX]  # 최근 쪽부터 빈 달을 채운다
            get, new = allm[:RECENT] + miss + allm[RECENT:recent], []  # 최근 4개월 → 빈 옛 달 → (일요일) 나머지 재점검 순
            until = t0 + budget * (0.5 if kind == "상업업무용" else 1.0)
            failed = set()
            try:
                for i, ym in enumerate(get):
                    if i and time.time() > until:
                        failed.update(get[i:])
                        print(f"::warning::{kind} 시간 한도로 {len(get) - i}개월은 다음 실행에서 이어 받습니다.", flush=True)
                        break
                    try:  # 한 달이 서버 오류로 실패해도 그 달만 건너뛰고 나머지는 저장한다
                        part = []
                        for got in pool.map(lambda code: month(key, kind, code, ym), GU):
                            part += got
                    except RuntimeError as e:
                        failed.add(ym)
                        print(f"::warning::{e} 이 달은 기존 자료를 두고 다음에 다시 받습니다.", flush=True)
                        continue
                    new += part
                    print(kind, ym, len(part), "건", flush=True)
            except Fatal as e:
                if kind == "상업업무용":
                    raise
                print(f"::warning::{e} 기존 {kind} 자료만 유지합니다.")  # 활용신청 전이어도 상업업무용은 갱신한다
                rows += had
                continue
            if not new:
                raise RuntimeError(f"{kind} 거래가 0건이라 기존 파일을 그대로 둡니다.")
            rows += new + [r for r in had if r[8] not in get or r[8] in failed]
    rows.sort(key=lambda r: (r[8], r[9].zfill(2), r[0], r[2]), reverse=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["수집일", now.strftime("%Y.%m.%d")])
        w.writerow(HEAD)
        w.writerows(rows)
    os.replace(tmp, OUT)
    print(f"저장 완료: {len(rows)}건")


if __name__ == "__main__":
    try:
        main()
    except (Fatal, RuntimeError) as e:
        if os.path.exists(OUT):  # 일시적인 서버 오류면 기존 자료로 사이트는 계속 배포한다
            print(f"::warning::이번 수집 실패, 기존 자료 유지: {e}")
        else:
            sys.exit(f"오류: {e}")
