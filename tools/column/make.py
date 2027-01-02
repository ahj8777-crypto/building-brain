"""칼럼 글 JSON 자동 조립.  python3 tools/column/make.py specs/<slug>.json [...]

사람이 쓰는 부분(spec)과 자동으로 계산하는 부분(그래프·표·개요)을 합쳐 posts/<slug>.json 을 만든다.

spec 필드(직접 쓰는 것)
  slug, date, addr, eyebrow, title, sub, summary, tags[]
  points[3]      3줄 요약
  t1:{h,html}    첫 해석(무엇을 산 거래인가)
  why[]          [제목, 설명, "자료"|"추정"]  매수인은 왜 샀을까 (핵심 섹션)
  t2:{h,html}    가격 해석(선택)
  tips[3]        [제목, 내용]
  take, faq[3]{q,a}
  rebuild        true면 신축 시뮬레이션(면적·원가 그래프)을 붙인다
자동: kpi, lat/lng, overview, area/bars/trend/dots/cost/table 그래프
"""
import json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import comps  # noqa: E402

FAR = {"제1종전용주거": 100, "제2종전용주거": 120, "제1종일반주거": 150, "제2종일반주거": 200, "제3종일반주거": 250,
       "준주거": 400, "일반상업": 800, "근린상업": 600, "중심상업": 1000, "준공업": 400, "일반공업": 350}
PY = 3.305785


def man(v):
    v = round(v)
    e, m = divmod(v, 10000)
    return (f"{e}억 {m:,}만" if m else f"{e}억") if e else f"{m:,}만"


def eok(p):
    return f"{p:,.0f}억" if float(p).is_integer() else f"{p:,.2f}".rstrip("0").rstrip(".") + "억"


