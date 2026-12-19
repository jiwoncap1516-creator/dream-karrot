# 회귀 테스트

새 기기 첫 입장 meta.nextNo 보호: `python tests/test_meta_new_device.py`.
로컬 모사 Firestore로 새 폰 입장·작업 공간 전환·스냅샷 지연 경합을 검사한다(운영 요청 0건, 결과 `meta_new_device_results.json`).

일별 매출과 작업 공간 전환: `python tests/test_daily_sales.py --benchmark`.
빠른 반복 검사는 `--timezone Asia/Seoul`, 모든 성공 항목까지 보려면 `--verbose`를 추가한다.
한 브라우저에서 시간대별 분리 컨텍스트를 사용하며 외부 요청과 실제 Firebase 초기화를 막는다.
실패하거나 중단한 실행의 예전 성공 결과로 배포하지 않도록, 실행 시작 시 결과를 비우고 소스·테스트 해시를 함께 기록한다.
릴리스 생성은 전체 시간대 검사를 통과한 뒤 `python tools/build_release.py --require-daily-tests --out releases`로 한다.

## v40 사진·기존 기능 검사

합성 사진을 생성하고 모사 Firestore로 앱을 실행한다. 소스는 메모리에서 관찰용 함수만 노출하며 원본 파일을 변경하지 않는다. 운영 API로 나가는 요청은 차단한다.

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python tests/test_v40.py
```

다른 원본 폴더를 검사할 때는 `KARROT_SOURCE_DIR`, 별도 Chromium을 사용할 때는 `CHROMIUM_EXECUTABLE`을 지정한다. `results.json`과 실행 출력에서 예상값·실제값·실패를 확인한다. `harness_error`는 기능 실패와 별도로 실행기 예외를 나타낸다.

검사 범위: 사진 분할·저장, 320/390/1440px, 한국어/태국어/영어, 사진 삭제·순서 변경·추가·미리보기·실시간 구독, 사진 3장 백업·복원, 셀러 삭제·복구, 매출과 출고완료 복구, 날짜·연도·달력 선택, 저장 실패 재시도, 오프라인 삭제 재시작.
