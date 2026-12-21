# 파일 목록 (자동 생성)

| 파일 | 크기 | 설명 |
|---|---|---|
| `.github/workflows/update.yml` | 3KB | 자동 수집·배포 워크플로(매일 06:23 KST, main 푸시 때, 수동 실행) |
| `.gitignore` | 0KB |  |
| `README.md` | 1KB | 처음 설정 안내(인증키 등록 등) |
| `fetch_deals.py` | 8KB | 국토교통부 실거래(상업·업무용, 단독·다가구) 수집 → site/deals.csv |
| `fetch_geo.py` | 4KB | 카카오 주소 검색으로 좌표 변환 → site/geo.csv, data/geo.json |
| `fetch_jibun.py` | 8KB | 건축물대장으로 가려진 지번 추정 → site/jibun.csv |
| `logo/logo-proposals.html` | 9KB | 로고 시안 3개(A안 채택) |
| `site/ahn-hyungjun.html` | 8KB | 안형준 프로필 페이지(검색·AI 노출용) |
| `site/apple-touch-icon.png` | 4KB |  |
| `site/book.jpg` | 107KB |  |
| `site/columns.json` | 23KB | 사례 분석 칼럼 목록(자동 생성) |
| `site/deals.csv` | 26.7MB | 실거래 데이터(자동 갱신, 2006~현재) |
| `site/dong.geojson` | 311KB | 서울 동 경계(지도용) |
| `site/favicon.svg` | 1KB |  |
| `site/geo.csv` | 602KB | 좌표(자동 갱신) |
| `site/index.html` | 146KB | 사이트 본체(한 파일 SPA: 화면·스타일·스크립트 전부) |
| `site/jibun.csv` | 2.5MB | 지번 추정 결과(자동 갱신) |
| `site/logo-512.png` | 12KB |  |
| `site/logo-mark.svg` | 1KB |  |
| `site/magazine.json` | 5KB | 월간 원매거진 목록 |
| `site/me-hero.jpg` | 46KB |  |
| `site/me-wide.jpg` | 33KB |  |
| `site/me.jpg` | 9KB |  |
| `site/news.json` | 22KB | 부동산 뉴스(매일 자동) |
| `site/privacy.html` | 7KB | 개인정보처리방침 |
| `site/robots.txt` | 0KB | 검색 로봇 설정 |
| `site/sales.json` | 227KB | 주간 매매사례(원빌딩 카드에서 정리) |
| `site/seminar.json` | 0KB | 강의·세미나 목록 |
| `site/sitemap.xml` | 5KB | 사이트맵(칼럼 주소 자동 추가) |
| `site/track.json` | 7KB | 안형준 중개실적 |
| `tools/column/README.md` | 5KB | 사례 분석 칼럼 작성 절차 |
| `tools/column/blog.py` | 8KB | 네이버 블로그용 이미지·원고 생성 |
| `tools/column/build.py` | 27KB | 칼럼 페이지·목록·RSS·사이트맵 생성 |
| `tools/column/comps.py` | 5KB | 칼럼 근거 자료(실거래 비교) 뽑기 |
| `tools/column/make.py` | 8KB | 원고 + 자동 그래프 → posts/*.json |
| `tools/column/specs_2026.py` | 22KB | 2026년 칼럼 원고 |
| `tools/column/specs_2026b.py` | 48KB | 2026년 칼럼 원고(2) |
| `tools/news/README.md` | 2KB | 뉴스 선정·작성 규칙 |
| `tools/sales/README.md` | 2KB | 주간 매매사례 업데이트 절차 |
| `tools/sales/build.py` | 3KB | rec_*.txt → site/sales.json |
| `tools/sales/crop.py` | 2KB | 카드 이미지 확인용 묶음 만들기 |

## 묶음 폴더

| 폴더 | 파일 수 | 크기 | 설명 |
|---|---|---|---|
| `backup/` | 9 | 846KB | 되돌리기용 백업(메뉴 분리 전, 제목 변경 전) |
| `data/` | 1 | 630KB | 좌표 캐시 |
| `site/blogkit/` | 3 | 66KB | 네이버 블로그 꾸미기 이미지 |
| `site/column/blog/` | 24 | 215KB | 블로그 붙여넣기용 원고 페이지(자동 생성, 검색 제외) |
| `site/column/` | 25 | 843KB | 칼럼 페이지(자동 생성) |
| `site/column/img/` | 122 | 12.1MB | 칼럼 대표 이미지·그래프 PNG(자동 생성) |
| `site/magazine/` | 96 | 389.6MB | 원매거진 PDF·표지(48권) |
| `tools/column/posts/` | 24 | 206KB | 칼럼 완성 데이터(JSON) |
| `tools/column/specs/` | 22 | 82KB | 칼럼 원고(JSON) |
| `tools/sales/` | 6 | 213KB | 매매사례 원자료(카드 판독 기록) |
