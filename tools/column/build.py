"""사례 분석 칼럼 만들기.  python3 tools/column/build.py

tools/column/posts/*.json 하나가 칼럼 한 편이다. 이 스크립트가
  site/column/<slug>.html  칼럼 페이지(지도·로드뷰·그래프·표, 검색 노출용 메타와 구조화 데이터)
  site/columns.json        목록(최신순)
  site/column/rss.xml      네이버 서치어드바이저·구글에 제출하는 RSS
  site/sitemap.xml         칼럼 주소
를 만든다.

글 JSON 필드
  slug, date(YYYY-MM-DD), eyebrow('구 동 · 성격'), title, sub, summary(목록 카드·검색 설명 2문장), addr, lat, lng, tags[]
  kpi[]      : [값, 이름] 3~4개 (맨 위 숫자 띠)
  photo      : 선택. site/column/img/ 아래 건물 사진 파일명(없으면 카카오 로드뷰)
  points[]   : 3줄 요약(짧게)
  overview[] : [항목, 값] 거래 개요 표
  blocks[]   : 본문 순서대로. 종류별 필드
     {"t":"text", "h":소제목(선택), "html":문단}
     {"t":"area", "h", "cap", "rows":[[이름, 평, "me|base|plan"]]}              면적 비교 막대(대지·연면적·신축 가능)
     {"t":"bars", "h", "cap", "unit":"만원", "rows":[[이름, 값, 강조여부]]}       가격 비교 막대
     {"t":"trend","h", "cap", "rows":[[연도, 중앙값, 건수]], "me":[연도, 값, 이름]} 동 평당가 추이 + 이 거래 점
     {"t":"dots", "h", "cap", "rows":[[이름, 값, 강조여부]]}                      비교 거래 점 그래프
     {"t":"cost", "h", "cap", "rows":[[이름, 억]]}                               신축 원가 쌓은 막대
     {"t":"table","h", "cap", "head":[...], "rows":[[...]], "me":0}             비교 표
     {"t":"tips", "h", "items":[[제목, 내용]]}                                   배울 점 카드
  take       : 안형준의 한마디
  faq[]      : {q, a}
  sources    : 출처
"""
import glob, html, json, os, re
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "..", "site")
BASE = "https://www.building-brain.co.kr"
KAKAO_JS = "49d998d2cba9fe137da3f811fa626ec3"  # 사이트 지도와 같은 자바스크립트 키(도메인 제한)
E = html.escape
OR, GR, GY, INK, LN = "#e2661c", "#2f5d4a", "#c9c1b5", "#1d1b19", "#e3dcd1"
FONT = 'font-family="Pretendard,Apple SD Gothic Neo,Noto Sans KR,sans-serif"'


def man(v):  # 만원 → '2억 2,159만'
    v = round(v)
    e, m = divmod(v, 10000)
    return (f"{e}억 {m:,}만" if m else f"{e}억") if e else f"{m:,}만"


# ── 그래프(SVG) ──────────────────────────────────────────
def svg_bars(rows, unit="만원"):
    W, rh, lw = 480, 50, 128
    mx = max(r[1] for r in rows) * 1.45
    H = rh * len(rows) + 10
    g = []
    for i, (name, v, hl) in enumerate(rows):
        y = 8 + i * rh
        w = (W - lw - 20) * v / mx
        g.append(f'<text x="{lw - 10}" y="{y + 26}" text-anchor="end" font-size="17" fill="{INK}" font-weight="{700 if hl else 400}">{E(name)}</text>'
                 f'<rect x="{lw}" y="{y + 8}" width="{w:.0f}" height="28" rx="4" fill="{OR if hl else GR if i else GY}"/>'
                 f'<text x="{lw + w + 8:.0f}" y="{y + 28}" font-size="17" font-weight="700" fill="{OR if hl else INK}">{man(v) if unit == "만원" else v}</text>')
    return f'<svg viewBox="0 0 {W} {H}" {FONT} role="img">{"".join(g)}</svg>'


