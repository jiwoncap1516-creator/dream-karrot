# DREAM KARROT v56 — 🤝 당근셀러 (B) 전환 버튼·B 화면 제거(단일 매장 `🏪 드림 매장` + `🔒 잠금`) · 외부셀러 표시(배지 · 워터마크 · 매출 칩 · 요약 줄)

기준: v55 main `1188b41` · 2026-12-23 · 지원님 승인 시안(`work/_karrot_v56_preview/v56_preview_1_clean_main.png`, `v56_preview_2_external_watermark.png`)과 07:02 스크린샷(`attachments/2026-12-23/37231-...jpg` = `🏪 드림 매장 (A)` / k2 화면)

## 배경 / 결정
- 승인 시안의 스크린샷은 `🤝 당근셀러 (B)` 작업공간 화면(`viewKshipSeller` · `dks-*`)이었고, 실제 `🏪 드림 매장`(A)의 4번 탭은 v55까지 작업한 k2 화면(`viewKship` · `shops/dream/items`의 kst 1/2 · 사진 3장 → AI 5칸)입니다.
- 지원님 의도에 따라 **드림 매장 4번 탭(k2 화면 · v55 기능)은 그대로 두고, `🤝 당근셀러 (B)` 전환 버튼과 B 관련 UI만 제거**했습니다. 외부셀러 표시는 k2 카드 목록에 시안과 같은 디자인(인디고)으로 넣었습니다.
- 기존 `당근셀러 (B)` 데이터(`shops/dream-karrot-only`: 지시서 100 · 35,000원 + 완료 B006 · 18,000원 = 2건 53,000원, `items` 4건 · `sales/main` · `meta/main`)는 지우거나 고치지 않았고, 배포 전 **읽기 전용 백업**을 `downloads/dream_karrot_only_B_백업_20261223.json`(43,393B)에 보관했습니다.

## 바뀐 것 (`v56-style` · `v56Dict` · HTML · JS)

### ① 🤝 당근셀러 (B) 제거 — 단일 매장 바
- 상단 바: 3칸 전환 바(`드림 매장 (A)` | `당근셀러 (B)` | `잠금`) → 한 줄 **`🏪 드림 매장`**(`.v56shop`, `--o-tint`/`--o-line`/`--o-d`) + 우측 **`🔒 잠금`**. `#storeSwitch` · `#wsBtnSeller` · `#wsBtnShop` · `#sellerBadge` 마크업 제거. 직원(1515)은 기존 `🏪 드림 매장 · 직원` 배지 그대로.
- `enterWithRole()` — 어느 PIN 이든 **드림 매장(shop)** 하나로 진입. 기기에 예전 `dkpw_ws_v1='seller'` 가 남아 있어도 자동으로 `shop` 으로 정리(오류 0).
- B 관련 UI 제거: 오늘 출고·매출의 `🛍️ 당근셀러` 행(→ `🥕 오늘 출고 합계` 행 하나) · `🥕 당근·번장 | 🛍️ 당근셀러` 서브탭(`#k2Src`) · 읽기 전용 `#k2Seller` 시트 · 📊 매출확인 시트의 `당근셀러` 행 · 오늘 매출 고정 바의 `🛍️` 카운터 · 더보기 시트의 `당근셀러 비밀번호 바꾸기`.
- `shops/dream-karrot-only` 실시간 읽기(`listenSeller` · `netPullFromServer` 의 dispatches/done/k2trash) 중단 → 판매자 데이터가 합계·중복 검사·매출에 섞이지 않음. (sks* 엔진·`viewKshipSeller` 코드는 삭제하지 않아 참조 오류 없음 · 항상 숨김)
- v53 초안에 `src:'seller'` 가 남아 있어도 무시(`K2.src='main'` · 복원 시 무시).

