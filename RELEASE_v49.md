# DREAM KARROT v49 — 🥕 당근 출고: 카드별 ✅ 출고완료 · 출고완료 목록 ↩️ 복구 · 상단 고정 검색 툴바

기준: v48 main `c9a1197`.

## 바뀐 것

### 1) 카드 하단 ✅ 출고완료 (매출에 저장)
- `🥕 당근 출고` 지시서 카드(`.k2card`) 맨 아래에 가로 꽉 찬 초록 **`✅ 출고완료 · 매출에 저장`** 버튼(`.k2c-done`, 높이 56px · 320px 54px)을 붙였습니다. 당근셀러 보기 전용(`ro`) 카드에는 붙지 않습니다.
- 누르면 `v49DoneOne(id)`: `ksSetStage(it, 2)` → `ksHistAdd(it, at)`(`shops/dream/ksales` 매출 이력 저장) → 기존 `K2.undo` 스택에 `{kind:'done', ids:[id], at}` 추가(맨 위 `↩️ 복구`와 호환) → `K2.list = 'done'`(출고완료 목록) → 초록 저장 토스트 `✅ 출고완료 · 45,000원 저장했어요`.

### 2) [📋 출고 대기 (N건) | ✅ 출고완료 (M건)] 2칸 필터
- `📝 출고지시서 만들기 | 📋 출고지시서 (N건)` 전환 바 바로 아래에 2칸 전환(`.k2seg` / `#k2Seg`, 높이 48px · 320px 46px)을 추가했습니다. 만들기 화면과 당근셀러 화면에서는 숨김.
- 출고완료 목록에 있을 때는 일괄 바 · 초록 안내줄 · 오늘 출고 완료 줄 · 맨 위 `↩️ 복구` 버튼을 숨기고 목록만 보여 줍니다.

### 3) ✅ 출고완료 목록 + ↩️ 복구
- 목록 머리 `✅ 출고완료 N건 · 합계`, 카드(`.k2dcard`)는 연한 초록 바탕에 **`● 방금 저장됨`** 배지(방금 저장한 카드만, 나머지는 `✅ 출고완료`) · `12/20 (일) · 13:38 저장`(저장 시각) · 사진 2장 · `수거번호` · 상품명 · 금액, 맨 아래 **`↩️ 복구 · 출고 대기로 되돌리기`** 버튼.
- 복구(`v49RestoreOne(id)`): `ksHistRemove(id)`(매출 이력 삭제) + `ksSetStage(it, 1)` → 출고 대기 목록으로 복귀 · 토스트 `↩️ A031 출고 대기로 되돌렸어요` · 같은 항목의 단건 undo 블록 정리.
- 출고완료 목록이 비었을 때: `출고완료한 지시서가 없어요 / 지시서 카드의 ✅ 출고완료를 누르면 여기에 저장돼요`. 마지막 카드의 복구 버튼이 토스트에 가리지 않도록 `#k2Sheet.k49done{padding-bottom:58px}`.

### 4) 상단 고정(얇은 한 줄) 검색 툴바 — 지원님 추가 요청
- 2칸 필터 바로 아래에 **38px 한 줄 검색 바**(`.k2sbarwrap` > `.k2sbar`, 320px 36px) — `🔍` + 입력(`#k2Search`, placeholder `품번 · 수거번호 · 품명 검색`) + 건수 배지(`#k2SearchN`) + `✕` 지우기 버튼(`#k2SearchX`).
- 스크롤하면 `position:sticky; top:calc(var(--topH) + var(--barH))` 로 헤더·작업공간 바 바로 아래에 붙어 따라옵니다(서리놀이터 3번 탭 검색바처럼 얇게).
- 검색 대상: **품번(`no`) · 수거번호(`collect`) · 상품명(`name`)** — 대소문자 무시, 입력할 때마다 실시간 필터(여러 단어는 모두 들어간 항목만). `출고 대기`·`출고완료` 목록 **둘 다** 적용, 2번 탭에서 넘어온 출고 대기 행(`k2Wait`)도 함께 거릅니다. 결과가 없으면 `검색 결과가 없어요` 안내. `✕`·`Esc` 로 지우기. 검색어는 화면을 옮겨 다녀도 유지되고 작업공간을 바꾸면 초기화됩니다.

### 5) 한·태·영
- 새 문구를 `DICT.th` / `DICT.en` 에 추가: `매출에 저장` · `방금 저장됨` · `출고 대기로 되돌리기` · `출고완료한 지시서가 없어요` · `지시서 카드의 ✅ 출고완료를 누르면 여기에 저장돼요` · `✅ 출고완료 · {p} 저장했어요` · `↩️ {no} 출고 대기로 되돌렸어요` · `{t} 저장`(저장 시각 — 기존 `저장`/`Save` 문구는 건드리지 않음) · `품번 · 수거번호 · 품명 검색` · `품번·수거번호·품명으로 지시서 검색` · `검색 결과가 없어요` · `{q}에 맞는 지시서가 없어요 · 다른 검색어로 찾아보세요`.
- 태국어↔영어로 바로 바꿔도 placeholder·aria-label 이 다시 번역되도록 새 문구를 `REV` 에도 넣었습니다.

