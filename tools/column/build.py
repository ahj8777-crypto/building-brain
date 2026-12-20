"""사례 분석 칼럼 만들기.

tools/column/posts/*.json 하나가 칼럼 한 편이다. 이 스크립트가
  site/column/<slug>.html  (칼럼 페이지, 검색 노출용 메타·구조화 데이터 포함)
  site/columns.json        (목록, 최신순)
  site/sitemap.xml         (칼럼 주소 추가)
를 만든다.  python3 tools/column/build.py

글 JSON 필드
  slug, date(YYYY-MM-DD), title, sub(부제), summary(목록 카드용 2문장), addr(매매사례 주소), tags[]
  lead      : 첫 문단(결론부터)
  points[]  : 핵심 요약 3~4줄
  overview[]: [항목, 값] 거래 개요 표
  sections[]: {h: 소제목, html: 본문(p·ul·table·strong만)}
  compare   : {h, note, rows: [[...]], head: [...]} 비교 표(선택)
  take      : 안형준의 한마디(한 문장)
  faq[]     : {q, a}
  sources   : 출처 문구
"""
import glob, html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "..", "site")
BASE = "https://www.building-brain.co.kr"
E = html.escape

CSS = """body{margin:0;background:#faf7f2;color:#1d1b19;font:17px/1.8 "Pretendard","Apple SD Gothic Neo","Noto Sans KR",sans-serif}
a{color:#a9480d}header{border-bottom:1px solid #e3dcd1;background:#f6f2eb}
.hd{max-width:820px;margin:0 auto;padding:12px 22px;display:flex;align-items:center;justify-content:space-between;gap:12px}
.hd a.lg{display:flex;align-items:center;gap:8px;color:#1d1b19;text-decoration:none;font-weight:800;font-size:18px}
.hd nav a{margin-left:14px;font-size:15px;color:#5f5850;text-decoration:none}
main{max-width:820px;margin:0 auto;padding:34px 22px 80px}
.eb{color:#c2560f;font-weight:700;font-size:14px;letter-spacing:.02em;margin:0 0 8px}
h1{font-size:31px;line-height:1.35;margin:0 0 10px;letter-spacing:-.01em}.sub{font-size:18px;color:#5f5850;margin:0 0 14px}
.meta{font-size:14px;color:#8a8178;margin-bottom:26px}.lead{font-size:19px;line-height:1.75}
h2{font-size:22px;margin:42px 0 12px;padding-bottom:6px;border-bottom:2px solid #1d1b19}
.pts{background:#fff;border:1px solid #e3dcd1;border-left:4px solid #e2661c;border-radius:8px;padding:16px 20px 16px 40px;margin:24px 0}
.pts li{margin:4px 0}table{border-collapse:collapse;width:100%;font-size:15px;margin:8px 0}
td,th{border-bottom:1px solid #e3dcd1;padding:8px 6px;text-align:left;vertical-align:top}th{background:#f1ebe2;font-weight:700}
.tw{overflow-x:auto}.tw table{min-width:560px}td.n,th.n{text-align:right;white-space:nowrap}tr.me td{background:#fdf0e6;font-weight:700}
.note{font-size:13.5px;color:#8a8178}blockquote{margin:30px 0;padding:18px 22px;background:#1d1b19;color:#fff;border-radius:8px;font-size:18px}
blockquote b{color:#f4a061}.faq dt{font-weight:700;margin-top:16px}.faq dd{margin:4px 0 0}
.au{display:flex;gap:16px;align-items:center;margin-top:44px;padding:18px;background:#fff;border:1px solid #e3dcd1;border-radius:8px}
.au img{width:72px;height:86px;object-fit:cover;border-radius:6px}.au p{margin:0;font-size:15px;line-height:1.6}
.cta{margin-top:18px;display:flex;gap:10px;flex-wrap:wrap}.cta a,.cta button{flex:1;min-width:150px;text-align:center;padding:13px 10px;border-radius:6px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer;border:1px solid #1d1b19;background:#fff;color:#1d1b19}
.cta a.on{background:#e2661c;border-color:#e2661c;color:#fff}.tags{margin-top:22px;font-size:14px;color:#8a8178}
.rel{margin-top:34px}.rel a{display:block;padding:10px 0;border-bottom:1px solid #e3dcd1;text-decoration:none;color:#1d1b19}
@media(max-width:600px){h1{font-size:25px}.sub{font-size:16px}.hd nav a{margin-left:10px}}"""