### ② 외부셀러 표시 지원 (`shops/dream/items` 문서)
문서에 `extSeller: true` + `extSellerName: '○○○'` (+ `kst: 1`, 사진 3장 `thumb` / `thumb2` / `thumb3`) 이 있으면 (별칭: `ext:true` · `sellerType:'external'` · 문자열 `extSeller:'○○○'` · `extName`/`sellerName` 도 인식):
- 카드 상단 인디고 **`● 외부셀러`** 배지(`.v56ext-tag`) + 셀러명(`.v56ext-who`) · 카드 테두리/배경 인디고(`.k2card.v56ext`) · 품번이 비면 `품번 없음` 배지 생략
- 사진 #1 왼쪽 아래 **`외부 · ○○○`** 워터마크 배지(`.v56wm`, 진한 남색 반투명 + 흰 글씨 + 사진 인디고 링, 캡션 `사진 1`은 왼쪽 위로 이동해 겹침 0)
- 판매금액 줄 왼쪽 **`외부셀러 매출`** 칩(`.v56ext-sale`) + 금액
- 목록 상단 요약 줄 **`● 외부셀러 {셀러명} N건 · 금액원`**(`.v56extsum`, 셀러별 · 금액 큰 순, 현재 목록 기준) — **외부셀러 0건이면 통째로 숨김**
- `SYNC_FIELDS_SHOP` · `fromRemote()` 에 `extSeller` · `extSellerName` 추가 → 원격 문서가 그대로 들어오고 다른 폰에서도 보이며, 편집해도 필드가 유지됨. 합계(오늘 출고 합계·매출확인)에도 자연히 반영.
- 한·태·영 `v56Dict` 4키 — `외부셀러` / `외부셀러 매출` / `외부 · {n}` / `오늘 출고 합계`.
- **피클이 외부셀러 지시서를 넣는 법**: `shops/dream/items/<id>` 에 `{ kst: 1, krestore: 0, no: '', collect: '당근 731D', name: '...', price: 25000, kdate: '12/23', extSeller: true, extSellerName: '○○○', thumb: '<상품사진 dataURL>', thumb2: '<수거번호 사진>', thumb3: '<입금 사진>', createdAt, updatedAt }`.

### ③ 버전
- `sw.js` `CACHE = 'dream-karrot-v56'` · `<html data-app-version="56">`.

## 검증 (로컬 `?mock=1` · 운영 Firestore 쓰기 0 · 외부 요청 0)
- `_test/v56/test_v56.py` **31/31 PASS** — 사장님 PIN + `WS='seller'` 잔재로 진입(shop 으로 정리 · 오류 0) · 상단 바 `🏪 드림 매장` + `🔒 잠금` · B UI 전부 없음 · 화면에 `당근셀러` 글자 0 · 판매자 sd1(18,000) 합계 미포함 · 외부셀러 2명(사진 3장 ○○○ 25,000 / 사진 2장 △△△ 30,000) 카드·워터마크·매출 칩·요약 줄 2줄 · 합계 12건 333,000원 · 390/320/1280 넘침·잘림·겹침 0 · ไทย/EN 번역 · 출고완료 목록·📊 매출확인 시트 · 직원 PIN · v55 폼(사진 칸 DIV·투명 파일입력·×) 회귀 · 콘솔 오류 0.
- v55 회귀 `_test/v55/test_v55.py` **51/55** — 실패 4건은 버전 마커 3건(55→56) + I1(`당근셀러(B)` 별도 화면 유지 기대 — 이번에 의도적으로 제거)뿐, 사진 ×·🗑 사진 빼기·↺ 전체 비우기·↩️ 복구·투명 파일입력·v54 중복 체크 전부 통과.
- 스크린샷(`_test/v56/`): `v56_390_1_ext_external.png` · `v56_390_2_ext_card.png` · `v56_390_3_done_list.png` · `v56_390_4_thai.png` · `v56_390_5_clean_main.png` · `v56_320_external.png` · `v56_1280_external.png` · `result_v56.json`
- 라이브 검증은 배포 보고 참고.
