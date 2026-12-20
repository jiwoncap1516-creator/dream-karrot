# DREAM KARROT v50 — 🔄 서버 재연결 · 새로고침 (헤더 알약 · 끊김 배너 · 자동 재구독)

기준: v49 main `17ddc15`. 승인 시안: `work/_reconnect_btn_preview` (`README.md` · `preview_karrot_reconnect_390.png` · `_check_karrot_offline_390.png`) 그대로.

## 바뀐 것

### 1) 헤더 제목 옆 알약 `[🔄 ● 실시간]` / `[🔄 ● 끊김]` / `[🔄 ● 연결 중…]`
- 헤더 제목 줄(`.brand-row` > `#brandTitle` 옆)에 알약 버튼 `#btnNet.netpill` 을 넣었습니다. 1번 탭을 포함한 전체 화면 공통 헤더이고, 헤더가 `position:sticky` 라 스크롤해도 따라옵니다.
- 승인 시안 CSS 그대로 — 높이 23px · 글자 11px · 초록 점(●, `#16A34A`) + 연초록 배경(`--g-tint`)·테두리(`--g-line`). 탭 영역은 투명 `::after`(inset -7px -2px)로 넓혔습니다.
- 320px 좁은 폰(`max-width:359px`)에서는 글자를 숨기고 **`🔄 ●`** 만 보입니다.
- 상태: 정상 `실시간`, 끊김 `끊김`, 연결 중 `연결 중…`(🔄 아이콘 회전 0.8s). `document.documentElement[data-net]` = `live | busy | off`, `body.net-busy` / `body.net-off`.
- 헤더 높이가 바뀌면 `paintTopH()` 로 sticky 툴바 위치(`--topH`)도 함께 갱신합니다.

### 2) 노란 배너 — 끊김/연결 중일 때만
- sticky 헤더 안쪽 아래에 꽉 차게 붙는 `#netBar.netbar` 버튼(승인 시안 그대로 노란 그라데이션).
  - 끊김: **`⚠️ 끊김 → 🔄 누르면 바로 복구`**
  - 연결 중: **`🔄 서버에서 다시 불러오는 중…`**
- 평소(`live`)에는 `hidden` 이라 화면을 차지하지 않습니다. **배너를 눌러도 재연결**됩니다.

### 3) 🔄 알약·배너를 탭하면 — 서버 재연결 · 새로고침 (`netRefresh()`)
1. **로컬은 건드리지 않습니다** — `dkpw_*`(상품·meta·초안) · `LS_UI`(`dkpw_ui_v1`) · `LS_SHARE_DRAFT`(`dkpw_share_draft_v1`) · `LS_DELETED`(`dkpw_deleted_v40`) · IndexedDB 사진 · 입력 중인 칸(값·포커스·커서 위치 — `focusin/input/focusout` 로 기억했다가 성공 후 `netRestoreInput()` 로 되돌림).
2. **서비스워커 캐시만 삭제** — `caches.keys()` 에서 `dream-karrot-` 로 시작하는 캐시만 `caches.delete(...)`, 이어서 `navigator.serviceWorker.getRegistration().then(r => r.update())`. 다른 앱 캐시·Firestore 데이터·사진은 건드리지 않습니다.
3. **서버에서 직접 최신 데이터** — 구독(`onSnapshot`)은 캐시된 스냅샷을 먼저 줄 수 있어서 `getDocsFromServer`(meta 는 `getDocFromServer`)로 현재 작업 공간의 **items · share · meta · seller(dispatches · done · k2trash) · ksales** 를 직접 읽어 **기존 병합 규칙**(`applyRemoteItems` · `applyShareQuery` · `applyMetaSnap` · `KS_S` · `KS_H`, 당근셀러 B 작업 공간은 `sksApply` · `sksApplySalesSnap`)으로 반영한 뒤 `render()` + `renderKs(true)` / `renderShare()` / `paintShareBadge()`.
   - `applyMetaSnap` · `applyShareQuery` · `sksApplySalesSnap` 은 v50에서 실시간 듣기와 새로고침이 함께 쓰도록 분리한 함수입니다(동작 규칙 동일).
