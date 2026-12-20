/* 드림 당근·번장 관리 — 서비스 워커
   앱 껍데기(index.html · manifest · 아이콘)를 캐시해 오프라인에서도 열린다.
   · 화면 이동(navigation): 네트워크 우선 → 실패하면 캐시(index.html)
   · 그 밖의 정적 파일: 캐시 우선 → 없으면 네트워크(받으면 캐시에 저장)
   사진·상품 데이터는 폰(IndexedDB/localStorage)에 있고, 공용 저장소(Firebase) 요청은
   바깥 오리진이라 이 워커가 건드리지 않는다(오프라인이면 브라우저가 그대로 실패시킨다). */
const CACHE = 'dream-karrot-v52';   /* v52: 🥕 당근 출고 — 검색바 바로 아래 sticky '오늘 매출' 고정 바(오늘 KST 출고완료한 매출 N건 · P원 · 🥕🛍️ · 누르면 📊 매출확인 · 출고완료/복구/금액 저장 때 즉시 갱신 + 상승 펄스) · 카드 금액 인라인 입력·수정(0원/금액 없음 카드는 [금액 입력 (원)][저장] 칸이 늘 보임 · 금액 있는 카드는 금액 ✏️ 탭 → 그 자리에서 수정 · Enter/저장/포커스 아웃 저장 · Esc 취소 · 빈 값 차단 · 저장 직후 초록 토스트 ↩️ 복구 + 큰 ↩️ 복구) · 당근셀러 dispatches 금액 수정 호환 · 한·태·영
   v51: 🥕 당근 출고 — 검색바 아래 날짜 선택 칩(전체 N건 · 날짜별 칩, 다시 누르면 전체 · 0건/목록 전환 시 전체 복귀) · 날짜 묶음 머리 [✅ 이 날짜 출고](그 날짜만 일괄 출고완료 + 매출 저장 + ↩️ 복구) · k2Bar '오늘만 체크' 제거([이 날짜 전체선택] + ✅ 출고완료 (N건), 체크는 보이는 목록 안에서만) · 개별 ✅ 출고완료는 출고 대기 화면 유지 · ✅ 출고완료 목록도 날짜 칩 · 같은 날짜 안에서 등록한 순서(createdAt 오름차순) 정렬 · 한·태·영
   v50: 서버 재연결 · 새로고침 — 헤더 제목 옆 알약 [🔄 ● 실시간/끊김/연결 중…] + 끊김·연결 중일 때만 노란 배너 · 알약·배너 탭 = dream-karrot-* 캐시만 지우고 registration.update() + getDocsFromServer 로 items·share·meta·seller·ksales 다시 읽어 기존 병합 규칙으로 반영(로컬 사진·입력값 유지) · visibilitychange(visible)·pageshow 때 60초 지났거나 구독 오류면 조용히 자동 재구독 + SW 갱신 확인
   v49: 🥕 당근 출고 — 카드별 ✅ 출고완료(매출에 저장) 버튼 · [📋 출고 대기 | ✅ 출고완료] 2칸 필터 · 출고완료 목록 ↩️ 복구(출고 대기로 되돌리기) · 상단 고정 얇은 검색 툴바(품번·수거번호·품명)
   v48: 새 기기 첫 입장 때 원격 meta.nextNo 덮어쓰기 방지 — 첫 원격 meta 스냅샷 전 pushMeta 차단 · 기본값/더 작은 번호로 덮어쓰기 금지
   v46: 일별 매출 날짜 누락 · 열린 매출 창 갱신 · 중단한 구독의 늦은 응답 차단 · 집계 최적화
   v44: 드림 당근·번장 + 당근셀러 권한 통합 — 3종 PIN(매장 직원 · 당근셀러 · 사장님) · 사장님 전환 바(🏪 매장 A ↔ 🤝 당근셀러 B) · 저장소/품번(A·B)/탭 분리 · 2번 탭 품번·상품명 검색 점프 · planCuts 원본 보존(6장→9컷) · 📋 당근 복사(가단·총장cm(인치)·품번) · 가단·총장 인치 병기 · 상세내용·AI 도구 기본 접힘 토글 · 보던 탭·필터·검색어·스크롤 기억
   v43: 분할 컷 2컷 콜라주 — 정중앙 흰 선 분할을 흰 여백·라운드 카드 2장(디테일 2컷 · 상하 2컷)으로 개편 · 카드 우측 하단 부위 라벨(한·태·영)
   v42: 1번 탭 📸 연속 카메라(풀스크린 getUserMedia · 플래시/토치 · 전/후면 전환 · 최대 6장 썸네일·삭제 → 완료 시 addFiles 일괄) · 음성 인식 언어를 앱 언어(ko/th/en)에 맞춰 Whisper language로 전달 · 채운 칸 강조 (한·태·영)
   v41: 🔍 렌즈 403 해결 — 구글 렌즈 업로드를 Origin: null 인 sandbox iframe(allow-forms allow-scripts allow-popups allow-popups-to-escape-sandbox · referrerpolicy=no-referrer)에서 새 탭으로 보낸다(구글 303 → google.com/search?…&udm=26)
   v40: 사진 ID·미리보기·실시간 갱신 / 사진 3장 백업·복구 / 연도 보존·날짜 검증 / 오프라인 삭제 대기·복구 재시도
   · + 2번 탭 카드: 상품명 줄 오른쪽 🔍 렌즈 버튼(1·메인 정면 사진으로 구글 렌즈 시세 검색을 새 탭에) · 가단·총장·사이즈·가격 4칸 한 줄(가격은 넓고 크게 주황 테두리) · 하단 가격+확인 줄 삭제 (한·태·영)
   v39: 큰 사진 보기 모달 확대 — 4번 탭 지시서 캡처는 가로 95vw·세로 75vh 안팎으로 크게(2번 탭은 버튼이 넘치지 않는 선에서 최대) + 큰 사진 두 번 탭(클릭) 2배 확대/원복·확대 중 끌어 이동 (한·태·영)
   v38: 2번 탭 정리(상품명 한 줄·가격 1줄+확인·큰 번장 피클 업로드/안내 삭제·하단 당근 수거번호/날짜/완료 줄 삭제) · 9컷 드래그 순서 변경+모달 사진 삭제 · AI 모델샷 키즈 · 4번 탭 사진 1~3장(3장은 보드 높이 유지 세로 직사각형 3분할)+카드 안 출고 날짜 인라인 수정·등록+크게 보기 좌우 스와이프 (한·태·영)
   v37: 1번 탭 정리(⚡ 1초 자동분할 숨김 · 당근 판매글 카드 삭제 · 9컷 분할: 메인+품번 스탬프·주요마크 확대·상하/좌우 분할·확대·뒷면·원단·소매·마지막 컷)
   · 2번 탭: 헤더 아래 한 줄 고정 툴바(전체선택·상품명 검색·피클 업로드·삭제) · 9컷 격자(1번 메인 2×2+품번, 9번 전폭 확대)
   · 상품명·가단·총장·사이즈·내용 항상 펼침 · 점선 AI 도구 박스(🤖 AI 재분석 · ✨ AI 모델샷 자동/남/여 → + 메인에 추가)
   · 해시태그·카테고리 숨김 저장 → 번장 업로드 문구에만 적용 · 가격만 넣으면 🤖 번장 피클 업로드 (한·태·영)
   v36: 4번 탭 전체선택 옆 ☑️ 오늘만 체크 — 오늘(MM/DD · KST) 지시서만 한 번에 체크 / 다시 누르면 오늘 것만 해제 (한·태·영)
   v35: 4번 탭에 들어가면 기본이 📋 출고지시서 전체 목록 (만들기 화면은 📝 버튼을 눌렀을 때만)
   v34: 4번 탭 — 맨 위 오늘 출고·매출 카드(당근·번장/당근셀러/전체) · 서브탭 · 날짜별 묶음(중복 0) · ✏️ 수정/🗑 삭제/↩️ 복구 · ✅ 출고완료 매출 이력 · 📊 매출확인(날마다/기간) (한·태·영)
   v33: 위 2칸 전환 바 [📝 만들기 | 📋 지시서(N건)] · 사진 2장 저장·표시 · 카드 심플 · 전체선택/✅ 일괄 출고완료/↩️ 복구
   v32: 📋 지시서 화면 맨 위 '＋ 판매완료 등록' 버튼 → 사진 2장 화면 바로 열기
   v31: 4번 탭 기본 화면 — 패킹할 지시서가 있을 때만 지시서부터, 완료 내역만 있으면 사진 2장부터
   v30: 4번 탭 🥕 당근 출고 v2 — 사진 2장 → AI 5칸(품번·출고 날짜·수거번호·상품명·판매금액) → 📋 출고지시서 · ✅ 출고 완료·오늘 매출 · 📤 카톡 · 수거일별 묶음 · 한·태·영 */
const ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-180.png',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ASSETS))
      .catch(() => {})
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (err) { return; }
  if (url.origin !== self.location.origin) return;   // 바깥 요청은 건드리지 않음

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put('./index.html', copy)).catch(() => {});
          return res;
        })
        .catch(() => caches.match('./index.html').then((hit) => hit || caches.match('./')))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res && res.ok && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => hit);
    })
  );
});

/* 앱에서 '새로고침'을 요청하면 즉시 새 버전으로 */
self.addEventListener('message', (e) => {
  if (e.data === 'skip-waiting') self.skipWaiting();
});
