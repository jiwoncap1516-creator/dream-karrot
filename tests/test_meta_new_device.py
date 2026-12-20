#!/usr/bin/env python3
"""dream-karrot v48 — 새 기기 첫 입장 때 원격 meta.nextNo 덮어쓰기 방지 회귀 테스트.

운영 Firestore·OpenAI에는 아무 요청도 나가지 않는다(모든 외부 요청 차단 + 로컬 모사 Firestore).
확인:
  S1  새 폰(빈 localStorage) 매장 직원 PIN 첫 입장 — 원격 meta.nextNo A049 가 그대로 남고,
      로컬 meta·품번 칸·상단 품번이 A049 로 맞춰진다 · meta 쓰기 0건
  S2  사장님(3535) 첫 입장 — 매장 A(A049) ↔ 당근셀러 B(B008) 전환에도 양쪽 원격 번호 유지
  S3  첫 원격 meta 스냅샷이 늦게 도착하는 사이 로컬에서 더 큰 번호(A050) 저장 — A049 로 덮이지 않고 A050 으로 합쳐진다
  S4  방어 로직 — 원격 A049 확인 뒤 기본값 A001·더 작은 번호 A030 을 직접 push 해도 원격은 A049 유지
  S5  정상 전진 — 원격 확인 뒤 A050·A061 저장은 그대로 원격에 반영된다
  S6  원격 meta 문서가 없을 때 — 이 폰의 값으로 meta 문서를 한 번 만든다
  S7  다른 폰이 원격 meta 를 A055 로 바꾸면 이 폰도 따라온다
  S8  콘솔·페이지 오류 0건

실행: python tests/test_meta_new_device.py [--verbose]
"""
import argparse
import base64  # noqa: F401  (mock 모듈과 함께 쓰는 공용 import)
import hashlib
import json
import pathlib
import threading
import time
import urllib.parse
import http.server
from functools import partial

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(__file__).resolve().parent / "meta_new_device_results.json"
SRC = (ROOT / "index.html").read_text(encoding="utf-8")
assert SRC.count("  bootSync();") == 1
HOOK = """  window.__v48 = {
    get meta() { return meta; }, get sync() { return sync; },
    saveMeta: saveMeta, pushMeta: pushMeta, get WS() { return WS; }, get AUTH() { return AUTH; }
  };
  bootSync();"""
HTML = SRC.replace("  bootSync();", HOOK).encode("utf-8")
LOCK = threading.Lock()
STORE = {}
REQS = []          # ("write"|"read", path, data)
ERRS = []

H = lambda s: hashlib.sha256(("dkpw:" + s).encode()).hexdigest()
PIN_STAFF, PIN_OWNER, PIN_SELLER = "1515", "3535", "4545"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        up = urllib.parse.urlparse(self.path).path
        if up in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, max-age=0")
            self.send_header("Content-Length", str(len(HTML)))
            self.end_headers()
            self.wfile.write(HTML)
            return
        if self.path.startswith("/__fs/"):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            path = [p for p in urllib.parse.unquote(q.get("path", [""])[0]).split("/") if p]
            key = "/".join(path)
            if u.path == "/__fs/get":
                with LOCK:
                    d = STORE.get(key)
                REQS.append(("read", key, None))
                return self._json({"exists": d is not None, "data": d or {}})
            if u.path == "/__fs/list":
                n = len(path)
                out = []
                with LOCK:
                    for k, v in STORE.items():
                        segs = k.split("/")
                        if len(segs) == n + 1 and segs[:n] == path and isinstance(v, dict):
                            out.append({"id": segs[-1], "data": v})
                REQS.append(("read", key, None))
                return self._json({"docs": out})
            return self._json({"error": "nope"}, 404)
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith("/__fs/"):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except Exception:
                return self._json({"error": "bad json"}, 400)
            key = "/".join(body.get("path") or [])
            if self.path == "/__fs/set":
                data = body.get("data") or {}
                with LOCK:
                    cur = STORE.get(key) or {}
                    new = dict(cur) if body.get("merge") else {}
                    new.update(data)
                    STORE[key] = new
                REQS.append(("write", key, data))
                return self._json({"ok": True})
            if self.path == "/__fs/delete":
                with LOCK:
                    STORE.pop(key, None)
                REQS.append(("write", key, {"__delete": True}))
                return self._json({"ok": True})
        return self._json({"error": "nope"}, 404)