def svg_area(rows):
    W, rh, lw = 480, 54, 150
    mx = max(r[1] for r in rows) * 1.32
    H = rh * len(rows) + 10
    col = {"me": OR, "base": GR, "plan": "#f4b183"}
    g = []
    for i, (name, v, k) in enumerate(rows):
        y = 8 + i * rh
        w = (W - lw - 20) * v / mx
        dash = ' stroke="#c2560f" stroke-dasharray="6 4" stroke-width="2"' if k == "plan" else ""
        g.append(f'<text x="{lw - 10}" y="{y + 29}" text-anchor="end" font-size="16" fill="{INK}">{E(name)}</text>'
                 f'<rect x="{lw}" y="{y + 8}" width="{w:.0f}" height="30" rx="4" fill="{col.get(k, GR)}"{dash}/>'
                 f'<text x="{lw + w + 8:.0f}" y="{y + 30}" font-size="17" font-weight="700" fill="{INK}">{v:,.1f}평</text>')
    return f'<svg viewBox="0 0 {W} {H}" {FONT} role="img">{"".join(g)}</svg>'


def svg_trend(rows, me):
    W, H, l, r, t, b = 480, 300, 52, 22, 40, 48
    xs = [str(x[0]) for x in rows]
    vals = [x[1] for x in rows] + ([me[1]] if me else [])
    lo, hi = min(vals) * 0.85, max(vals) * 1.1
    X = lambda i: l + (W - l - r) * i / max(1, len(xs) - 1)
    Y = lambda v: t + (H - t - b) * (1 - (v - lo) / (hi - lo))
    g = []
    for k in range(4):  # 눈금
        v = lo + (hi - lo) * k / 3
        g.append(f'<line x1="{l}" x2="{W - r}" y1="{Y(v):.0f}" y2="{Y(v):.0f}" stroke="{LN}"/><text x="{l - 8}" y="{Y(v) + 5:.0f}" text-anchor="end" font-size="14" fill="#8a8178">{v / 10000:.1f}억</text>')
    pts = " ".join(f"{X(i):.0f},{Y(x[1]):.0f}" for i, x in enumerate(rows))
    g.append(f'<polyline points="{pts}" fill="none" stroke="{GR}" stroke-width="3"/>')
    for i, x in enumerate(rows):
        g.append(f'<circle cx="{X(i):.0f}" cy="{Y(x[1]):.0f}" r="5" fill="{GR}"/><text x="{X(i):.0f}" y="{H - 22}" text-anchor="middle" font-size="15" fill="{INK}">{x[0]}</text>'
                 f'<text x="{X(i):.0f}" y="{H - 6}" text-anchor="middle" font-size="13" fill="#8a8178">{x[2]}건</text>')
    if me and str(me[0]) in xs:
        i = xs.index(str(me[0]))
        g.append(f'<circle cx="{X(i):.0f}" cy="{Y(me[1]):.0f}" r="9" fill="{OR}" stroke="#fff" stroke-width="3"/>'
                 f'<text x="{X(i) - 12:.0f}" y="{Y(me[1]) - 14:.0f}" text-anchor="end" font-size="16" font-weight="700" fill="{OR}">{E(me[2])} {man(me[1])}</text>')
    return f'<svg viewBox="0 0 {W} {H}" {FONT} role="img">{"".join(g)}</svg>'


