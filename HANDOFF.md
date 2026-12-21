# 빌딩브레인(www.building-brain.co.kr) 인수인계 문서

작성: 2026-12-21 · 운영 안형준(원빌딩부동산중개(주) 수석)

## 1. 한눈에
- **소스 위치:** GitHub 저장소 `ahj8777-crypto/building-brain` (공개 저장소, 기본 브랜치 `main`)
  https://github.com/ahj8777-crypto/building-brain
- **배포:** GitHub Pages. `site/` 폴더가 그대로 웹사이트입니다. 빌드 도구(Node, 프레임워크) 없음. 순수 HTML·CSS·JS.
- **도메인:** www.building-brain.co.kr (GitHub 저장소 Settings → Pages 의 Custom domain 에 연결, 도메인 업체 DNS에서 GitHub Pages로 연결)
- **자동화:** GitHub Actions 워크플로 1개(`.github/workflows/update.yml`)가 매일 실거래를 수집하고 배포합니다.
- 파일별 설명은 `FILES.md` 를 보세요.

## 2. 구조
```
site/                 ← 배포되는 웹사이트 전체(GitHub Pages가 이 폴더를 올림)
  index.html          ← 메인 화면 전부(한 파일). 화면 전환은 주소의 #해시(#map, #sales, #column, #tools …)
  ahn-hyungjun.html   ← 프로필, privacy.html ← 개인정보처리방침
  *.json, *.csv       ← 화면이 불러오는 데이터(실거래·매매사례·뉴스·매거진·세미나·칼럼 목록)
  column/             ← 사례 분석 칼럼 페이지(자동 생성) · column/blog/ 블로그 원고 · column/img/ 이미지 · column/rss.xml
  magazine/           ← 원매거진 PDF 48권(약 390MB)
fetch_deals.py        ← 국토교통부 실거래 API 수집 → site/deals.csv
fetch_jibun.py        ← 건축물대장 API로 지번 추정 → site/jibun.csv
fetch_geo.py          ← 카카오 주소 검색으로 좌표 → site/geo.csv
tools/sales/          ← 주간 매매사례(원빌딩 카드) → site/sales.json
tools/column/         ← 사례 분석 칼럼 생성기(comps → make → build → blog)
tools/news/           ← 뉴스 작성 규칙
backup/               ← 디자인 변경 전 백업(되돌리기용)
```

## 3. 배포 방법
1. `main` 브랜치에 커밋·푸시하면 워크플로가 자동으로 `site/`를 GitHub Pages에 배포합니다(3~5분).
   - 푸시 때는 실거래 수집을 건너뛰고 바로 배포합니다.
2. 매일 06:23(KST) 예약 실행: 실거래 수집 → 지번·좌표 갱신 → 바뀐 데이터 커밋(`deal-bot`) → 배포.
   - 받기는 최대 110분, 넘으면 받은 만큼 저장하고 다음 날 이어서 받습니다. 일요일은 최근 4년을 다시 점검합니다.
3. 수동 실행: GitHub → Actions → '실거래 갱신과 배포' → Run workflow.
4. 같은 그룹(`concurrency: site`)으로 묶여 있어, 대기 중인 실행은 새 푸시가 오면 취소됩니다. **수집이 대기 중일 때 푸시하면 그 수집이 취소**되니 주의.

### 로컬에서 보기
```
cd site && python3 -m http.server 8000   # http://localhost:8000
```
(카카오 지도는 등록 도메인에서만 열립니다. 로컬에서는 지도 대신 대체 화면이 나옵니다.)

## 4. 비밀값·외부 서비스 (소스에 없음, 인수자가 직접 확인)
| 항목 | 어디에 | 용도 |
|---|---|---|
| `DATA_GO_KR_KEY` | GitHub 저장소 Settings → Secrets and variables → Actions | 공공데이터포털 실거래·건축물대장 API 인증키 |
| `KAKAO_REST_KEY` | 같은 곳 | 카카오 주소→좌표 변환(REST 키) |
| 카카오 JavaScript 키 | `site/index.html`, `tools/column/build.py` 안(공개 키, 도메인 제한) | 지도·로드뷰 표시. 카카오 개발자센터에서 사이트 도메인 등록 필요 |
| 상담 신청 저장 | `site/index.html`의 `LEAD_URL`(Google Apps Script) → 안형준 수석의 Google 시트 | 상담·입사지원·세미나 신청 저장 |
| 검색 등록 | 네이버 서치어드바이저(사이트 인증 메타태그 index.html), 구글 서치 콘솔 | 사이트맵 `sitemap.xml`, 칼럼 RSS `column/rss.xml` |

비밀값은 GitHub에서 값을 다시 볼 수 없습니다. 키 재발급·교체 시 새 값으로 덮어쓰면 됩니다.

## 5. 사람이 돌리는 정기 작업(저장소 밖, Claude 예약 작업)
저장소에는 없고 안형준 수석의 Claude 계정에 예약돼 있습니다. 인수 후 다른 방식으로 바꾸려면 아래 절차 문서를 그대로 따르면 됩니다.
- 매일 06:41 부동산 뉴스 → `site/news.json` (절차: `tools/news/README.md`)
- 매주 화 10:17 주간 매매사례 → `site/sales.json` (원본: 안형준 수석 Google Drive 「빌딩브레인 매매사례」 폴더, 절차: `tools/sales/README.md`)
- 매주 월·목 10:37 사례 분석 칼럼 1편 (절차: `tools/column/README.md`)
- 매일 08:23 실거래 수집 상태 점검·알림

## 6. 알아둘 점
- 데이터 출처: 국토교통부 실거래가 공개시스템(상업·업무용, 단독·다가구), 건축물대장. 지번은 공개 원칙대로 일부 가려져 있습니다.
- `site/deals.csv`가 26MB 이상이라 첫 로딩이 무겁습니다. 필요하면 연도별로 나눠 최근 3년만 먼저 불러오도록 바꾸는 것을 권합니다.
- 칼럼의 블로그용 버튼은 주소 끝에 `?admin`을 붙일 때만 보입니다. 하단 '데이터 관리'도 `?admin`에서만 보입니다.
- `site/index.html` 끝의 `self.claude?.hot` 스크립트는 편집 미리보기용 보조 코드로, 실제 사이트에서는 동작하지 않습니다. 지워도 됩니다.
- 사이트 운영 주체·개인정보처리자는 `privacy.html`에 (주)사람다움으로 적혀 있습니다.