class Srv(http.server.ThreadingHTTPServer):
    allow_reuse_address = True


srv = Srv(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.2)
BASE = "http://127.0.0.1:%d" % srv.server_address[1]

MOCK_APP = ("let apps=[];export function initializeApp(conf){const a={conf};apps.push(a);return a;}"
            "export function getApps(){return apps;}export function getApp(){return apps[0];}")
MOCK_AUTH = ("export function getAuth(app){return {currentUser:null};}"
             "export function signInAnonymously(auth){if(!auth.currentUser)auth.currentUser={uid:'u'+Math.random().toString(36).slice(2,8)};"
             "return Promise.resolve({user:auth.currentUser});}")
MOCK_FS = """
const BASE='/__fs';
export function getFirestore(){return {};}
export function collection(db,...path){return {type:'col',path};}
export function doc(a,...b){ if(b.length===1&&a&&a.type==='col') return {type:'doc',path:a.path.concat([b[0]])}; return {type:'doc',path:[a,...b].filter(x=>typeof x==='string'&&x!==undefined)}; }
function snapDoc(ref,j){return {id:ref.path[ref.path.length-1],exists:()=>!!j.exists,data:()=>j.data||{}};}
function snapCol(ref,j){return {forEach:(cb)=>{(j.docs||[]).forEach(d=>cb({id:d.id,data:()=>d.data,ref:{type:'doc',path:ref.path.concat([d.id])}}));}};}
export async function setDoc(ref,data,opt){const r=await fetch(BASE+'/set',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path:ref.path,data,merge:!!(opt&&opt.merge)})});if(!r.ok)throw new Error('set '+r.status);return true;}
export async function getDoc(ref){const r=await fetch(BASE+'/get?path='+encodeURIComponent(ref.path.join('/')));return snapDoc(ref,await r.json());}
export async function getDocs(ref){const r=await fetch(BASE+'/list?path='+encodeURIComponent(ref.path.join('/')));return snapCol(ref,await r.json());}
export async function deleteDoc(ref){await fetch(BASE+'/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path:ref.path})});return true;}
export function onSnapshot(ref,cb,errCb){
  let last=null,stopped=false;
  const isMeta = ref.type==='doc' && ref.path[ref.path.length-1]==='main' && ref.path[ref.path.length-2]==='meta';
  const delay0 = (window.__fsDelayMeta>0 && isMeta) ? window.__fsDelayMeta : 0;
  async function tick(){
    if(stopped)return;
    try{
      const url=BASE+(ref.type==='doc'?'/get?path=':'/list?path=')+encodeURIComponent(ref.path.join('/'));
      const r=await fetch(url,{cache:'no-store'});
      const j=await r.json();
      const s=JSON.stringify(j);
      if(s!==last){last=s;try{if(ref.type==='doc')cb(snapDoc(ref,j));else cb(snapCol(ref,j));}catch(e){if(errCb)errCb(e);}}
    }catch(e){if(errCb)errCb(e);}
    if(!stopped)setTimeout(tick,60);
  }
  if(delay0)setTimeout(tick,delay0);else tick();
  return()=>{stopped=true;};
}
export function writeBatch(){const jobs=[];return{set:(ref,data,opt)=>jobs.push({kind:'set',ref,data,merge:!!(opt&&opt.merge)}),delete:(ref)=>jobs.push({kind:'delete',ref}),commit:async()=>{for(const j of jobs){if(j.kind==='delete')await deleteDoc(j.ref);else await setDoc(j.ref,j.data,{merge:j.merge});}return true;}};}
export const serverTimestamp=()=>Date.now();
export function query(ref){return ref;} export function where(){return{};} export function orderBy(){return{};} export function limit(){return{};}
"""
MODS = {"firebase-app.js": MOCK_APP, "firebase-auth.js": MOCK_AUTH, "firebase-firestore.js": MOCK_FS}

PASS, FAIL = [], []


def chk(name, ok, extra=""):
    (PASS if ok else FAIL).append(name)
    print(("OK   " if ok else "FAIL ") + name + ((" :: " + str(extra)[:400]) if (extra and not ok) else ""), flush=True)


def put(k, v):
    with LOCK:
        STORE[k] = v


def reset_store():
    with LOCK:
        STORE.clear()
    REQS.clear()


def get(path):
    with LOCK:
        v = STORE.get(path)
        return dict(v) if isinstance(v, dict) else None