4. **실패**(아직 429 · 오프라인 · 12초 시간 초과 `NET_FETCH_TIMEOUT_MS`) → `끊김` 유지 + 토스트 **`⚠️ 서버가 아직 바쁘거나 인터넷이 끊겼어요 · 잠시 뒤 다시 눌러 주세요`** (오프라인이면 서버에 묻지 않고 바로).
5. **성공** → 구독을 다시 붙이고(`netRebind()`) **`실시간` 복귀 · 배너 숨김 · `aria-busy` 해제**. 병합 뒤 Firestore **쓰기 0건**.

### 4) 조용한 자동 재구독 — `visibilitychange`(visible) · `pageshow` · `online`
- 앱이 다시 보이게 될 때(`visibilitychange` + `visibilityState === 'visible'`, `pageshow`), **마지막 스냅샷 60초 초과**(`NET_STALE_MS`) 또는 **구독 오류**(`sync.err` · `share.err` · `KS_S.mode==='err'` · `KS_H.mode==='err'`) 또는 재연결 실패 상태면
  - `stopAllListeners()` → `startSync()` → `bindWorkspaceListeners()` (이미 `live` 면 `startSync()` 가 바로 `live` 를 돌려주므로 `bindWorkspaceListeners()` 를 직접 부름 — `netRebind()`)
  - `navigator.serviceWorker.getRegistration().then(r => r.update())` 확인
  - **조용히** 처리(3.2초 토스트 억제)하고 화면·스크롤·입력값은 유지합니다.
- `offline` 이벤트 → 즉시 `끊김`. `online` 이벤트 → 같은 자동 재구독 + 밀린 저장 전송(`schedulePush()`).
- `paintSync()` 가 `netPaint()` 를 함께 불러 `data-sync` 와 `data-net` 이 같은 흐름을 따릅니다.
- 끊김 판정: `navigator.onLine === false` · `onSnapshot` 오류 콜백 · 재연결 실패. 실시간 복귀: `online` · 다음 스냅샷 도착(`netTouch()`) · 재연결 성공.

### 5) 한·태·영 (`DICT_V50`, REV 자동)
- `실시간` / `끊김` / `연결 중…` / `⚠️ 끊김 → 🔄 누르면 바로 복구` / `🔄 서버에서 다시 불러오는 중…` / `서버 재연결 · 새로고침`(+ title) / 실패 토스트.
  - ไทย: `เรียลไทม์` · `ขาดการเชื่อมต่อ` · `กำลังเชื่อมต่อ…` · `⚠️ ขาดการเชื่อมต่อ → กด 🔄 เพื่อเชื่อมต่อใหม่ทันที` · `🔄 กำลังโหลดใหม่จากเซิร์ฟเวอร์…`
  - EN: `Live` · `Offline` · `Connecting…` · `⚠️ Offline → tap 🔄 to reconnect` · `🔄 Reloading from server…`
- `DICT_V50` 을 `REV` 구성 전에 합쳐 태국어↔영어로 바로 바꿔도 알약·배너가 다시 번역됩니다.

### 6) 기타
- `sw.js` `CACHE = 'dream-karrot-v50'` · `index.html` `data-app-version="50"`.
- `tools/build_release.py` SOURCE 목록에 `RELEASE_v50.md` 추가.

## 변경 파일
`index.html`(v50) · `sw.js`(`dream-karrot-v50`) · `README.md` · `RELEASE_v50.md` · `tools/build_release.py` · `tests/meta_new_device_results.json`(재실행). 검사 스크립트·결과는 gitignore 된 `_test/v50/`.

## 검증
- **로컬 `?mock=1` 전수 `_test/v50/test_v50.py` — 83/83 PASS** (실제 index.html · 메모리 목 Firestore · 외부 요청 0 · 콘솔 오류 0). 스크린샷 `_test/v50/shots/` (`v50_01_live_390.png` · `v50_02_busy_390.png` · `v50_03_refreshed_390.png` · `v50_04_off_390.png` · `v50_05_offline_390.png` · `v50_06_sub_error_390.png` · `v50_07_th_off_390.png` · `v50_08_en_off_390.png` · `v50_09_kship_after_390.png` · `v50_10_320_live.png` · `v50_11_320_off.png` · `v50_12_seller_390.png`).
  - 390: 알약 위치(제목 오른쪽 · 언어바 왼쪽 · 같은 줄) · 겹침/넘침/잘림 0 · 색/크기.
  - 🔄 탭: 직후 `data-net=busy` · `aria-busy=true` · 🔄 회전 · 배너 `🔄 서버에서 다시 불러오는 중…` → 성공 후 `실시간`·배너 숨김.
  - 원격(구독 모름) 변경 병합: iK2 이름/가격 · 신규 iK9 · meta `A035` · 공유함 s1(배지 1) · ksales iQ1(오늘 합계 +41,000) · seller sd9 · 카드 4→5건.
  - 로컬 유지: `dkpw_*` · `LS_UI` · `LS_SHARE_DRAFT` · `LS_DELETED` · IndexedDB 사진 · 입력값·포커스·커서 · 스크롤. 캐시는 `dream-karrot-*` 만 삭제(다른 캐시 유지) — 실제 서비스워커 등록 상태에서도 확인.
  - 실패(429) → `끊김`+배너+토스트, 다시 성공 → `실시간`. offline/online 이벤트 · `visibilitychange`(60초 초과) · `pageshow` · 구독 오류 뒤 자동 재구독(구독 수 증가 · 토스트 없음 · 입력/스크롤 유지).
  - 한·태·영 알약·배너 번역 · 배너 탭 재연결 · 320px `🔄 ●` 만 · 당근셀러(B, PIN 4545)에서도 동작.
