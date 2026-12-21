# DREAM KARROT v54 — 같은 날 중복 체크(수거번호 · 사진) + 실사용 QA 수정

기준: v53 main `84c8193` · 2026-12-22 · 승인 시안 `work/_karrot_v54_dup_preview` (지원님 요청 2026-12-22 05:51 *"이란에서 사진이나 수거번호가 같은날 같으면 체크해줘 올릴때"*) + 2026-12-22 실사용 QA(`work/_qa_20261222/REPORT_karrot_sales.md`) 수정.

## 1) 같은 날 중복 체크 — 수거번호 · 사진 (`v54` 블록 · `build.py` 11곳)

- **만들기 폼** `#k2Form`: 수거번호 칸 바로 아래 `#v54KnoWarn`(같은 날 같은 수거번호 — 기존 건 썸네일·품번/상품명·금액·수거번호·출고 상태 + `[📋 기존 건 보기] [그래도 등록]`) · 사진 줄 바로 아래 `#v54PhotoWarn`(NEW vs 기존 사진 나란히 + `[📋 기존 건 보기] [📷 사진 바꾸기] [그래도 등록]`).
- **[📋 출고지시서 만들기]** 는 같은 날 중복이면 등록하지 않고 막음 → `[그래도 등록]` 1회 통과(`V54_BYPASS`).
- **목록 카드** `k2Card` · `v49DoneCard` 맨 위 `⚠️ 중복 수거번호` / `⚠️ 중복 사진` 배지(`v54BadgeSlot`).
- 비교 규칙: 같은 날(`kdate`, 12/22 등) · 드림 매장 `items`(kst 1·2) + 당근셀러 `shops/dream-karrot-only/{dispatches,done}` 공용 · 같은 품번이면 자기 자신 제외 · 수거번호 공백/대소문자 정규화 · 사진 9×8 dHash 해밍 거리 ≤3 '같은 사진' / 4~10 '거의 같아요 · {p}% 비슷'(캐시 `V54_HASH`).
- 한·태·영 `v54Dict` + `REV` — 새 문구 19개 + QA 문구 8개 **번역 키 누락 0**.

## 2) 2번 탭 점진 렌더 (`renderShare`)

- 처음 **12장**(`SHARE_BATCH`)만 렌더 + **`[더 보기 · 남은 N건]`**(`#shMore`) 버튼 · `IntersectionObserver`(rootMargin 320px) 로 아래로 내리면 다음 12장 자동 추가. 필터/검색이 바뀌면 12장부터, 같은 조건이면 펼친 만큼 유지(`share.showKey` · `share.shown`).
- 검색·전체선택·필터는 **전체 데이터 기준 유지** — `shareJumpScroll` 이 아직 안 그린 카드로 가면 그 카드까지 펼쳐서 이동. 스크롤 복원(`uiRestore`) 중이면 저장 위치까지 `shareGrowTo`.
- 썸네일 전부 `loading="lazy" decoding="async"`(`v37Tile`) · `.scard { content-visibility:auto; contain-intrinsic-size:auto 620px }`.
- 사진 선반입 `SHARE_PRELOAD` 6→2 · `sharePreNext` 중복 `sharePaintStrip` 제거 (새로고침 직후 큰 원본 data URL 대량 디코드로 생기던 메모리 피크 감소).
- 결과: 49건·이미지 394개(12.9MB DOM·32,533px) → **처음 12장(이미지 96개)** 만 그리고 나머지는 내릴 때/버튼으로. 새로고침 3/3 크래시 0.

## 3) 첫 스냅샷 전 `⏳ 불러오는 중…`

- `share.ready`(첫 공유함 스냅샷 — `applyShareQuery` 에서 `renderShare` 보다 먼저 세움) · `sync.itemsReady`(첫 상품 스냅샷 — `applyRemoteItems`) · `KS_S.mode === 'wait'`(당근셀러 배차 첫 스냅샷) 기준 `bjLoading()` · `k2Loading()`.
- 2번 탭 `#shLoading` · 3번 탭 `#bjLoading` · 4번 탭 `#k2Loading`/`#k2WaitLoading` · 오늘 매출 고정 바 `⏳ 불러오는 중…` · 합계 부제. 로컬에 이미 있는 카드는 먼저 보이고 빈 칸만 로딩. 오프라인(`local`)은 기존 안내 그대로.
- `renderSig` · `renderBj` 서명에 로딩 상태 포함(로딩→데이터 전환 때 반드시 다시 그림).

## 4) PIN 게이트 깜빡임 0

- `<head>` 최상단 `#v54-pin-early` 인라인 스크립트가 `localStorage.dkpw_pin_v1` 을 동기 판별 → `html[data-pin-cached="1"] #gate { display:none !important }`.
- `bootSync`: 캐시 PIN 이 있으면 `gateShow('확인 중…')` 를 하지 않고 조용히 `fetchPinConfig` → 유효하면 `gateHide()` + `enterWithRole(role)`, 바뀐 경우에만 `gateShow('비밀번호가 바뀌었어요 …')`(`gateShow` 가 `data-pin-cached` 제거).

## 5) 경미

- **🔄 `실시간` 알약 2px 잘림** — `#btnNet` 패딩 `0 9px 0 6px` · `min-width:max-content` + `#btnNet::after{inset:-7px 0}` (가로로 -2px 삐져나와 scrollWidth 73 > clientWidth 71 이던 탭 영역 제거).
- **4번 탭 카드 `🗑` 2단계 확인** — 첫 탭 → 빨간 `한 번 더`(`.arm`, 4초 뒤 자동 해제), 두 번째 탭 → `k2Delete`. `↩️ 복구` 그대로.
- `sw.js` `CACHE = 'dream-karrot-v54'` · `<html data-app-version="54">`.

## 검증 (로컬 `?mock=1` 메모리 목 · 외부 요청 0 · 운영 쓰기 0)

- `_test/v54/shoot_v54.py` **64/64 PASS** — v54 중복 시안 흐름(수거번호·사진·배지·그래도 등록·기존 건 보기·사진 바꾸기·AI 추출·정규화·dHash)·태국어/영어/한국어 복귀·320px·번역 키 누락 0.
- `_test/v54/test_v54_qa.py` **29/29 PASS** — 50건 목 점진 렌더(처음 12장·이미지 96개·`[더 보기 · 남은 28건]` → 40건 전부)·검색(1건/여러 건 + ▼ 점프 펼침)·전체선택(데이터 50개)·필터·reload 3/3 크래시 0·스크롤 자동 추가·지연 스냅샷(2.2s) 로딩 3탭·캐시 PIN gateSeen 0·새 기기 게이트 정상·알약 scrollWidth ≤ clientWidth·🗑 2단계/4초 해제/↩️ 복구.
- v53 회귀: `_test/v53/test_v53.py` 19/20(버전 마커 1건만 53→54) · `test_v53_seller.py` 6/6.
- 라이브 `?v=54` 읽기 전용: `work/_live_20261222/live_karrot_v54.py` 결과 `live_karrot_v54.json` · `shots/live_v54_share_reload.png` · `shots/live_v54_kship.png`.