def writes(since=0, path=None):
    with LOCK:
        out = [r for r in REQS[since:] if r[0] == "write"]
    if path:
        out = [r for r in out if r[1] == path]
    return out


def seed_common(meta_a="A049", meta_b="B008", with_dream_meta=True, with_seller_meta=True):
    now = int(time.time() * 1000)
    put("shops/dream/config/main", {"label": "dream-karrot-shop", "pinHash": H(PIN_STAFF), "ownerPinHash": H(PIN_OWNER)})
    put("shops/dream-karrot-only/config/main", {"label": "dream-karrot-only", "pinHash": H(PIN_SELLER)})
    if with_dream_meta:
        put("shops/dream/meta/main", {"nextNo": meta_a, "note": "빈티지 특성상 미세 사용감 있을 수 있습니다", "updatedAt": now - 50000, "uid": "seed"})
    if with_seller_meta:
        put("shops/dream-karrot-only/meta/main", {"nextNo": meta_b, "note": "빈티지 특성상 미세 사용감 있을 수 있습니다", "updatedAt": now - 50000, "uid": "seed"})
    put("shops/dream/items/iA048", {"no": "A048", "name": "빈티지 후드 L", "price": 45000, "chest": "60", "len": "70", "size": "L",
                                    "k": True, "b": False, "soldOn": None, "pend": None, "done": False, "packed": False, "packDate": "",
                                    "cuts": 7, "createdAt": now - 900000, "updatedAt": now - 800000, "uid": "seed", "kst": 0, "kdate": ""})
    put("shops/dream/items/iA005", {"no": "A005", "name": "폴로 니트 M", "price": 39000, "chest": "54", "len": "66", "size": "M",
                                    "k": True, "b": False, "soldOn": None, "pend": None, "done": True, "packed": True, "packDate": "2026-12-18",
                                    "cuts": 7, "createdAt": now - 9000000, "updatedAt": now - 8000000, "uid": "seed", "kst": 2, "kdate": "2026-12-18"})
    put("shops/dream-karrot-only/items/iB006", {"no": "B006", "name": "블랙야크 키즈 다운 120", "price": 18000, "chest": "40", "len": "55", "size": "120",
                                                "k": True, "b": False, "soldOn": None, "pend": None, "done": False, "packed": False, "packDate": "",
                                                "cuts": 7, "createdAt": now - 900000, "updatedAt": now - 800000, "uid": "seed"})
    put("shops/dream-karrot-only/items/iB007", {"no": "B007", "name": "노스페이스 키즈 플리스 110", "price": 22000, "chest": "42", "len": "56", "size": "110",
                                                "k": True, "b": False, "soldOn": None, "pend": None, "done": False, "packed": False, "packDate": "",
                                                "cuts": 7, "createdAt": now - 800000, "updatedAt": now - 700000, "uid": "seed"})


def new_ctx(b, init_extra="", delay_meta=0):
    ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
    pg = ctx.new_page()
    pg.on("console", lambda m: ERRS.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: ERRS.append("pageerror:" + str(e)))
    pg.on("dialog", lambda d: d.accept())

    def block(route):
        u = route.request.url
        if u.startswith(BASE):
            route.continue_()
        else:
            route.abort()

    ctx.route("**/*", block)
    for name, body in MODS.items():
        pg.route("**/firebasejs/**/" + name, lambda route, request, body=body: route.fulfill(
            status=200, content_type="application/javascript", headers={"access-control-allow-origin": "*"}, body=body))
    init = "try{localStorage.setItem('dkpw_lang_v1','ko');}catch(e){}" + init_extra
    if delay_meta:
        init += "window.__fsDelayMeta=%d;" % delay_meta
    pg.add_init_script(init)
    return ctx, pg


def tap_pin(pg, pin):
    for ch in pin:
        pg.click('#pinPad [data-pin="%s"]' % ch)
        pg.wait_for_timeout(70)


def wait_js(pg, expr, timeout=8000):
    try:
        pg.wait_for_function(expr, timeout=timeout)
        return True
    except Exception:
        return False


def wait_store(path, key, val, timeout=6.0, pg=None):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        d = get(path) or {}
        last = d.get(key)
        if d.get(key) == val:
            return True
        if pg is not None:
            pg.wait_for_timeout(100)
        else:
            time.sleep(0.1)
    print("   (wait_store timeout %s %s: last=%r)" % (path, key, last), flush=True)
    return False