def svg_dots(rows):
    W, rh, lw = 480, 42, 140
    vs = [r[1] for r in rows]
    lo, hi = min(vs) * 0.8, max(vs) * 1.08
    X = lambda v: lw + (W - lw - 110) * (v - lo) / (hi - lo)
    H = rh * len(rows) + 10
    g = [f'<line x1="{lw}" x2="{W - 110}" y1="{H - 4}" y2="{H - 4}" stroke="{LN}"/>']
    for i, (name, v, hl) in enumerate(rows):
        y = 8 + i * rh + 14
        g.append(f'<text x="{lw - 10}" y="{y + 5}" text-anchor="end" font-size="15" fill="{INK}" font-weight="{700 if hl else 400}">{E(name)}</text>'
                 f'<line x1="{lw}" x2="{X(v):.0f}" y1="{y}" y2="{y}" stroke="{LN}" stroke-width="2"/>'
                 f'<circle cx="{X(v):.0f}" cy="{y}" r="{9 if hl else 7}" fill="{OR if hl else GR}"/>'
                 f'<text x="{X(v) + 14:.0f}" y="{y + 6}" font-size="15" font-weight="700" fill="{OR if hl else INK}">{man(v)}</text>')
    return f'<svg viewBox="0 0 {W} {H}" {FONT} role="img">{"".join(g)}</svg>'


def svg_cost(rows):
    W, H, l = 480, 150, 6
    tot = sum(r[1] for r in rows)
    cols = [GR, "#7a9a8a", OR, "#f4b183", GY]
    g, x = [], l
    for i, (name, v) in enumerate(rows):
        w = (W - 2 * l) * v / tot
        g.append(f'<rect x="{x:.0f}" y="20" width="{w:.0f}" height="46" fill="{cols[i % len(cols)]}"/>')
        g.append(f'<rect x="{l + i * 158}" y="90" width="16" height="16" rx="3" fill="{cols[i % len(cols)]}"/><text x="{l + i * 158 + 22}" y="104" font-size="15" fill="{INK}">{E(name)}</text>'
                 f'<text x="{l + i * 158 + 22}" y="128" font-size="17" font-weight="700" fill="{INK}">{v:,.1f}억</text>')
        x += w
    g.append(f'<text x="{W - l}" y="14" text-anchor="end" font-size="16" font-weight="700" fill="{INK}">합계 약 {tot:,.1f}억</text>')
    return f'<svg viewBox="0 0 {W} {H}" {FONT} role="img">{"".join(g)}</svg>'


def table(head, rows, me=None):
    isnum = lambda c: bool(re.match(r"^[\d,.\-~%억만원평건 ]+$", str(c)))
    h = "".join(f'<th{" class=n" if i and isnum(rows[0][i]) else ""}>{E(str(c))}</th>' for i, c in enumerate(head))
    b = "".join(f'<tr{" class=me" if j == me else ""}>' + "".join(f'<td{" class=n" if i and isnum(c) else ""}>{E(str(c))}</td>' for i, c in enumerate(r)) + "</tr>"
                for j, r in enumerate(rows))
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def fig(n, b, svg):
    return (f'<figure class="fig" id="f{n}">{f"<figcaption><b>{E(b.get("h", ""))}</b></figcaption>" if b.get("h") else ""}{svg}'
            f'<p class="cap">{E(b.get("cap", ""))}</p><button type="button" class="sv" data-f="f{n}">이미지로 저장</button></figure>')


def blocks(p):
    out, n = [], 0
    for b in p["blocks"]:
        t = b["t"]
        if t == "text":
            out.append((f'<h2>{E(b["h"])}</h2>' if b.get("h") else "") + b["html"])
            continue
        if t == "table":
            out.append((f'<h2>{E(b["h"])}</h2>' if b.get("h") else "") + table(b["head"], b["rows"], b.get("me")) + f'<p class="cap">{E(b.get("cap", ""))}</p>')
            continue
        if t == "why":
            out.append(f'<h2>{E(b["h"])}</h2><div class="why">' + "".join(
                f'<div><span class="no">{i}</span><div><b>{E(x[0])}</b><em class="{"ok" if x[2] == "자료" else "gs"}">{"자료로 확인" if x[2] == "자료" else "현장 판단"}</em><p>{x[1]}</p></div></div>'
                for i, x in enumerate(b["items"], 1)) + '</div><p class="cap">‘자료로 확인’은 실거래·건축물대장 숫자로 확인한 내용, ‘현장 판단’은 숫자를 바탕으로 한 안형준 수석의 해석입니다. 매수인의 실제 목적과 다를 수 있습니다.</p>')
            continue
        if t == "tips":
            out.append((f'<h2>{E(b["h"])}</h2>' if b.get("h") else "") + '<div class="tips">' + "".join(f'<div><b>{E(a)}</b><p>{c}</p></div>' for a, c in b["items"]) + "</div>")
            continue
        n += 1
        svg = {"bars": lambda: svg_bars(b["rows"], b.get("unit", "만원")), "area": lambda: svg_area(b["rows"]),
               "trend": lambda: svg_trend(b["rows"], b.get("me")), "dots": lambda: svg_dots(b["rows"]),
               "cost": lambda: svg_cost(b["rows"])}[t]()
        out.append(fig(n, b, svg))
    return "".join(out)


