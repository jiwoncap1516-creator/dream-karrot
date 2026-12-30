# DREAM KARROT v58 — 🧹 3탭 숨김 · 🥕 당근 출고 지시서 화면 하나만 크게 (데이터·코드 유지 · 가역 복구)

기준: v57 main `47d1ebc` · 2026-12-30 · 지원님 승인 `"A안 + 3탭 숨김 진행"` / `"a 안으로가자"`

## 바뀐 것 (`<style id="v58-style">` · JS 상수 · CSS)

- **3탭 숨김 (가역)**: `📸 찍기·분할`(capture) · `📤 업로드·공유`(share) · `⚡ 번장 관리`(bunjang) 탭 버튼 + 하단 탭 바를 `display:none`.
  - `var SHOW_LEGACY_TABS = false;` · `HOME_TAB = 'kship'` · `LEGACY_TABS = { capture, share, bunjang }` · `body.legacy-off` 클래스.
  - `true` 로 바꾸면 원래 4탭 화면 그대로 복구. 데이터·Firestore 문서·기존 로직은 무수정.
- **첫 진입·새로고침 복원 탭 = 항상 `🥕 당근 출고`(kship)**: `readSavedTab()` 이 숨긴 탭을 무시, `setTab()` 이 숨긴 탭 요청(`?tab=share` 등 포함)을 kship으로 돌린다. 보던 스크롤·필터 등 uiState 는 그대로.
- **빈 여백 제거**: 탭 바가 없어지면서 하단 고정 바(`#v57Dock` ✅ 제품 출고 완료)를 `bottom:0`, 목록 아래 여백 `122px → 64px`.
- **홈 화면 추가 안내(a2hs)**: `.tabs, #v57Dock` 중 보이는 고정 바 중 가장 위 것 위로 띄운다.
- `sw.js` `CACHE = 'dream-karrot-v58'` · `<html data-app-version="58">`.
- `?mock=1` · `pick.html` · `share` · `pick_check` · `ksales` 로직 무수정 (`pick.html?d=YYYY-MM-DD` 포함).

## 검증 (로컬 29/29 · 라이브 29/29 · 운영 Firestore 쓰기 0)

- **로컬** `work/_dk_v58_1230/test_v58_local.py` **29/29 PASS** — 목 Firestore · 2026-12-30 10:00 KST 고정 · 외부 요청 0.
  - 390×844 / 320×568: 첫 화면 kship · 탭 바 `display:none` · 보이는 탭 0 · 고정 바 바닥 = 화면 바닥 · 여백 64px · 넘침/잘림/콘솔 오류 0.
  - 📅 달력 · 12/30 ↔ 12/31 ↔ 12/29 · 카드 사진 클릭(줌) · ⋯ 수정 시트 · 한↔태 · 새로고침 유지.
  - 저장 탭 `share` · `?tab=share/capture/bunjang` → 모두 kship · 직원 PIN(1515) · share(업로드·공유) 구독 로직 유지.
- **라이브** `work/_dk_v58_1230/live_v58.py` **29/29 PASS** (`live_v58_result.json`) — `https://jiwoncap1516-creator.github.io/dream-karrot/?v=58`.
  - live md5 == local (`index.html` · `sw.js`) · `data-app-version=58` · `CACHE dream-karrot-v58`.
  - 390×844: 첫 화면 🥕 당근 출고 · 탭 바 없음 · 고정 바 바닥=844 · 오늘(12/30) 카드 7장 = 서버 스냅샷 · 대기(7건)/완료(0건).
  - 📅 달력 배지 = 서버 스냅샷 · 12/31 선택(카드 2장 = 서버 스냅샷 · `12/31 (목)` · [오늘로 ↩️]) → 12/30 복귀 · 카드 클릭(줌) · ⋯ 수정 시트 · 한↔태 · 넘침 0 · 콘솔/페이지 오류 0 · 쓰기 채널 시도 0.
  - 320×568: 첫 화면 🥕 당근 출고 · 탭 바 없음 · 고정 바 바닥=568 · 넘침 0 · 달력/12·31/카드 클릭/한→태 오류 0.
  - 새로고침 복원 → kship 유지 · `?tab=share` URL → kship · `pick.html?d=2026-12-30` 카운터 `0 /7` 정상 · 오류 0.
  - 전/후 Firestore 스냅샷 동일: `items` 176 · `ksales` 37 · `k2trash` 1 · `pick_meta` 54 · `pick_check` 3 · `meta/main` · `config/main` (문서 수·md5·updateTime 동일) → **실제 운영 쓰기 0**.
    (새로고침 직후 기존 부팅 로컬→클라우드 flush 1채널은 가드로 abort · 전송 0.)
- 스크린샷: `work/_dk_v58_1230/live_home_390.png` · `live_home_320.png` (+ `live_calendar_390.png` · `live_1231_390.png` · `live_th_390.png` · `live_zoom_390.png` · `live_320_calendar.png` · `live_pick_1230.png`)
- 백업: `work/_dk_v58_1230/backup/` (v57 index.html · sw.js · pick.html · manifest · base_commit `47d1ebc`)
