/* 드림 당근·번장 관리 — 서비스 워커
   앱 껍데기(index.html · manifest · 아이콘)를 캐시해 오프라인에서도 열린다.
   · 화면 이동(navigation): 네트워크 우선 → 실패하면 캐시(index.html)
   · 그 밖의 정적 파일: 캐시 우선 → 없으면 네트워크(받으면 캐시에 저장)
   사진·상품 데이터는 폰(IndexedDB/localStorage)에 있고, 공용 저장소(Firebase) 요청은
   바깥 오리진이라 이 워커가 건드리지 않는다(오프라인이면 브라우저가 그대로 실패시킨다). */
const CACHE = 'dream-karrot-v17';   /* v17: ⚡ 분할 = 원본을 1장씩 전체 컷으로 앞에 + 남는 칸은 확대 분할 → 항상 8컷(마지막 컷 품번 스탬프) · 🤖 AI 분석·저장 = 8컷에서 대표 2컷만(detail:low) 분석해 제목·특징·판매 멘트를 채우고 바로 저장 · 가격은 검색·생성하지 않음 · 오픈마켓 문구 복사/완료는 가격·가단·총장·상품명·내용이 비면 막고 그 칸을 짚어 줌 · 상품관리 검색(멘트·가격·상태)+✕+날짜 정렬(최신순·오래된순·품번순)+카드 날짜 */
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
