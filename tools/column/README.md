# 사례 분석 칼럼 (매주 월·목)

빌딩브레인 '매매사례 > 사례 분석 칼럼'에 실제 거래 한 건을 분석한 글을 올린다.
글은 `tools/column/posts/<slug>.json` 하나, 페이지는 `python3 tools/column/build.py`가 만든다.

## 새 방식(권장): 원고만 쓰고 나머지는 자동
- `tools/column/specs_2026.py`, `specs_2026b.py`의 원고 형식(S(...))을 보고 새 원고를 `tools/column/specs/<slug>.json`으로 쓴다
  (필드: slug, date, addr, eyebrow, title, sub, summary, tags, points[3], t1{h,html}, why[[제목,설명,"자료"|"추정"]×3], t2(선택), tips[3], take, faq[3], rebuild).
- `python3 tools/column/make.py $PWD/tools/column/specs/<slug>.json` → 그래프·표·개요가 자동으로 붙은 posts/<slug>.json
- `python3 tools/column/build.py` → `python3 tools/column/blog.py <slug>`(블로그용 이미지·원고; playwright 필요, 설치 안 되면 건너뛰고 보고)
- **핵심은 '매수인은 왜 샀을까'(why) 3개**: 고객이 가장 궁금해하는 부분. 숫자로 확인되는 것은 "자료", 해석·추측은 "추정"으로 반드시 구분.
  위치(대로변·역세권·코너), 매수인 정체(법인·기관), 용도(사옥·플래그십), 개발 계획은 자료가 없으면 전부 "추정"이고 '현장 확인 필요'를 적는다.
- 보고할 때 "추정"으로 쓴 판단을 목록으로 따로 적어 안형준 수석이 맞는지 확인할 수 있게 한다.

## 순서
1. `git pull` 후 `python3 tools/column/comps.py --list 40` 으로 아직 안 쓴 최근 사례를 본다.
2. 고를 때 기준
   - `comps.py "<주소>"` 결과에 **deal(국토교통부 실거래와 일치)이 있는 사례만** 쓴다. 추정가만 있는 사례는 쓰지 않는다.
   - 이야깃거리가 있는 것: 동 중앙값과 크게 다른 평당가, 용도지역 차이, 구옥(토지 거래), 신축·리모델링, 대형 거래, 같은 금액 다른 결과 등.
   - 최근 2편과 같은 동·같은 주제는 피한다. 강남 쏠림을 피하고 성수·마포·용산·종로·송파 등도 섞는다.
3. `comps.py` 출력 숫자만 쓴다. 지하철역 거리, 임차인, 수익률, 매수자 이름처럼 자료에 없는 사실은 쓰지 않는다(매수자는 '법인/개인'도 자료가 있을 때만).
   - 연면적은 지하 포함이므로 용적률을 계산하지 않는다.
   - 용적률 상한은 서울시 도시계획 조례 값만 쓴다(1종 150, 2종 200, 3종 250, 준주거 400, 일반상업 800, 근린상업 600%).
   - 신축 추정은 사이트 계산기 기준(신축 1,300만원/평, 대수선 700만원/평, 지하는 층당 대지의 80%, 취득세 등 4.6%)이며 '대략적 계산'이라고 밝힌다.
   - 모든 퍼센트·평당가는 직접 계산해 다시 확인한다.
4. 글 구성 — 반드시 이미 올린 글(posts/cheongdam-3-16-land-220eok.json, samseong-158-25-office-480eok.json)을 열어 같은 구조로 쓴다. 필드 설명은 build.py 머리말.
   - **읽기 쉽게, AI 티 안 나게**: 제목에 줄표(—) 쓰지 않기, 질문형·이유형 제목("~에 팔린 이유", "비싸게 산 걸까"), 문단은 2~3문장, 현장 중개사가 말하듯("저는 ~로 읽습니다", "한번 보세요"). 같은 표현 반복·과장 금지.
   - lat, lng 는 comps.py 출력값을 넣는다(지도·로드뷰가 자동으로 붙음). 건물 사진이 있으면 site/column/img/<slug>.jpg 로 넣고 photo 필드에 파일명.
   - kpi 4개(금액, 대지 평당, 핵심 숫자 2개), points 3줄(<strong>으로 핵심 강조), overview 표
   - blocks: 글과 그래프를 번갈아. 최소 그래프 4개 — area(대지·연면적·신축 가능), bars 또는 dots(같은 동 비교), trend(comps.py 연도별중앙값 + 이 거래 점), 해당되면 cost(신축 원가). 그 뒤 table(비교 거래 자세히, 첫 줄 이 거래 me:0), 마지막 tips 3개(파는 분/사는 분/둘 다)
   - take 한 문장, faq 3개, tags 6~8개, eyebrow '구 동 · 성격'
   - 본문 글자는 2,000~3,000자. 숫자는 그래프로 보여주고 글은 해석만.
   - slug: `<동로마자>-<지번>-<성격>-<금액>eok`, date: 오늘(한국 날짜)
5. `python3 tools/column/build.py` → site/column/*.html, site/columns.json, sitemap 갱신
6. 실거래 수집('실거래 갱신과 배포' 워크플로)이 진행 중이면 끝날 때까지 기다렸다가 커밋·푸시한다(겹치면 수집이 취소될 수 있음).
   커밋 작성자: `git -c user.name="ahj8777-crypto" -c user.email="370255138+ahj8777-crypto@users.noreply.github.com"`
