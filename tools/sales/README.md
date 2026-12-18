# 매매사례 주간 업데이트 절차

원본: 안형준 수석 구글 드라이브 「빌딩브레인 매매사례」 폴더 (id 1n_1aBU6Bk4KG9b06mpa8ONnHFgMv9dt6)
 - 그 안에 날짜 폴더(YYYYMMDD) 단위로 원빌딩 주간 매매사례 카드(PNG/JPG)가 올라온다. 연도 폴더(2025, 2026) 아래에 날짜 폴더가 있을 수도 있다.
사이트 데이터: site/sales.json (tools/sales/build.py 가 rec_*.txt 로 만든다)

1. site/sales.json 의 weeks 에 없는 날짜 폴더만 찾는다.
2. 그 폴더 이미지를 받아 작업 폴더/<YYYYMMDD>/ 에 둔다.
3. `python3 tools/sales/crop.py <작업폴더> /tmp/sales_<태그>` → cards.json 과 b_*.jpg (6장씩) 생성.
   cards.json 을 tools/sales/cards_<태그>.json 으로 복사한다 (f 경로는 상관없음, wk 만 쓴다).
4. b_*.jpg 를 한 장씩 직접 보고 카드마다 한 줄씩 tools/sales/rec_<태그>.txt 에 적는다 (형식은 build.py 맨 위).
   - 금액이 '1.405억'처럼 보이면 1,405억이다 (대지×평당으로 확인).
   - 매수자 '개인'은 그대로 '개인'. 대출 칸이 '없음/신탁/확인불가'면 그 글자를 그대로.
   - 주소는 '구 동 지번'만 (서울시 빼고). 여러 필지는 '14-1, 14-5'처럼.
5. `python3 tools/sales/build.py` 로 site/sales.json 을 다시 만들고, 건수와 주간이 늘었는지 확인한다.
6. 커밋·푸시하면 GitHub Actions가 카카오 좌표를 찾아 지도 핀과 함께 배포한다.
사진·지도 캡처 이미지는 사이트에 올리지 않는다 (저작권). 글자 정보만 옮긴다.
