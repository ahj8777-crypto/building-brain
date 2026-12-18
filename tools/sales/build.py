"""tools/sales/rec_*.txt 를 모아 site/sales.json 을 만든다.

rec 한 줄 형식 (| 구분, 14칸):
번호|건물명|매매가(억)|대지(평)|연면적(평)|주소(구 동 지번)|계약일|잔금일|대출(만원 숫자 또는 '신탁' 같은 글)|대출기관|평당(만원)|수익률(%)|건물가 산정시 평당(만원)| 매수자[|추정]  (마지막에 '|추정'을 붙이면 추정가로 표시)
 - 번호는 crop.py 가 만든 cards.json 의 순번. 주간(YYYYMMDD)은 rec 파일 옆 cards_<연도>.json 에서 찾는다.
 - 대지 평당가는 매매가 ÷ 대지면적으로 다시 계산한다 (카드 숫자가 서로 안 맞는 경우가 있음).
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "tools", "sales")
items = []
for rp in sorted(glob.glob(os.path.join(HERE, "rec_*.txt"))):
    tag = os.path.basename(rp)[4:-4]
    cards = json.load(open(os.path.join(HERE, f"cards_{tag}.json"), encoding="utf-8"))
    for line in open(rp, encoding="utf-8"):
        f = line.rstrip("\n").split("|")
        est = len(f) == 15 and "추정" in f[14]
        f = f[:14] if len(f) == 15 else f
        if len(f) != 14:
            if line.strip():
                print("형식 오류:", line.strip())
            continue
        i, nm, p, L, A, ad, c, s, ln, bk, u, y, bp, by = f
        p = float(p)
        r = {"w": cards[int(i)]["wk"], "n": nm, "p": p, "a": "서울특별시 " + ad.strip(), "c": c, "s": s, "by": by}
        if L:
            r["L"] = float(L)
        elif u:
            r["L"] = round(p * 1e4 / int(u), 2)
        if r.get("L"):
            r["u"] = round(p * 1e4 / r["L"])
        elif u:
            r["u"] = int(u)
        if A:
            r["A"] = float(A)
        if y:
            r["y"] = float(y)
        if bp:
            r["bp"] = int(bp)
        if ln:
            r["ln"] = int(ln) if ln.isdigit() else ln
        if bk:
            r["bk"] = bk
        if est:
            r["e"] = 1
        items.append(r)
seen, uniq = set(), []
for r in items:  # 같은 주소·금액·계약일은 한 번만
    k = (r["a"], r["p"], r["c"])
    if k not in seen:
        seen.add(k); uniq.append(r)
weeks = sorted({r["w"] for r in uniq}, reverse=True)
json.dump({"src": "원빌딩 주간 매매사례", "weeks": weeks, "items": uniq},
          open(os.path.join(ROOT, "site", "sales.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(uniq)}건, {len(weeks)}주 → site/sales.json")
