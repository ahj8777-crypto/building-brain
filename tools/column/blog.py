"""네이버 블로그용 묶음 만들기.  python3 tools/column/blog.py [slug ...]   (build.py 다음에 실행)

칼럼마다
  site/column/img/<slug>-cover.png   대표 이미지(1080×1080, 빌딩브레인 디자인)
  site/column/img/<slug>-f<N>.png    그래프 이미지(칼럼 페이지의 그래프를 그대로 캡처)
  site/column/blog/<slug>.html       블로그 붙여넣기용 페이지(서식·이미지·표 포함, 검색 제외)
를 만든다. 블로그 편집기에 이 페이지를 통째로 복사해 붙이면 글과 그림이 함께 들어간다.
playwright(크로미움)가 필요하다: pip install playwright && python3 -m playwright install chromium
"""
import functools, glob, html, http.server, json, os, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(HERE, "..", "..", "site"))
BASE = "https://www.building-brain.co.kr"
E = html.escape

COVER = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{margin:0;box-sizing:border-box}body{width:1080px;height:1080px;background:#f6f2eb;font-family:"Noto Sans CJK KR","Pretendard",sans-serif;color:#1d1b19;position:relative;overflow:hidden}
.top{position:absolute;left:80px;top:80px;display:flex;align-items:center;gap:18px;font-size:34px;font-weight:800}.top img{width:52px}
.eb{position:absolute;left:80px;top:250px;font-size:32px;font-weight:700;color:#c2560f}
h1{position:absolute;left:80px;right:80px;top:310px;font-size:76px;line-height:1.22;letter-spacing:-2px;font-weight:900;word-break:keep-all}
.k{position:absolute;left:80px;right:80px;bottom:150px;display:flex;background:#1d1b19;border-radius:18px;color:#fff}
.k div{flex:1;padding:30px 28px;border-left:1px solid #3a3632}.k div:first-child{border:0}.k b{display:block;font-size:44px;letter-spacing:-1px}.k div:first-child b{color:#f4a061}.k span{font-size:24px;color:#cfc7bc}
.by{position:absolute;left:80px;bottom:70px;font-size:26px;color:#5f5850}.bar{position:absolute;left:0;top:0;width:100%;height:14px;background:#e2661c}
</style></head><body><div class="bar"></div><div class="top"><img src="../../logo-mark.svg">빌딩브레인</div>
<p class="eb">사례 분석 · EB</p><h1>TITLE</h1><div class="k">KPI</div><p class="by">글 안형준 원빌딩 수석 · 공인중개사 · building-brain.co.kr</p></body></html>"""


def blog_page(p, nfig):
    url = f"{BASE}/column/{p['slug']}.html"
    img = lambda n, alt: f'<p><img src="{BASE}/column/img/{p["slug"]}-{n}.png" alt="{E(alt)}" style="max-width:100%"></p>'
    out = [img("cover", p["title"]), f"<h2>{E(p['sub'])}</h2>",
           "<p><b>" + " · ".join(f"{k[1]} {k[0]}" for k in p["kpi"]) + "</b></p>",
           "<h3>3줄 요약</h3><ol>" + "".join(f"<li>{x}</li>" for x in p["points"]) + "</ol>",
           "<h3>거래 개요</h3><table border=1 cellpadding=6 style='border-collapse:collapse'>" + "".join(f"<tr><th>{E(a)}</th><td>{E(str(b))}</td></tr>" for a, b in p["overview"]) + "</table>"]
    n = 0
    for b in p["blocks"]:
        h = f"<h3>{E(b['h'])}</h3>" if b.get("h") else ""
        if b["t"] == "text":
            out.append(h + b["html"])
        elif b["t"] == "table":
            out.append(h + "<table border=1 cellpadding=6 style='border-collapse:collapse'><tr>" + "".join(f"<th>{E(c)}</th>" for c in b["head"]) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{'<b>' if j == b.get('me') else ''}{E(str(c))}{'</b>' if j == b.get('me') else ''}</td>" for c in r) + "</tr>" for j, r in enumerate(b["rows"])) + f"</table><p><small>{E(b.get('cap', ''))}</small></p>")
        elif b["t"] == "why":
            out.append(h + "".join(f"<p><b>{i}. {E(x[0])}</b> <small>({'자료로 확인' if x[2] == '자료' else '현장 판단'})</small><br>{x[1]}</p>" for i, x in enumerate(b["items"], 1)))
        elif b["t"] == "tips":
            out.append(h + "".join(f"<p><b>✔ {E(a)}</b><br>{c}</p>" for a, c in b["items"]))
        else:
            n += 1
            out.append(h + img(f"f{n}", b.get("h", "")) + f"<p><small>{E(b.get('cap', ''))}</small></p>")
    out.append(f"<blockquote><p><b>안형준의 한마디</b><br>{p['take']}</p></blockquote>")
    out.append("<h3>자주 묻는 질문</h3>" + "".join(f"<p><b>Q. {E(f['q'])}</b><br>A. {E(f['a'])}</p>" for f in p["faq"]))
    out.append(f"<p><small>자료: {E(p['sources'])}. 시장 정보이며 특정 부동산의 매매를 권유하지 않습니다.</small></p>")
    out.append(f'<p>📍 지도·로드뷰와 함께 보기: <a href="{url}">{url}</a></p>')
    out.append('<p><b>빌딩 매각·매입 상담</b><br>원빌딩부동산중개(주) 안형준 수석 · 010-8784-4935<br>'
               f'<a href="{BASE}/#ask">{BASE}/#ask</a></p>')
    out.append("<p>" + " ".join("#" + E(t.replace(" ", "")) for t in p["tags"]) + "</p>")
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{url}">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>[블로그용] {E(p['title'])}</title>
<style>body{{max-width:760px;margin:0 auto;padding:20px;font:17px/1.8 sans-serif}}#bar{{position:sticky;top:0;background:#1d1b19;color:#fff;padding:10px;margin:-20px -20px 20px;font-size:14px}}</style></head>
<body><div id="bar">블로그용 원고 · 제목: <b id="tt">{E(p['title'])}</b> · 아래 본문을 전부 선택해 복사 후 블로그 편집기에 붙여 넣으세요.</div>
<div id="post">{''.join(out)}</div></body></html>"""


def main():
    from playwright.sync_api import sync_playwright
    posts = {json.load(open(f, encoding="utf-8"))["slug"]: json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(HERE, "posts", "*.json"))}
    want = sys.argv[1:] or list(posts)
    os.makedirs(os.path.join(SITE, "column", "blog"), exist_ok=True)
    os.makedirs(os.path.join(SITE, "column", "img"), exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    root = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 760, "height": 1000}, device_scale_factor=2)
        pg.route("**/dapi.kakao.com/**", lambda r: r.abort())
        for slug in want:
            p = posts[slug]
            pg.goto(f"{root}/column/{slug}.html")
            pg.add_style_tag(content=".sv{display:none!important}.fig{margin:0!important}")
            figs = pg.query_selector_all(".fig")
            for i, f in enumerate(figs, 1):
                f.screenshot(path=os.path.join(SITE, "column", "img", f"{slug}-f{i}.png"))
            kpi = "".join(f"<div><b>{E(a)}</b><span>{E(c)}</span></div>" for a, c in p["kpi"][:3])
            tmp = os.path.join(SITE, "column", "blog", "_cover.html")
            open(tmp, "w", encoding="utf-8").write(COVER.replace("EB", E(p["eyebrow"])).replace("TITLE", E(p["title"])).replace("KPI", kpi))
            c = b.new_page(viewport={"width": 1080, "height": 1080})
            c.goto(f"{root}/column/blog/_cover.html")
            c.wait_for_timeout(300)
            c.screenshot(path=os.path.join(SITE, "column", "img", f"{slug}-cover.png"))
            c.close()
            os.remove(tmp)
            open(os.path.join(SITE, "column", "blog", slug + ".html"), "w", encoding="utf-8").write(blog_page(p, len(figs)))
            print(slug, "그래프", len(figs), "장 + 대표 이미지")
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