def plain(s):
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|li|tr|h\d|div)>", "\n", s)
    s = re.sub(r"<li>", "· ", s)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def blog_text(p, url):
    """네이버 블로그에 붙여 넣을 글. [사진 N]은 '이미지로 저장'한 그래프를 넣을 자리."""
    out = [p["title"], p["sub"], "", " / ".join(f"{k[1]} {k[0]}" for k in p["kpi"]), "",
           "[사진: 건물 사진 또는 카카오맵 위치]", "", "■ 3줄 요약"] + ["· " + plain(x) for x in p["points"]] + ["", "■ 거래 개요"] + [f"· {a}: {b}" for a, b in p["overview"]]
    n = 0
    for b in p["blocks"]:
        if b.get("h"):
            out += ["", "■ " + b["h"]]
        if b["t"] == "text":
            out.append(plain(b["html"]))
        elif b["t"] == "table":
            out += [" | ".join(map(str, r)) for r in [b["head"]] + b["rows"]]
        elif b["t"] == "tips":
            out += [f"· {a}: {plain(c)}" for a, c in b["items"]]
        elif b["t"] == "why":
            out += [f"{i}. {x[0]} ({'자료로 확인' if x[2] == '자료' else '현장 판단'})\n{plain(x[1])}" for i, x in enumerate(b["items"], 1)]
        else:
            n += 1
            out.append(f"[그래프 {n}] {b.get('cap', '')}")
    out += ["", f"\"{plain(p['take'])}\" - 안형준", "", "■ 자주 묻는 질문"]
    for f in p["faq"]:
        out += [f"Q. {f['q']}", f"A. {f['a']}", ""]
    out += [f"자료: {p['sources']}", "", f"지도·그래프와 함께 보기: {url}",
            "빌딩 매각·매입 상담 | 원빌딩부동산중개(주) 안형준 수석 010-8784-4935", "", " ".join("#" + t.replace(" ", "") for t in p["tags"])]
    return "\n".join(out)