def local_json(pg, key):
    try:
        return json.loads(pg.evaluate("k => localStorage.getItem(k) || '{}'", key) or "{}")
    except Exception:
        return {}


def no_meta_write_below(path, floor_no, since):
    """meta 쓰기 중 floor_no 보다 작은/기본값으로 낮춘 쓰기가 있었는지 (숫자 비교)."""
    bad = []
    for _, k, data in writes(since, path):
        n = str((data or {}).get("nextNo") or "")
        digits = "".join(c for c in n if c.isdigit())
        floor_digits = "".join(c for c in floor_no if c.isdigit())
        if data.get("__delete") or (digits and int(digits) < int(floor_digits)):
            bad.append(data)
    return bad


def run():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.parse_args()
    results = []

    def record(name, ok, extra=""):
        results.append({"name": name, "passed": bool(ok), "extra": extra})
        chk(name, ok, extra)

    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])

        # ── S1 · 새 폰(빈 localStorage) 매장 직원 첫 입장 ──
        reset_store(); seed_common()
        since = len(REQS)
        ctx, pg = new_ctx(b)
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(400)
        err0 = len(ERRS)
        tap_pin(pg, PIN_STAFF)
        live = wait_js(pg, "() => document.documentElement.getAttribute('data-sync') === 'live'", 10000)
        adopted = wait_js(pg, "() => (JSON.parse(localStorage.getItem('dkpw_meta_v1')||'{}')).nextNo === 'A049'", 8000)
        pg.wait_for_timeout(700)
        m_remote = get("shops/dream/meta/main") or {}
        m_local = local_json(pg, "dkpw_meta_v1")
        inp = pg.evaluate("() => (document.getElementById('stNoInput')||{}).value || ''")
        head = pg.evaluate("() => (document.getElementById('stNo')||{}).textContent || ''")
        mw = writes(since, "shops/dream/meta/main")
        items_n = pg.evaluate("() => { try { return (JSON.parse(localStorage.getItem('dkpw_items_v1')||'[]')||[]).length; } catch (e) { return -1; } }")
        record("S1 새 폰 첫 입장 — 원격 meta.nextNo A049 유지", live and m_remote.get("nextNo") == "A049", {"live": live, "remote": m_remote.get("nextNo")})
        record("S1 새 폰 — 로컬 meta A049 로 동기화", m_local.get("nextNo") == "A049", m_local)
        record("S1 새 폰 — 입장 직후 meta 쓰기 0건(원격 덮어쓰기 없음)", len(mw) == 0, mw)
        record("S1 새 폰 — 1번 탭 품번 칸·상단 품번이 A049", inp == "A049" and "A049" in head, {"inp": inp, "head": head})
        record("S1 새 폰 — 원격 상품 내려받기(2건)", items_n == 2, items_n)

        # ── S4 · 방어 로직: 원격 확인 뒤 기본값/더 작은 번호 push 차단 ──
        since4 = len(REQS)
        pg.evaluate("() => { __v48.meta.nextNo = 'A001'; __v48.sync.metaDirty = true; __v48.pushMeta(); }")
        pg.wait_for_timeout(500)
        pg.evaluate("() => { __v48.meta.nextNo = 'A030'; __v48.sync.metaDirty = true; __v48.pushMeta(); }")
        pg.wait_for_timeout(500)
        m_after4 = get("shops/dream/meta/main") or {}
        l_after4 = local_json(pg, "dkpw_meta_v1")
        bad4 = no_meta_write_below("shops/dream/meta/main", "A049", since4)
        record("S4 기본값 A001·더 작은 A030 으로 push 해도 원격 A049 유지", m_after4.get("nextNo") == "A049", m_after4.get("nextNo"))
        record("S4 차단된 기본값/작은 번호 meta 쓰기 0건", len(bad4) == 0, bad4)
        record("S4 로컬 meta 도 원격 A049 로 되돌아옴", l_after4.get("nextNo") == "A049", l_after4.get("nextNo"))

        # ── S5 · 정상 전진: 더 큰 번호 저장 허용 ──
        pg.evaluate("() => { __v48.meta.nextNo = 'A050'; __v48.saveMeta(); }")
        pg.wait_for_timeout(500)
        r5a = (get("shops/dream/meta/main") or {}).get("nextNo")
        pg.evaluate("() => { __v48.meta.nextNo = 'A061'; __v48.saveMeta(); }")
        pg.wait_for_timeout(500)
        r5b = (get("shops/dream/meta/main") or {}).get("nextNo")
        record("S5 정상 전진 A050 → 원격 반영", r5a == "A050", r5a)
        record("S5 정상 전진 A061 → 원격 반영", r5b == "A061", r5b)

        # ── S7 · 다른 폰이 바꾼 원격 meta 를 따라온다 ──
        pg.evaluate("() => { const i = document.getElementById('stNoInput'); if (i) i.value = __v48.meta.nextNo; }")
        cur = get("shops/dream/meta/main")
        cur["nextNo"] = "A062"
        cur["updatedAt"] = int(time.time() * 1000)
        put("shops/dream/meta/main", cur)
        fol = wait_js(pg, "() => (JSON.parse(localStorage.getItem('dkpw_meta_v1')||'{}')).nextNo === 'A062'", 5000)
        pg.wait_for_timeout(200)
        inp7 = pg.evaluate("() => (document.getElementById('stNoInput')||{}).value || ''")
        record("S7 다른 폰의 원격 meta A062 를 따라옴", fol, local_json(pg, "dkpw_meta_v1").get("nextNo"))
        record("S7 품번 칸도 A062 로 갱신", inp7 == "A062", inp7)
        record("S1~S7 콘솔·페이지 오류 0건", len(ERRS) == err0, ERRS[err0:err0 + 3])
        ctx.close()

        # ── S2 · 사장님(3535) A↔B 전환 ──
        reset_store(); seed_common()
        since2 = len(REQS)
        ctx, pg = new_ctx(b)
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(400)
        tap_pin(pg, PIN_OWNER)
        wait_js(pg, "() => document.documentElement.getAttribute('data-sync') === 'live'", 10000)
        okA = wait_js(pg, "() => (JSON.parse(localStorage.getItem('dkpw_meta_v1')||'{}')).nextNo === 'A049'", 8000)
        pg.wait_for_timeout(600)
        pg.evaluate("() => document.getElementById('wsBtnSeller').click()")
        okB = wait_js(pg, "() => (JSON.parse(localStorage.getItem('dkonly_meta_v1')||'{}')).nextNo === 'B008'", 8000)
        pg.wait_for_timeout(800)
        inpB = pg.evaluate("() => (document.getElementById('stNoInput')||{}).value || ''")
        metaB = get("shops/dream-karrot-only/meta/main") or {}
        pg.evaluate("() => document.getElementById('wsBtnShop').click()")
        okA2 = wait_js(pg, "() => (JSON.parse(localStorage.getItem('dkpw_meta_v1')||'{}')).nextNo === 'A049'", 8000)
        pg.wait_for_timeout(800)
        inpA2 = pg.evaluate("() => (document.getElementById('stNoInput')||{}).value || ''")
        metaA = get("shops/dream/meta/main") or {}
        mwA = writes(since2, "shops/dream/meta/main")
        mwB = writes(since2, "shops/dream-karrot-only/meta/main")
        record("S2 사장님 첫 입장 — 매장 A049 유지", okA and metaA.get("nextNo") == "A049", {"okA": okA, "remote": metaA.get("nextNo")})
        record("S2 당근셀러 B 전환 — 원격 B008 유지·로컬 B008", okB and metaB.get("nextNo") == "B008", {"okB": okB, "remote": metaB.get("nextNo")})
        record("S2 당근셀러 품번 칸 B008", inpB == "B008", inpB)
        record("S2 매장 A 복귀 — A049 유지·품번 칸 A049", okA2 and metaA.get("nextNo") == "A049" and inpA2 == "A049", {"okA2": okA2, "inp": inpA2, "remote": metaA.get("nextNo")})
        record("S2 전환 중 원격 meta 를 낮춘 쓰기 0건", len(mwA) == 0 and len(mwB) == 0, {"A": mwA, "B": mwB})
        ctx.close()

        # ── S2b · 당근셀러 원격 meta 가 비정상 접두사(A003)일 때 새 사장님 전환 ──
        reset_store(); seed_common(meta_b="A003")
        put("shops/dream-karrot-only/items/iS_A001", {"no": "A001", "name": "테스트1", "price": 0, "chest": "", "len": "", "size": "",
                                                       "note": "", "desc": "", "cuts": 7, "createdAt": 1, "updatedAt": 2, "thumb": "", "uid": "seed"})
        put("shops/dream-karrot-only/items/iS_B001", {"no": "B001", "name": "테스트2", "price": 0, "chest": "", "len": "", "size": "",
                                                       "note": "", "desc": "", "cuts": 7, "createdAt": 1, "updatedAt": 2, "thumb": "", "uid": "seed"})
        since2b = len(REQS)
        ctx, pg = new_ctx(b)
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(400)
        tap_pin(pg, PIN_OWNER)
        wait_js(pg, "() => document.documentElement.getAttribute('data-sync') === 'live'", 10000)
        wait_js(pg, "() => (JSON.parse(localStorage.getItem('dkpw_meta_v1')||'{}')).nextNo === 'A049'", 8000)
        pg.wait_for_timeout(500)
        pg.evaluate("() => document.getElementById('wsBtnSeller').click()")
        pg.wait_for_timeout(1500)
        inp2b = pg.evaluate("() => (document.getElementById('stNoInput')||{}).value || ''")
        mw2b = writes(since2b, "shops/dream-karrot-only/meta/main")
        m2b = get("shops/dream-karrot-only/meta/main") or {}
        record("S2b 셀러 원격 meta 가 A003 이어도 전환 시 쓰기 0건·원격 유지", len(mw2b) == 0 and m2b.get("nextNo") == "A003", {"writes": mw2b, "remote": m2b.get("nextNo")})
        record("S2b 당근셀러 화면은 B 품번으로 동작", bool(inp2b) and inp2b.startswith("B"), inp2b)
        ctx.close()

        # ── S3 · 첫 원격 meta 스냅샷 전 로컬 저장(경합) ──
        reset_store(); seed_common()
        since3 = len(REQS)
        ctx, pg = new_ctx(b, delay_meta=1500)
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(300)
        tap_pin(pg, PIN_STAFF)
        live3 = wait_js(pg, "() => document.documentElement.getAttribute('data-sync') === 'live'", 6000)
        # 첫 meta 스냅샷 도착 전 (지연 1500ms) 로컬에서 A050 저장
        pre = pg.evaluate("() => ({ ready: !!__v48.sync.metaReady, mode: __v48.sync.mode })")
        pg.evaluate("() => { __v48.meta.nextNo = 'A050'; __v48.saveMeta(); }")
        pg.wait_for_timeout(200)
        early_writes = writes(since3, "shops/dream/meta/main")
        conv = wait_store("shops/dream/meta/main", "nextNo", "A050", 5.0, pg)
        pg.wait_for_timeout(400)
        r3 = (get("shops/dream/meta/main") or {}).get("nextNo")
        l3 = local_json(pg, "dkpw_meta_v1").get("nextNo")
        bad3 = no_meta_write_below("shops/dream/meta/main", "A050", since3)
        record("S3 스냅샷 전에는 metaReady=false 이고 pushMeta 쓰기 없음", live3 and pre.get("ready") is False and len(early_writes) == 0, {"live": live3, "pre": pre, "writes": early_writes})
        record("S3 스냅샷 지연 중 로컬 A050 저장 — 원격이 A049 로 덮이지 않고 A050", r3 == "A050" and l3 == "A050" and conv, {"remote": r3, "local": l3, "conv": conv})
        record("S3 A050 보다 낮춘 meta 쓰기 0건", len(bad3) == 0, bad3)
        ctx.close()

        # ── S6 · 원격 meta 문서가 없을 때 한 번 만든다 ──
        reset_store(); seed_common(with_dream_meta=False)
        ctx, pg = new_ctx(b)
        pg.goto(BASE + "/index.html", wait_until="load")
        pg.wait_for_timeout(300)
        tap_pin(pg, PIN_STAFF)
        pg.wait_for_timeout(1800)
        m6 = get("shops/dream/meta/main")
        record("S6 원격 meta 가 없으면 이 폰 값으로 문서 생성(A001)", bool(m6) and m6.get("nextNo") == "A001", m6)
        ctx.close()

        # ── S8 · 전체 오류 재확인 ──
        record("전체 콘솔·페이지 오류 0건", len(ERRS) == 0, ERRS[:3])

        b.close()

    srv.shutdown()
    OUT.write_text(json.dumps({"passed": len(PASS), "failed": len(FAIL), "results": results,
                               "source": str(ROOT / "index.html"), "firestore": "mock-local", "data": "synthetic"},
                              ensure_ascii=False, indent=2))
    print("\n== PASS %d / FAIL %d ==" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED: " + " | ".join(FAIL))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(run())