- **v49 회귀 `_test/v50/test_v49_regression_v50.py` — 116/116 PASS** (v49 기능 검사를 v50 index.html 에서 그대로 — 버전 기대값만 50).
- **공식 회귀** — `tests/test_daily_sales.py` **180/180**(Asia/Seoul·UTC·America/Los_Angeles) · `tests/test_meta_new_device.py` **25/25**.
- **클라우드 `_test/v50/test_v50_cloud.py` (테스트 구역 `shops/dream-test50`) — 34/34 PASS**
  - 두 폰 A·B: A 지시서 4건 → B 실시간 · A031 ✅ 출고완료 → B 실시간 · B ↩️ 복구 → A 실시간 · 양쪽 알약 `[🔄 실시간]`.
  - B 🔄 탭 → 연결 중… → `실시간` 복귀 · 카드 4건 · 검색어/스크롤/로컬 유지 · 실패 토스트 없음 · 운영 지문 동일(쓰기 0).
  - B 실제 오프라인(`set_offline`) → 즉시 `[🔄 끊김]`+노란 배너 → A 가 A033 생성(카드 5건) → 오프라인 B 는 4건 → B 온라인 → 자동 재구독 → A033 실시간 도착(1.48초)·`실시간` 복귀.
  - B `visibilitychange`(60초 초과) → 조용히 자동 재구독 → A034 실시간 도착(0.52초).
  - 테스트 구역 정리 완료 · 운영 `shops/dream` · `shops/dream-karrot-only` 앞뒤 지문 동일(쓰기 0).
- **라이브 `?v=50` 읽기 전용** — `python3 _test/v50/live_v50_readonly.py` (운영 Firestore Write/:commit 채널 차단 · 출고완료·복구·저장 클릭 없음): **25/25 PASS** (Firestore 쓰기 시도 **0건** · externalBlocked 0 · 앱 콘솔 오류 0).
  - 서빙된 `index.html` sha256 == 로컬 `index.html` (`eff17c5a2ffc489e…`) · `data-app-version="50"` · `sw.js` `dream-karrot-v50` · PIN 1515 입장 · 운영 데이터 **출고 대기 9건 / 출고완료 14건** 표시.
  - 알약 `[🔄 ● 실시간]` 이 헤더 제목 오른쪽·언어바 왼쪽·같은 줄, 겹침·넘침·잘림 0, 연초록 배경·초록 점, 높이 23px.
  - 🔄 탭 직후 `연결 중…`(`aria-busy=true`·아이콘 회전·배너 `🔄 서버에서 다시 불러오는 중…`) → `실시간` 복귀. 오프라인 → `[🔄 끊김]` + 노란 배너 → 오프라인에서 🔄 탭 시 실패 토스트 → 온라인 복귀 자동 재구독 → `실시간`.
  - `visibilitychange`(마지막 스냅샷 60초 초과) 조용히 자동 재구독 · 한·태·영 알약·배너 · 320px `🔄 ●` 만 · 320px 끊김 배너(넘침 0).
  - 스크린샷: `_test/v50/live/live_v50_01_live_390.png` · `live_v50_02_refreshed_390.png` · `live_v50_03_offline_390.png` · `live_v50_04_reconnected_390.png` · `live_v50_05_th_offline_390.png` · `live_v50_06_320_live.png` · `live_v50_07_320_offline.png`