CSS = """*{box-sizing:border-box}body{margin:0;background:#faf7f2;color:#1d1b19;font:17px/1.8 "Pretendard","Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all}
a{color:#a9480d}header{border-bottom:1px solid #e3dcd1;background:#f6f2eb;position:sticky;top:0;z-index:5}
.hd{max-width:860px;margin:0 auto;padding:12px 22px;display:flex;align-items:center;justify-content:space-between;gap:12px}
.hd a.lg{display:flex;align-items:center;gap:8px;color:#1d1b19;text-decoration:none;font-weight:800;font-size:18px}
.hd nav a{margin-left:14px;font-size:15px;color:#5f5850;text-decoration:none}
main{max-width:860px;margin:0 auto;padding:30px 22px 80px}
.eb{color:#c2560f;font-weight:700;font-size:14px;margin:0 0 10px}
h1{font-size:32px;line-height:1.35;margin:0 0 10px;letter-spacing:-.02em}.sub{font-size:18px;color:#5f5850;margin:0 0 12px;line-height:1.6}
.meta{font-size:14px;color:#8a8178}
.kpi{display:grid;grid-template-columns:repeat(var(--n),1fr);margin:26px 0;background:#1d1b19;color:#fff;border-radius:10px;overflow:hidden}
.kpi div{padding:18px 16px;border-left:1px solid #3a3632}.kpi div:first-child{border-left:0}.kpi b{display:block;font-size:24px;line-height:1.2;letter-spacing:-.02em}.kpi div:first-child b{color:#f4a061}.kpi span{font-size:13px;color:#cfc7bc}
.loc{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:6px 0 8px}.loc>div{height:280px;border-radius:10px;overflow:hidden;background:#e9e3d9}.loc img{width:100%;height:100%;object-fit:cover}
.sum{background:#fff;border:1px solid #e3dcd1;border-radius:10px;padding:18px 22px;margin:26px 0}.sum b.t{display:block;font-size:14px;color:#c2560f;margin-bottom:6px}
.sum ol{margin:0;padding-left:22px}.sum li{margin:6px 0;line-height:1.6}
h2{font-size:23px;margin:48px 0 12px;letter-spacing:-.01em}h2::before{content:"";display:block;width:28px;height:4px;background:#e2661c;margin-bottom:12px}
p{margin:0 0 14px}
.fig{margin:22px 0;padding:18px 18px 12px;background:#fff;border:1px solid #e3dcd1;border-radius:10px}.fig figcaption{font-size:16px;margin-bottom:10px}.fig svg{width:100%;height:auto;display:block}
.cap{font-size:13.5px;color:#8a8178;margin:8px 0 0;line-height:1.6}.sv{margin-top:8px;font:inherit;font-size:13px;background:none;border:1px solid #e3dcd1;border-radius:6px;padding:4px 10px;color:#5f5850;cursor:pointer}
table{border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid #e3dcd1;padding:9px 8px;text-align:left}th{background:#f1ebe2;font-size:14px}
.ov table{min-width:0!important}.ov th{width:34%;background:#f7f2ea;font-weight:600}.tw{overflow-x:auto;background:#fff;border:1px solid #e3dcd1;border-radius:10px}.tw table{min-width:560px}td.n,th.n{text-align:right;white-space:nowrap}tr.me td{background:#fdf0e6;font-weight:700}
.why{display:flex;flex-direction:column;gap:12px}.why>div{display:flex;gap:14px;background:#fff;border:1px solid #e3dcd1;border-left:5px solid #e2661c;border-radius:10px;padding:16px 18px}.why .no{flex:none;width:30px;height:30px;border-radius:50%;background:#1d1b19;color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;font-size:15px}.why b{font-size:17px}.why em{font-style:normal;white-space:nowrap;display:inline-block;font-size:12px;font-weight:700;margin-left:8px;padding:2px 8px;border-radius:10px;vertical-align:2px}.why em.ok{background:#e6efe9;color:#2f5d4a}.why em.gs{background:#fdf0e6;color:#c2560f}.why p{margin:6px 0 0;font-size:16px;line-height:1.7}.tips{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.tips div{background:#fff;border:1px solid #e3dcd1;border-top:4px solid #2f5d4a;border-radius:10px;padding:16px}.tips div:first-child{border-top-color:#e2661c}.tips b{font-size:16px}.tips p{font-size:15px;line-height:1.65;margin:6px 0 0}
blockquote{margin:40px 0;padding:24px 26px;background:#1d1b19;color:#fff;border-radius:10px;font-size:19px;line-height:1.7}blockquote small{display:block;color:#f4a061;font-size:14px;font-weight:700;margin-bottom:6px}
.faq details{border-bottom:1px solid #e3dcd1;padding:12px 0}.faq summary{font-weight:700;cursor:pointer}.faq p{margin:8px 0 0;color:#3d3833}
.au{display:flex;gap:16px;align-items:center;margin-top:44px;padding:18px;background:#fff;border:1px solid #e3dcd1;border-radius:10px}
.au img{width:72px;height:86px;object-fit:cover;border-radius:6px}.au p{margin:0;font-size:15px;line-height:1.6}
.cta{margin-top:14px;display:flex;gap:10px;flex-wrap:wrap}.cta a,.cta button{flex:1;min-width:150px;text-align:center;padding:14px 10px;border-radius:8px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer;border:1px solid #1d1b19;background:#fff;color:#1d1b19}
.sv,.adm{display:none!important}body.ad .sv{display:inline-block!important}body.ad .adm{display:flex!important}.cta a.on{background:#e2661c;border-color:#e2661c;color:#fff}.tags{margin-top:22px;font-size:14px;color:#8a8178}.note{font-size:13px;color:#8a8178}
.rel{margin-top:34px}.rel a{display:block;padding:12px 0;border-bottom:1px solid #e3dcd1;text-decoration:none;color:#1d1b19}
@media(max-width:640px){h1{font-size:25px}.sub{font-size:16px}.kpi{grid-template-columns:1fr 1fr}.kpi div:nth-child(3){border-left:0}.kpi div{border-top:1px solid #3a3632}.kpi b{font-size:20px}
.loc{grid-template-columns:1fr}.loc>div{height:220px}.tips{grid-template-columns:1fr}.hd nav a{margin-left:10px}.fig{padding:14px 10px 10px}}"""