## 변경 파일
`index.html`(v49) · `sw.js`(`dream-karrot-v49`) · `README.md` · `RELEASE_v49.md` · `tools/build_release.py`. 검사 스크립트·결과는 gitignore 된 `_test/v49/`.

## 검증
- **로컬 `?mock=1` 전수 검사** — `python3 _test/v49/test_v49.py` (실제 index.html · 메모리 목 Firestore · 외부 요청 0): **116/116 PASS**. 스크린샷 `_test/v49/shots/` (`v49_01_list_390.png` · `v49_02_done_390.png` · `v49_04_search_390.png` · `v49_05_sticky_390.png` · `v49_06_th_done_390.png` · `v49_07~10_320_*.png`).
  - 카드 버튼 → `ksSetStage(2)`+`ksHistAdd`(`shops/dream/ksales/<id>` 문서 set 확인)+`K2.undo` → 출고완료 목록·저장 토스트(초록 한 줄)·`방금 저장됨` 배지·`↩️ 복구`.
  - 복구 → `ksHistRemove`(ksales 문서 delete 확인)+`ksSetStage(1)` → 출고 대기 복귀, localStorage `kst`·`dkpw_ksales_v1`·`dkpw_k2undo_v1` 일치. 기존 상단 `↩️ 복구` 로도 되돌아감.
  - 검색: `221`/`a032`/`패딩`/`604d`/`221동 패딩`/`하이드로` 실시간 매칭, `zzzz` 빈 안내, `✕`·`Esc` 지우기, 완료 목록 검색·합계 갱신. 스크롤 700px 뒤 검색 툴바가 `header.bottom + storeBar.height` 에 sticky 고정.
  - 회귀: 일괄 `✅ 출고완료 (N건)` → 상단 `↩️ 복구`, `☑️ 오늘만 체크`, 만들기/목록 전환, 당근셀러 보기 전용(버튼 0·필터/검색 숨김).
  - 한·태·영: 필터·배지·복구·placeholder·빈 안내 · 태국어→영어 전환 시 placeholder 재번역 · 390/320 넘침·잘림·콘솔 오류 0.
- **기존 회귀** — `python3 tests/test_daily_sales.py` **180/180**(Asia/Seoul·UTC·America/Los_Angeles) · `python3 tests/test_meta_new_device.py` **25/25**. `tests/test_v40.py` 는 v48 원본(`c9a1197`)에서도 같은 `wait_for_function` 타임아웃으로 실패해 v49 회귀가 아님을 확인했습니다.
- **클라우드 테스트 구역(`shops/dream-test49`) 두 폰 실시간 동기화 — 막힘(외부)** — 스크립트 `_test/v49/test_v49_cloud.py` 는 완성했지만, 실행 시점에 Firestore 프로젝트(`dream-karrot-shop`)가 **429 `Quota exceeded`** 상태였습니다. REST 뿐 아니라 앱이 쓰는 JS SDK Write 채널도 `resource-exhausted: Quota exceeded` 로 실패해 A 폰에서 만든 지시서 4건이 클라우드에 올라가지 않았습니다(읽기 전용 SDK 읽기는 정상). 무료(Spark) 일일 쓰기 한도 소진으로 보이며, 한도가 풀리면(태평양 자정 리셋 추정) 같은 스크립트를 다시 실행하면 `shops/dream-test49` 에서 두 폰 동기화(저장 → 상대 폰 완료 반영 → 복구 → 상대 폰 대기 복귀)를 검사하고 테스트 구역을 비웁니다. 운영 `shops/dream`·`shops/dream-karrot-only` 는 읽기만 했고 쓰기 0건입니다.
- **라이브 `?v=49` 읽기 전용** — `python3 _test/v49/live_v49_readonly.py` (운영 Firestore Write/:commit 채널 차단, 출고완료·복구·저장 클릭 없음): **18/18 PASS**. 서빙된 `index.html` sha256 == 로컬 index.html · `data-app-version="49"` · `sw.js` `dream-karrot-v49` · PIN 1515 입장 · 운영 데이터 **출고 대기 9건 / 출고완료 14건(552,000원)** 표시 · 카드 9/9 에 `✅ 출고완료 · 매출에 저장` 버튼 · 검색 `440동` → 1건 · 스크롤 700px 뒤 검색 툴바 sticky · 태국어/영어 번역 · 넘침·잘림 0 · 콘솔 오류 0 · **Firestore 쓰기 시도 0건**. 스크린샷 `_test/v49/live/live_v49_01_list_390.png` · `live_v49_02_search_390.png` · `live_v49_03_sticky_390.png` · `live_v49_04_done_390.png` · `live_v49_05_th_done_390.png`.