def build(spec):
    sales, deals, jib = comps.load()
    case = next(c for c in sales if c["a"] == spec["addr"])
    d = comps.info(case, deals, jib)
    deal = d["deal"]
    assert deal, "실거래 일치 없음"
    p, L, A, u = case["p"], deal["대지평"], deal["연면적평"], deal["대지평당만원"]
    zone, yr = deal["용도지역"], deal["건축년도"]
    dong, gu = d["dong"], d["gu"]
    yrs = dong["연도별중앙값"]
    y26 = yrs.get("2026", [0, None])
    au = round(p * 10000 / A) if A else 0
    kpi = [[eok(p), "거래금액"], [man(u), "대지 평당"], [f"{L}평", "대지"], [f"{yr}년" if yr else zone, "준공" if yr else "용도지역"]]
    ov = [["위치", spec["addr"]], ["건물명", spec.get("building_name", case["n"])], ["용도지역", zone + ("지역" if not zone.endswith("지역") else "")], ["건물 용도", deal["주용도"]]]
    if d["floors"]:
        ov.append(["규모", f"지상 {d['floors']}층 (건축물대장)"])
    if yr:
        ov.append(["준공", f"{yr}년 ({2026 - int(yr) + 1}년차)" if int(yr) < 2026 else "2026년 (신축)"])
    ov += spec.get("overview_extra", [])
    ov += [["대지면적", f"{L}평 ({L * PY:,.1f}㎡)"], ["연면적", f"{A:,.1f}평 ({A * PY:,.1f}㎡)"], ["거래금액", f"{eok(p)} 원"],
           ["대지 평당가", f"{man(u)} 원"], ["연면적 평당가", f"{man(au)} 원"], ["계약일", f"{deal['계약'][:4]}년 {int(deal['계약'][5:])}월 {deal['계약일']}일 · {deal['거래유형']}"]]
    blocks = [{"t": "text", "h": spec["t1"]["h"], "html": spec["t1"]["html"]},
              {"t": "why", "h": "매수인은 왜 샀을까", "items": spec["why"]}]
    far = FAR.get(zone)
    area = [["대지", L, "base"], ["지금 건물(연면적)", A, "me"]]
    plan = None
    if spec.get("rebuild") and far:
        plan = round(L * far / 100 + L * 0.8, 1)
        area.append(["새로 지으면(추정)", plan, "plan"])
    blocks.append({"t": "area", "h": "땅과 건물, 얼마나 쓰고 있나", "rows": area,
                   "cap": (f"새로 지으면 = 서울시 조례상 {zone} 용적률 {far}%의 지상 면적 + 지하 1층(대지의 80%)을 더한 대략적인 값입니다." if plan else
                           f"연면적에는 지하층이 포함됩니다. {zone}의 서울시 조례상 용적률 상한은 {far}%입니다." if far else "연면적에는 지하층이 포함됩니다.")})
    bars = [["이 거래", u, True]]
    if y26[1]:
        bars.append([f"{dong['이름']} 2026년", y26[1], False])
    bars += [[f"{dong['이름']} 최근 3년", dong["대지평당중앙값"], False], [f"{gu['이름']} 최근 1년", gu["대지평당중앙값"], False]]
    blocks.append({"t": "bars", "h": "대지 평당가, 동네 시세와 비교", "rows": bars,
                   "cap": f"국토교통부 실거래(상업·업무용) 중앙값. {dong['이름']} 최근 3년 {dong['최근3년건수']}건, 2026년 {y26[0]}건, {gu['이름']} 최근 1년 {gu['최근12개월건수']}건."})
    if spec.get("t2"):
        blocks.append({"t": "text", "h": spec["t2"]["h"], "html": spec["t2"]["html"]})
    tr = [[int(y), v[1], v[0]] for y, v in yrs.items() if v[1]]
    if len(tr) >= 3:
        blocks.append({"t": "trend", "h": f"{dong['이름']} 빌딩 대지 평당가 흐름", "rows": tr, "me": [int(deal["계약"][:4]), u, "이 거래"],
                       "cap": f"국토교통부 실거래(상업·업무용) {dong['이름']} 연도별 대지 평당가 중앙값. 아래 숫자는 거래 건수이며, 거래가 적은 해는 들쭉날쭉합니다."})
    near = d["near"]
    if near:
        short = lambda z: z.replace("일반주거", "").replace("제", "").replace("전용주거", "종전용") if "주거" in z else z
        dots = sorted([[f"{n['계약']} {short(n['용도지역'])}", n["대지평당만원"], False] for n in near] + [[f"이 거래 {short(zone)}", u, True]], key=lambda r: -r[1])
        blocks.append({"t": "dots", "h": f"{dong['이름']}, 비슷한 크기 땅의 거래", "rows": dots,
                       "cap": f"최근 3년 {dong['이름']} 상업·업무용 거래 중 대지면적이 비슷한 곳의 대지 평당가."})
    if plan:
        tax, cost = round(p * 0.046, 1), round(plan * 1300 / 10000, 1)
        blocks.append({"t": "cost", "h": "새로 짓는다면 들어가는 돈(대략)", "rows": [["땅값", p], ["취득세 등", tax], ["공사비", cost]],
                       "cap": f"땅값 + 취득세 등 4.6% + 공사비(약 {plan:,.0f}평 × 평당 1,300만 원) = 새 건물 평당 약 {man((p + tax + cost) * 10000 / plan)}. 철거·설계·금융비용 제외."})
    if near:
        rows = [[deal["계약"], zone, yr or "미상", f"{L}평", f"{A:,.1f}평", eok(p), man(u)]] + \
               [[n["계약"], n["용도지역"], n["건축년도"] or "미상", f"{n['대지평']}평", f"{n['연면적평']:,.1f}평", eok(n["금액억"]), man(n["대지평당만원"])] for n in near]
        blocks.append({"t": "table", "h": "비교 거래 자세히", "head": ["계약", "용도지역", "준공", "대지", "연면적", "금액", "대지 평당"], "rows": rows, "me": 0,
                       "cap": "첫 줄이 이 글의 거래입니다. 국토교통부 실거래가 공개시스템(상업·업무용 매매) 기준."})
    blocks.append({"t": "tips", "h": "이 거래에서 배울 점", "items": spec["tips"]})
    post = {k: spec[k] for k in ("slug", "date", "eyebrow", "addr", "title", "sub", "summary", "tags", "points", "take", "faq")}
    post.update({"ym": deal["계약"].replace(".", ""), "lat": d["lat"], "lng": d["lng"], "kpi": kpi, "overview": ov, "blocks": blocks,
                 "sources": "국토교통부 실거래가 공개시스템(상업·업무용 매매, 2026년 12월 수집), 건축물대장, 서울특별시 도시계획 조례, 빌딩브레인 매매사례 조사" + (", " + spec["sources_extra"] if spec.get("sources_extra") else "")})
    if spec.get("photo"):
        post["photo"] = spec["photo"]
    return post


if __name__ == "__main__":
    for f in sys.argv[1:]:
        spec = json.load(open(f if os.path.isabs(f) else os.path.join(HERE, f), encoding="utf-8"))
        post = build(spec)
        json.dump(post, open(os.path.join(HERE, "posts", spec["slug"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("만듦", spec["slug"])
