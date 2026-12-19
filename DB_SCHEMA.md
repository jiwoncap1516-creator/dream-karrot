# 클라이언트 저장 구조 · v40

이 저장소는 정적 PWA 소스이다. 별도 서버 실행 코드나 운영 Firebase 보안 규칙은 기존 저장소에 제공되지 않았다. v40은 기존 Firebase 프로젝트·인증·문서 경로를 그대로 사용하며 추가 권한을 요청하지 않는다.

## 기기 저장소

| 저장소 | 내용 |
|---|---|
| `localStorage/dkpw_items_v1` | 상품 배열, 품번·가격·출고 상태·사진 원본 키·작은 미리보기 |
| `localStorage/dkpw_meta_v1` | 다음 품번, 기본 문구, 분할 설정 |
| `localStorage/dkpw_deleted_v40` | 삭제한 상품 ID별 `{at, ack}`. 서버 확인 전에는 재전송하고, 확인 후에도 재등장을 막기 위해 삭제 표식을 유지한다. 명시적 백업 복원은 가져온 ID의 표식을 해제한다. |
| `localStorage/dkpw_k2undo_v1` | 출고완료·삭제 복구 배치. 복구 성공 후 제거한다. |
| `localStorage/dkpw_ksales_v1` | 출고완료 매출 이력의 기기 사본 |
| `IndexedDB/dkpw_photos/photos` | 상품·지시서 원본 사진 Blob. 상품의 `photoKey`·`photoKey2`·`photoKey3`·`packKey`가 참조한다. |
| `IndexedDB/dkpw_capture_draft` | 촬영·분할 중 초안. 기존 기능을 유지한다. |

## Firestore 문서

| 경로 | 주요 내용 |
|---|---|
| `shops/dream/items/{id}` | 상품 정보, 출고 상태와 날짜, 사진 미리보기. 원본 사진은 기기의 IndexedDB에 있다. |
| `shops/dream/share/{id}` | 공유함의 품번·상품명·가격·장수 `n`·미리보기 `ths`·변경 시각·사진 변경 식별자 `photoRev` |
| `shops/dream/share/{id}/photos/{photoId}` | 사진 본문 `d`, 정렬 위치 `i`, 종류 `kind`, 라벨 `lb`, 선택적 AI 모델 정보. v40 추가 사진의 ID는 위치와 독립된다. 기존 ID도 호환된다. |
| `shops/dream/ksales/{id}` | 출고완료 매출 이력, 출고 날짜, 완료일 |
| `shops/dream/k2trash/{id}` | 삭제된 당근셀러 지시서 사본. 사진 3장을 포함한다. |
| `shops/dream-karrot-only/dispatches/{id}` | 당근셀러 출고지시서. 기존 편집·삭제·복구 경로를 유지한다. |
| `shops/dream-karrot-only/done/{id}` | 당근셀러 완료 자료 |

사진의 추가·순서·삭제는 사진 문서와 상위 문서의 장수·미리보기를 한 Firestore 배치로 반영한다. 사진 목록 구독은 최초로 읽을 때 만들고 같은 상품에 중복 생성하지 않으며, 상품이 사라지면 해제한다.

## 날짜와 백업 호환

새 출고 날짜는 `YYYY-MM-DD`로 저장한다. 예전 월·일 자료는 완료일·생성일 등 기록의 기준 날짜와 가까운 연도로 해석한다. 근거가 없으면 과거 자료의 연도를 현재 연도로 추정하지 않는다. 해석은 조회 시 수행하며 모든 과거 자료를 자동으로 덮어쓰는 마이그레이션은 없다.

JSON 백업 버전은 2이며 모든 참조 원본 사진과 기본 설정을 포함한다. 버전 1도 읽을 수 있다. 가져오는 사진은 새 기기 키로 먼저 저장한다. 참조 원본을 백업 또는 현재 기기에서 찾지 못하면 기존 자료를 유지한다. 운영 OpenAI 키와 판매 자료는 개발 소스 ZIP에 포함하지 않는다.
