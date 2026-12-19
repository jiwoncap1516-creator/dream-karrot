# 드림 당근·번장 v41 · 2026-12-19

v40의 2번 탭 `🔍 렌즈`가 실제 브라우저에서 `lens.google.com/v3/upload` HTTP 403 으로 막히던 문제를 고쳤다.

| 항목 | 변경 |
|---|---|
| 원인 | 페이지(github.io)에서 form 을 바로 POST → 브라우저가 `Origin: https://jiwoncap1516-creator.github.io` 를 붙임 → 구글이 403 Forbidden. Origin 이 없거나 `null` 이면 303 → `google.com/search?...&udm=26` |
| 해결 | `allow-same-origin` 없는 sandbox `srcdoc` iframe(`allow-forms allow-scripts allow-popups allow-popups-to-escape-sandbox` · `referrerpolicy=no-referrer`) 안에서 form POST → `Origin: null` · Referer 없음 → 303 → 새 탭은 sandbox 밖에서 렌즈 결과 URL 열기 |
| 사진 전달 | data URL 은 `postMessage` 로 iframe 에만 넘기고(주소창·DOM 에 안 남음), 업로드가 끝나면 iframe 제거. 공개 https 주소는 기존처럼 `uploadbyurl?url=…` |
| 버전 | `sw.js` 캐시 `dream-karrot-v41` · `data-app-version="41"` |

## 검증

- `_test/v41/test_v41.py` — 로컬 42/42 (렌즈 POST 헤더 `Origin: null`, Referer 없음, iframe sandbox 속성, hl=ko/th/en, 7번째 카드 비동기 경로 포함)
- `_test/v41/lens_e2e_real.py` — 실제 구글 서버 8/8 (가로채기 없음): before 직접 POST 403 → after 303 → `www.google.com/search?vsrid=…&udm=26` 200
- `_test/v41/live_v41_readonly.py` — GitHub Pages 라이브 md5 일치 · 운영 Firestore 쓰기 0건