JS = """
if(/[?&]admin/.test(location.search))document.body.classList.add('ad');
document.getElementById('cp').onclick=function(){var t=document.getElementById('bt').value,b=this;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){b.textContent='복사됐습니다'},function(){var a=document.getElementById('bt');a.hidden=false;a.select();document.execCommand('copy');a.hidden=true;b.textContent='복사됐습니다'})};
function png(f,done){var s=f.querySelector('svg'),c=s.cloneNode(true),vb=s.viewBox.baseVal,k=2,W=vb.width*k,H=vb.height*k+((f.querySelector('figcaption')?70:20));c.setAttribute('width',vb.width*k);c.setAttribute('height',vb.height*k);
 var i=new Image();i.onload=function(){var cv=document.createElement('canvas');cv.width=W+40;cv.height=H+60;var x=cv.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,cv.width,cv.height);x.fillStyle='#1d1b19';x.font='bold 30px sans-serif';var cap=f.querySelector('figcaption');var y=20;if(cap){x.fillText(cap.textContent,20,50);y=70}x.drawImage(i,20,y);x.fillStyle='#8a8178';x.font='22px sans-serif';x.fillText('빌딩브레인 · building-brain.co.kr',20,cv.height-20);
 var a=document.createElement('a');a.download=document.body.dataset.slug+'-'+f.id+'.png';a.href=cv.toDataURL('image/png');a.click();done&&done()};i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(c))}
document.querySelectorAll('.sv').forEach(function(b){b.onclick=function(){png(document.getElementById(b.dataset.f))}});
document.getElementById('all').onclick=function(){var fs=[].slice.call(document.querySelectorAll('.fig'));(function n(){var f=fs.shift();if(f)png(f,function(){setTimeout(n,400)})})()};
(function(){var m=document.getElementById('kmap'),r=document.getElementById('krv');if(!m)return;var lat=+m.dataset.lat,lng=+m.dataset.lng;var s=document.createElement('script');s.src='https://dapi.kakao.com/v2/maps/sdk.js?autoload=false&appkey=KEY';s.onload=function(){kakao.maps.load(function(){var p=new kakao.maps.LatLng(lat,lng);var map=new kakao.maps.Map(m,{center:p,level:3});new kakao.maps.Marker({map:map,position:p});
 if(r){var rv=new kakao.maps.Roadview(r),rc=new kakao.maps.RoadviewClient();rc.getNearestPanoId(p,60,function(id){if(id){rv.setPanoId(id,p);kakao.maps.event.addListener(rv,'init',function(){var proj=rv.getProjection(),vp=proj.viewpointFromCoords(p,0);rv.setViewpoint({pan:vp.pan,tilt:0,zoom:0})})}else r.innerHTML='<p style="padding:20px;color:#8a8178">이 위치는 로드뷰가 없습니다.</p>'})}})};document.head.appendChild(s)})();
""".replace("KEY", KAKAO_JS)


