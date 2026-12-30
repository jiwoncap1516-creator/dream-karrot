# dream-karrot v60 — 🛡 사진 재삭제 차단 (버그픽스만 · 2026-12-30)

## 사고 (13:38 KST)
- 13:33 `restore_thumbs.py` 로 12/30 7건 thumb/thumb2 를 복구했는데, **13:38:52~54 KST** 지원님 폰이 v59 로 부팅하면서
  176건 중 174건(= 176 − 오늘 02:34/03:54 생성된 12/31 2건)을 `setDoc(merge)` 로 push 해 **서버 thumb/thumb2 를 `''` 로 덮어씀**.
  13:38:57~58 KST 에는 폰 IndexedDB(`dkpw_photos`) 원본이 있는 옛 상품 25건만 `backfillThumbs` 로 재생성됨. 12/30 7건은 photoKey 가 없어 빈 값 유지 → 폰에 📷 자리표시자.
- 원인 (v59 코드 결함):
  1. `loadData()` 가 localStorage 토큰(`\x01ddphoto:`)을 `''` 로 정리 → 부팅 직후 `sync.sig = {}`.
  2. `pushChanges()` 는 `sync.sig[id] !== sig` 인 전 항목을 push 하는데, `applyRemoteItems` 는 `mergeRemote` 가 true(rt>lt)일 때만 `sync.sig[id]` 를 기록 → **rt==lt**(13:33 복구가 `updatedAt` 미변경) 문서는 sig 미기록 → 통째로 push.
  3. `pushChanges()` 에 첫 서버 스냅샷(`itemsReady`) 가드가 없고, `netOnline()` 즉시 `schedulePush()` 및 fromCache 스냅샷에서도 스냅샷 처리 전에 push 가능.
- v59 라이브테스트가 못 잡은 이유: `qa_lib.Session` 이 Firestore 쓰기 채널을 abort → 푸시가 실제로 나가지 않음.

## 수정 (v60 — 버그픽스만, UI·2탭 시안·아이콘 무변경)
- `listenAll` onSnapshot: `if (qs && qs.metadata && qs.metadata.fromCache && !sync.itemsReady) return;` — 첫 서버 스냅샷 전 fromCache 스냅샷 무시.
- `pushChanges()` 진입부: `if (!sync.itemsReady) return;` — 첫 서버 스냅샷 전 절대 push 안 함.
- `netOnline()` 즉시 `schedulePush()` 두 곳 모두 `if (sync.itemsReady)` 일 때만.
- `applyRemoteItems`: `if (mergeRemote(it, r) || +it.updatedAt === +r.updatedAt) sync.sig[it.id] = JSON.stringify(pickSync(it));`
  — rt==lt 라도 원격 사진을 채운(`!it.thumb && rt1`) 뒤 상태를 sig 로 기록 → 로컬 빈 값 재push 금지. (lt>rt 로컬 편집은 sig 미기록 유지 → 그대로 push)
- `sw.js` CACHE `dream-karrot-v60` · `<html data-app-version="60">`.

## 데이터 복구
- `work/dk-img-fix-1230/restore_thumbs_v2.py`: 12/30 7건 thumb/thumb2 를 `backup/items_after_restore.json`(13:34 복구본 = 등록 원본 dataURL)로 PATCH +
  **`updatedAt` = Date.now() bump** (updateMask: thumb, thumb2, updatedAt). 12/31 2건·재생성 25건 무수정.
- 백업: `backup/items_before_restore_v2.json` / `items_after_restore_v2.json`.
