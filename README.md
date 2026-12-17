# 빌딩브레인 서울 빌딩 시세

매일 오전 6시 23분쯤 국토교통부 실거래가 오픈API에서 서울 25개 구의 상업업무용과 단독·다가구 매매를 받아 사이트를 갱신합니다.

## 처음 한 번만 할 일
1. [공공데이터포털](https://www.data.go.kr/data/15126463/openapi.do)에서 "국토교통부_상업업무용 부동산 매매 실거래가 자료"와 [단독/다가구 매매 실거래가 자료](https://www.data.go.kr/data/15126465/openapi.do)를 활용신청하고 인증키를 받습니다. 인증키 하나로 둘 다 씁니다.
2. GitHub에서 공개(Public) 저장소를 만들고 이 폴더의 파일을 모두 올립니다. `.github` 폴더도 꼭 포함하세요.
3. 저장소 Settings > Secrets and variables > Actions > New repository secret에서 이름 `DATA_GO_KR_KEY`, 값에 인증키를 넣습니다. 인증키를 코드나 채팅에 적지 마세요.
4. Settings > Pages에서 Source를 `GitHub Actions`로 바꿉니다.
5. Actions > "실거래 갱신과 배포" > Run workflow를 누릅니다. 첫 실행은 36개월을 모두 받으므로 시간이 더 걸립니다.

## 동작
- 평일과 토요일은 최근 4개월, 일요일은 36개월 전부를 다시 받아 늦은 신고와 해제를 반영합니다.
- 집합건물, 지분거래, 해제된 거래는 뺍니다.
- 수집에 실패하면 기존 데이터를 그대로 두고 GitHub에 실패로 표시합니다.
