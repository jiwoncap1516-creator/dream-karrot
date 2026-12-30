# dream-karrot v59 — 🚨 사진 깨짐 긴급 수정 (2026-12-30)

## 사고
- 2026-12-30 13:19:36 KST, `shops/dream/items` 12/30 출고 대기 7건(689동·031D·485D·657구·517구·168구·505동)의
  `thumb`/`thumb2` 가 dataURL 대신 `\u0001ddphoto:<N>.thumb` 토큰(18자)으로 Firestore 에 올라가
  모든 기기에서 카드 사진·사진 크게 보기가 깨진 이미지가 되었다.
- 원인: 같은 오리진 `jiwoncap1516-creator.github.io` 를 쓰는 **dream-delivery** 의 `DDStore.migrate()` 가
  부팅 때 오리진의 **모든 localStorage 키**를 훑어 `data:image` 값을 IndexedDB(`dd_media_v34`)로 빼고 자리에
  토큰을 쓰던 것. dream-karrot 의 `dkpw_items_v1`(상품 배열)까지 토큰화했고, 그 폰의 dream-karrot 이
  로컬 값을 Firestore 로 push 하면서 모든 기기로 퍼졌다. (v58 코드·배포와 무관 — 13:16 라이브 스크린샷은 정상)
- 옛 상품 167건은 며칠 전(12/26·12/28·12/29)부터 같은 방식으로 이미 토큰 상태였다.

## 수정 (v59 — `cb8160e`)
- `isDdPhotoToken()` / `cleanThumb()` / `cleanItemThumbs()` 추가: `\u0001ddphoto:` 토큰 = **사진 없음**으로 취급.
  - `loadData()` — 폰 localStorage 에 남은 토큰 thumb/thumb2/thumb3/packThumb 제거
  - `fromRemote()` · `mergeRemote()` — 원격의 토큰은 무시, 로컬 정상 썸네일을 덮지 않음. 토큰이던 자리는 원격의 진짜 사진(dataURL)으로 채움
  - `pickSync()` — 토큰은 절대 Firestore 로 push 하지 않음(`''`)
  - `setPhoto()` · `zoomGalleryPaint()` · `zoomPhoto()` · 카드 gallery — 토큰을 `<img src>` 로 쓰지 않음
- `sw.js` CACHE `dream-karrot-v59` · `<html data-app-version="59">`
- v58 3탭 숨김·달력·pick.html·`?mock`·pick_check/ksales 로직 무수정.

## 데이터 복구 (원본 그대로 되돌림 · `work/dk-img-fix-1230/restore_thumbs.py`)
- 12/30 7건 `thumb`/`thumb2` 를 등록 당시 원본 dataURL(각 `work/karrot-*/thumbs_*.json` = `doc_after_*.json` 바이트 일치)로
  Firestore PATCH(updateMask: thumb, thumb2 만 · updatedAt 등 무변경). 백업 `work/dk-img-fix-1230/backup/items_before_restore.json` / `items_after_restore.json`.

## 원인 제거 — dream-delivery v43 (`d54ef5b`)
- `_src/store.js` `DDStore.migrate()` 가 자기 키(`fbcs_` · `dd_` · `del_` · `ddt_`)만 이관하고
  다른 앱 키(`dkpw_*` · `dkonly_*` 등)는 건드리지 않음. sw `dream-delivery-v43`.

## 검증 (`work/dk-img-fix-1230/live_v59.py` — 라이브 390×844)
- A 신규(빈 localStorage): 12/30 카드 7장 사진 전부 로드(data:image · naturalWidth>0) · 크게 보기 로드 · 콘솔 오류 0 · 쓰기 0
- B 기존(localStorage 에 토큰 285개 + 저장 탭 capture): 로드 후 토큰 0 · 사진 7장 전부 복구 · 크게 보기 로드 · 저장 탭 kship
- Firestore 전/후 스냅샷 동일(items·ksales·pick_meta·pick_check)
- 스크린샷: `work/dk-img-fix-1230/live_fixed_390.png` · `live_fixed_zoom_390.png` · `live_fixed_v57local_390.png` · `live_fixed_v57local_zoom_390.png`