def page(p, rel):
    url = f"{BASE}/column/{p['slug']}.html"
    kpi = "".join(f"<div><b>{E(a)}</b><span>{E(b)}</span></div>" for a, b in p["kpi"])
    if p.get("photo"):
        loc = f'<div class="loc"><div><img src="img/{E(p["photo"])}" alt="{E(p["overview"][1][1] if len(p["overview"]) > 1 else "")} 건물 사진"></div><div id="kmap" data-lat="{p["lat"]}" data-lng="{p["lng"]}"></div></div><p class="cap">위치: 카카오맵</p>'
    elif p.get("lat"):
        loc = f'<div class="loc"><div id="krv"></div><div id="kmap" data-lat="{p["lat"]}" data-lng="{p["lng"]}"></div></div><p class="cap">사진: 카카오맵 로드뷰(촬영 시점에 따라 지금 모습과 다를 수 있습니다) · 위치: 카카오맵</p>'
    else:
        loc = ""
    pts = "".join(f"<li>{x}</li>" for x in p["points"])
    ov = '<div class="tw ov"><table>' + "".join(f"<tr><th>{E(a)}</th><td>{E(str(b))}</td></tr>" for a, b in p["overview"]) + "</table></div>"
    faq = "".join(f"<details><summary>{E(f['q'])}</summary><p>{E(f['a'])}</p></details>" for f in p["faq"])
    rels = "".join(f'<a href="{E(r["slug"])}.html">{E(r["title"])}</a>' for r in rel)
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["summary"],
          "datePublished": p["date"], "dateModified": p["date"], "mainEntityOfPage": url, "inLanguage": "ko",
          "author": {"@type": "Person", "@id": f"{BASE}/#person", "name": "안형준", "jobTitle": "원빌딩부동산중개(주) 수석, 공인중개사", "url": f"{BASE}/ahn-hyungjun.html"},
          "publisher": {"@type": "Organization", "name": "빌딩브레인", "url": BASE + "/", "logo": {"@type": "ImageObject", "url": f"{BASE}/logo-512.png"}},
          "image": f"{BASE}/column/img/{p['photo']}" if p.get("photo") else f"{BASE}/logo-512.png"}
    fq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in p["faq"]]}
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(p['title'])} | 빌딩브레인 사례 분석</title>
<meta name="description" content="{E(p['summary'])}">
<meta name="keywords" content="{E(','.join(p['tags']))}">
<meta name="author" content="안형준">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="빌딩브레인 사례 분석" href="{BASE}/column/rss.xml">
<meta property="og:type" content="article"><meta property="og:site_name" content="빌딩브레인">
<meta property="og:title" content="{E(p['title'])}"><meta property="og:description" content="{E(p['summary'])}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{ld['image']}">
<meta property="article:published_time" content="{p['date']}T10:00:00+09:00">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(fq, ensure_ascii=False)}</script>
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<style>{CSS}</style>
</head>
<body data-slug="{p['slug']}">
<header><div class="hd"><a class="lg" href="../"><img src="../logo-mark.svg" width="22" height="24" alt="">빌딩브레인</a>
<nav><a href="../#column">사례 분석</a><a href="../#sales">매매사례</a><a href="../#ask">상담</a></nav></div></header>
<main><article>
<p class="eb">사례 분석 · {E(p['eyebrow'])}</p>
<h1>{E(p['title'])}</h1>
<p class="sub">{E(p['sub'])}</p>
<p class="meta">글 <a href="../ahn-hyungjun.html">안형준</a> 원빌딩 수석 · 공인중개사 · {p['date'].replace('-', '.')}</p>
<div class="kpi" style="--n:{len(p['kpi'])}">{kpi}</div>
{loc}
<div class="sum"><b class="t">3줄 요약</b><ol>{pts}</ol></div>
<h2>거래 개요</h2>{ov}
{blocks(p)}
<blockquote><small>안형준의 한마디</small>{p['take']}</blockquote>
<h2>자주 묻는 질문</h2><div class="faq">{faq}</div>
<p class="note" style="margin-top:24px">자료: {E(p['sources'])}. 실거래 지번은 국토교통부 공개 원칙대로 일부 가려져 있습니다. 시장 정보이며 특정 부동산의 매매를 권유하지 않습니다.</p>
<p class="tags">{' '.join('#' + E(t) for t in p['tags'])}</p>
</article>
<div class="au"><img src="../me.jpg" alt="안형준"><p><b>안형준</b> 원빌딩부동산중개(주) 수석 · 공인중개사<br>2021년부터 서울 빌딩 매매만 73건, 6,005억 원을 중개했습니다. 2025년 원빌딩 매출 1위, 110클럽 3년 연속.</p></div>
<div class="cta"><a class="on" href="../#ask">이 동네 건물 매각·매입 상담</a><a href="tel:010-8784-4935">전화 010-8784-4935</a></div>
<div class="cta adm"><button type="button" id="cp">네이버 블로그용 글 복사</button><button type="button" id="all">그래프 이미지 모두 저장</button></div>
<div class="rel"><b>다른 사례 분석</b>{rels}<a href="../#column">사례 분석 전체 보기 →</a></div>
</main>
<textarea id="bt" hidden>{E(blog_text(p, url))}</textarea>
<script>{JS}</script>
</body>
</html>
"""


def rss(posts):
    items = "".join(f"""<item><title>{E(p['title'])}</title><link>{BASE}/column/{p['slug']}.html</link><guid>{BASE}/column/{p['slug']}.html</guid>