def won(eok):
    return f"{eok:,.0f}억" if float(eok).is_integer() else f"{eok:,.1f}억"


def plain(s):
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|li|tr|h\d)>", "\n", s)
    s = re.sub(r"<t[dh][^>]*>", " ", s)
    s = re.sub(r"<li>", "· ", s)
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def table(head, rows, me=None):
    num = lambda c: bool(re.match(r"^[\d,.\-~%억만원평건]+$", str(c).replace(" ", "")))
    h = "".join(f'<th{" class=n" if i and num(rows[0][i]) else ""}>{E(str(c))}</th>' for i, c in enumerate(head))
    b = "".join(
        f'<tr{" class=me" if me is not None and j == me else ""}>' + "".join(
            f'<td{" class=n" if i and num(c) else ""}>{E(str(c))}</td>' for i, c in enumerate(r)) + "</tr>"
        for j, r in enumerate(rows))
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def page(p, rel):
    url = f"{BASE}/column/{p['slug']}.html"
    ov = table(["항목", "내용"], p["overview"])
    secs = "".join(f"<h2>{E(s['h'])}</h2>{s['html']}" for s in p["sections"])
    cmp_ = ""
    if p.get("compare"):
        c = p["compare"]
        cmp_ = f"<h2>{E(c['h'])}</h2>{c.get('pre', '')}{table(c['head'], c['rows'], c.get('me'))}<p class=note>{E(c.get('note', ''))}</p>{c.get('post', '')}"
    faq = "".join(f"<dt>Q. {E(f['q'])}</dt><dd>{E(f['a'])}</dd>" for f in p["faq"])
    pts = "".join(f"<li>{x}</li>" for x in p["points"])
    rels = "".join(f'<a href="{E(r["slug"])}.html">{E(r["title"])}</a>' for r in rel)
    ld = {
        "@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["summary"],
        "datePublished": p["date"], "dateModified": p["date"], "mainEntityOfPage": url, "inLanguage": "ko",
        "author": {"@type": "Person", "@id": f"{BASE}/#person", "name": "안형준", "jobTitle": "원빌딩부동산중개(주) 수석, 공인중개사", "url": f"{BASE}/ahn-hyungjun.html"},
        "publisher": {"@type": "Organization", "name": "빌딩브레인", "url": BASE + "/", "logo": {"@type": "ImageObject", "url": f"{BASE}/logo-512.png"}},
        "image": f"{BASE}/logo-512.png",
    }
    fq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in p["faq"]]}
    # 네이버 블로그에 붙여 넣을 글(서식 없는 글 + 원문 링크)
    blog = "\n\n".join([p["title"], p["sub"], plain(p["lead"]), "■ 핵심 요약\n" + "\n".join("· " + plain(x) for x in p["points"]),
                        "■ 거래 개요\n" + "\n".join(f"· {a}: {b}" for a, b in p["overview"])]
                       + [f"■ {s['h']}\n{plain(s['html'])}" for s in p["sections"]]
                       + ([f"■ {p['compare']['h']}\n" + "\n".join(" | ".join(map(str, r)) for r in [p['compare']['head']] + p['compare']['rows']) + "\n" + p['compare'].get('note', '')] if p.get("compare") else [])
                       + [f"\"{plain(p['take'])}\" — 안형준", "■ 자주 묻는 질문\n" + "\n".join(f"Q. {f['q']}\nA. {f['a']}" for f in p["faq"]),
                          f"자료: {p['sources']}", f"원문과 지도·실거래 비교는 빌딩브레인에서 보실 수 있습니다: {url}",
                          "빌딩 매각·매입 상담 | 원빌딩부동산중개(주) 안형준 수석 010-8784-4935",
                          " ".join("#" + t.replace(" ", "") for t in p["tags"])])
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(p['title'])} | 빌딩브레인 사례 분석</title>
<meta name="description" content="{E(p['summary'])}">
<meta name="author" content="안형준">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="빌딩브레인">
<meta property="og:title" content="{E(p['title'])}">
<meta property="og:description" content="{E(p['summary'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/logo-512.png">
<meta property="article:published_time" content="{p['date']}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(fq, ensure_ascii=False)}</script>
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<style>{CSS}</style>
</head>
<body>
<header><div class="hd"><a class="lg" href="../"><img src="../logo-mark.svg" width="22" height="24" alt="">빌딩브레인</a>
<nav><a href="../#column">사례 분석</a><a href="../#sales">매매사례</a><a href="../#ask">상담</a></nav></div></header>
<main>
<article>
<p class="eb">빌딩브레인 사례 분석 · {E(p['eyebrow'])}</p>
<h1>{E(p['title'])}</h1>
<p class="sub">{E(p['sub'])}</p>
<p class="meta">글 <a href="../ahn-hyungjun.html">안형준</a> 원빌딩 수석 · 공인중개사 · {p['date'].replace('-', '.')}</p>
<p class="lead">{p['lead']}</p>
<ul class="pts">{pts}</ul>
<h2>거래 개요</h2>{ov}
{secs}
{cmp_}
<blockquote><b>안형준의 한마디</b><br>{p['take']}</blockquote>
<h2>자주 묻는 질문</h2><dl class="faq">{faq}</dl>
<p class="note">자료: {E(p['sources'])}. 실거래 지번은 국토교통부 공개 원칙대로 일부 가려져 있습니다. 이 글은 시장 정보이며 특정 부동산의 매매를 권유하지 않습니다.</p>
<p class="tags">{' '.join('#' + E(t) for t in p['tags'])}</p>
</article>
<div class="au"><img src="../me.jpg" alt="안형준"><p><b>안형준</b> 원빌딩부동산중개(주) 수석 · 공인중개사<br>2021년부터 서울 빌딩 매매만 73건, 6,005억 원을 중개했습니다. 2025년 원빌딩 매출 1위, 110클럽 3년 연속.</p></div>
<div class="cta"><a class="on" href="../#ask">이 동네 건물 매각·매입 상담</a><a href="tel:010-8784-4935">전화 010-8784-4935</a><button type="button" id="cp">네이버 블로그용 글 복사</button></div>
<div class="rel"><b>다른 사례 분석</b>{rels or '<p class=note>다음 글은 월·목요일에 올라옵니다.</p>'}<a href="../#column">사례 분석 전체 보기 →</a></div>
</main>
<textarea id="bt" hidden>{E(blog)}</textarea>
<script>document.getElementById('cp').onclick=function(){{var t=document.getElementById('bt').value,b=this;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){{b.textContent='복사됐습니다'}},function(){{var a=document.getElementById('bt');a.hidden=false;a.select();document.execCommand('copy');a.hidden=true;b.textContent='복사됐습니다'}})}}</script>
</body>
</html>
"""


def main():
    posts = [json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(HERE, "posts", "*.json"))]
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    os.makedirs(os.path.join(SITE, "column"), exist_ok=True)
    for i, p in enumerate(posts):
        rel = [q for q in posts if q is not p][:3]
        open(os.path.join(SITE, "column", p["slug"] + ".html"), "w", encoding="utf-8").write(page(p, rel))
    idx = [{k: p[k] for k in ("slug", "date", "title", "sub", "summary", "addr", "tags", "eyebrow")} | {"kpi": p.get("kpi", [])} for p in posts]
    json.dump(idx, open(os.path.join(SITE, "columns.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sm = os.path.join(SITE, "sitemap.xml")
    s = open(sm, encoding="utf-8").read()
    s = re.sub(r"\s*<url><loc>[^<]*/column/[^<]*</loc>.*?</url>", "", s)
    add = "".join(f"\n  <url><loc>{BASE}/column/{p['slug']}.html</loc><lastmod>{p['date']}</lastmod><changefreq>monthly</changefreq><priority>0.7</priority></url>" for p in posts)
    s = s.replace("\n</urlset>", add + "\n</urlset>")
    open(sm, "w", encoding="utf-8").write(s)
    print(f"칼럼 {len(posts)}편 생성")


if __name__ == "__main__":
    main()