<description>{E(p['summary'])}</description><pubDate>{datetime.strptime(p['date'], '%Y-%m-%d').strftime('%a, %d %b %Y 10:00:00 +0900')}</pubDate><author>hjahn@wonbuilding.com (안형준)</author></item>""" for p in posts[:50])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>빌딩브레인 사례 분석</title><link>{BASE}/#column</link>
<description>실제로 거래된 서울 빌딩을 국토교통부 실거래로 풀어 보는 안형준 수석의 사례 분석</description><language>ko</language>{items}</channel></rss>
"""


def main():
    posts = [json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(HERE, "posts", "*.json"))]
    posts.sort(key=lambda p: (p["date"], p.get("ym", ""), p["slug"]), reverse=True)
    os.makedirs(os.path.join(SITE, "column", "img"), exist_ok=True)
    for p in posts:
        rel = [q for q in posts if q is not p][:3]
        open(os.path.join(SITE, "column", p["slug"] + ".html"), "w", encoding="utf-8").write(page(p, rel))
    idx = [{k: p.get(k) for k in ("slug", "date", "title", "sub", "summary", "addr", "tags", "eyebrow", "kpi", "photo")} for p in posts]
    json.dump(idx, open(os.path.join(SITE, "columns.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(SITE, "column", "rss.xml"), "w", encoding="utf-8").write(rss(posts))
    sm = os.path.join(SITE, "sitemap.xml")
    s = open(sm, encoding="utf-8").read()
    s = re.sub(r"\s*<url><loc>[^<]*/column/[^<]*</loc>.*?</url>", "", s)
    add = "".join(f"\n  <url><loc>{BASE}/column/{p['slug']}.html</loc><lastmod>{p['date']}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>" for p in posts)
    s = s.replace("\n</urlset>", add + "\n</urlset>")
    open(sm, "w", encoding="utf-8").write(s)
    print(f"칼럼 {len(posts)}편 생성")


if __name__ == "__main__":
    main()
