from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from html.parser import HTMLParser
import base64
import io
import json
import os
import hashlib
import re
import subprocess
import traceback

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get('KARROT_SOURCE_DIR', str(ROOT.parent)))
RESULTS = []
HOOKS = ['setTab','setLang','shareRows','shareShowRows','shareCutItems','shareReorder','shareZoom',
         'shareZoomDelete','shareZoomPaint','zoomPhoto','k2Delete','k2UndoLast','k2DateSave','k2DayKey',
         'k2DoneSelected','k2Make','ksRevIso','ksRevDateKey','ksHistAll','ksRevPaint','ksHistLoad',
         'renderKs','renderShare','backup','restoreFile','removeItem','bjDelete','idbPut','idbGet','idbKeys',
         'saveItems','render','pushChanges','sharePickleText','shareText','planCuts','cutTarget',
         'shareAddPhotoFile','addFiles','t0Split','saveStudio','kdtISO','k2Groups','k2TodayMine','k2SelToggleToday',
         'k2SaveEdit','k2OpenEdit','k2Fill','shareAddAiPhoto','k2Rows','k2TodayIso']
SOURCE_BYTES = (SOURCE / 'index.html').read_bytes()
SOURCE_SHA256 = hashlib.sha256(SOURCE_BYTES).hexdigest()
HTML = SOURCE_BYTES.decode()
HOOKS = [name for name in HOOKS if re.search(r'function\s+' + name + r'\(', HTML)]
EXPORT = '\nwindow.__audit={' + ','.join(HOOKS) + ', get items(){return items;}, get share(){return share;}, get sync(){return sync;}, get K2(){return K2;}, get KS_S(){return KS_S;}, get KS_H(){return KS_H;}, get zoomView(){return zoomView;}, get state(){return state;}, get photos(){return photos;}, get cuts(){return cuts;}, get busy(){return busy;} };\n'
assert HTML.count('  bootSync();') == 1
HTML = HTML.replace('  bootSync();', EXPORT + '  bootSync();')

def fixture_image(color, label):
    image = Image.new('RGB', (800, 1100), color)
    draw = ImageDraw.Draw(image)
    draw.rectangle((20,20,780,1080), outline='white', width=12)
    draw.text((170,400), label, fill='white', font_size=85)
    out = io.BytesIO(); image.save(out, format='JPEG', quality=80)
    return 'data:image/jpeg;base64,' + base64.b64encode(out.getvalue()).decode()

IMAGES = [fixture_image(c, f'PHOTO {i+1}') for i,c in enumerate(['#a53838','#267548','#3653a1'])]
BOOT = r"""(() => {
 const images=__IMAGES__;
 const clone=x=>JSON.parse(JSON.stringify(x));
 const stamp=Date.now()-10000;
 const date=new Date(stamp+9*3600000).toISOString().slice(0,10);
 const md=date.slice(5).replace('-','/');
 const localItems=[
  {id:'item1',no:'A001',name:'지시서 테스트',price:10000,k:true,b:false,kst:1,collect:'TEST-001',kdate:md,
   photoKey:'photo1',photoKey2:'photo2',photoKey3:'photo3',thumb:images[0],thumb2:images[1],thumb3:images[2],createdAt:stamp,updatedAt:stamp},
  {id:'item2',no:'B001',name:'번장 테스트',price:15000,k:false,b:true,bjq:stamp,kst:0,createdAt:stamp,updatedAt:stamp}
 ];
 const seed={
  'shops/dream/share/share1':{no:'S001',name:'공유 테스트',price:12000,chest:50,len:70,size:'M',desc:'합성 테스트 상품입니다.',n:3,ths:images,ts:stamp,at:stamp,uid:'synthetic',tags:['빈티지'],cat:'의류'},
  'shops/dream-karrot-only/dispatches/seller1':{no:'SELL001',name:'셀러 사진 3장 테스트',price:25000,kno:'SELL-01',kdate:md,img:images[0],img2:images[1],img3:images[2],createdAt:stamp,updatedAt:stamp}
 };
 localItems.forEach(it=>seed['shops/dream/items/'+it.id]=it);
 images.forEach((d,i)=>seed['shops/dream/share/share1/photos/p'+i]={i,d,kind:'cut',lb:'사진 '+(i+1),at:stamp});
 if (!sessionStorage.getItem('audit_seeded')) {
  localStorage.clear(); sessionStorage.setItem('audit_seeded','yes');
  localStorage.setItem('dkpw_items_v1',JSON.stringify(localItems));
  localStorage.setItem('dkpw_meta_v1',JSON.stringify({nextNo:'A002',note:'테스트',quality:'720'}));
  localStorage.setItem('dkpw_pin_v1','synthetic-test-session');
  sessionStorage.setItem('audit_remote',JSON.stringify(seed));
 }
 const db=JSON.parse(sessionStorage.getItem('audit_remote'));
 const listeners=[],ops=[];
 const path=(...args)=>args.slice(1).map(x=>typeof x==='object'?x.path:x).join('/');
 const ref=(kind,...args)=>({kind,path:path(...args)});
 const docSnapshot=p=>({id:p.split('/').pop(),ref:{path:p,kind:'doc'},exists:()=>Object.prototype.hasOwnProperty.call(db,p),data:()=>clone(db[p]||{})});
 const snapshot=r=>r.kind==='doc'?docSnapshot(r.path):{forEach:fn=>Object.keys(db).filter(p=>p.startsWith(r.path+'/')&&p.split('/').length===r.path.split('/').length+1).forEach(p=>fn(docSnapshot(p)))};
 const notify=p=>listeners.filter(l=>l.r.path===p||(l.r.kind==='col'&&p.startsWith(l.r.path+'/')&&p.split('/').length===l.r.path.split('/').length+1)).forEach(l=>queueMicrotask(()=>l.fn(snapshot(l.r))));
 const persist=()=>sessionStorage.setItem('audit_remote',JSON.stringify(db));
 window.__fixture={db,ops,images,fail:false,fs:{
  getFirestore:()=>({}),collection:(...a)=>ref('col',...a),doc:(...a)=>ref('doc',...a),
  getDoc:r=>Promise.resolve(docSnapshot(r.path)),
  getDocs:r=>{ops.push({op:'getDocs',path:r.path});return Promise.resolve(snapshot(r));},
  setDoc:(r,v,o)=>{ops.push({op:'setDoc',path:r.path,value:clone(v)});if(window.__fixture.fail)return Promise.reject(new Error('synthetic write failure'));db[r.path]=o&&o.merge?Object.assign({},db[r.path]||{},clone(v)):clone(v);persist();notify(r.path);return Promise.resolve();},
  deleteDoc:r=>{ops.push({op:'deleteDoc',path:r.path});if(window.__fixture.fail)return Promise.reject(new Error('synthetic delete failure'));delete db[r.path];persist();notify(r.path);return Promise.resolve();},
  onSnapshot:(r,fn,err)=>{ops.push({op:'listen',path:r.path});const l={r,fn,err};listeners.push(l);queueMicrotask(()=>{if(listeners.includes(l))fn(snapshot(r));});return()=>{const i=listeners.indexOf(l);if(i>=0)listeners.splice(i,1);};},
  writeBatch:()=>{const jobs=[];return{
    set:(r,v,o)=>jobs.push({kind:'set',r,v:clone(v),o}),delete:r=>jobs.push({kind:'delete',r}),
    commit:()=>{ops.push({op:'batch',paths:jobs.map(j=>j.r.path)});if(window.__fixture.fail)return Promise.reject(new Error('synthetic batch failure'));
      jobs.forEach(j=>{if(j.kind==='delete')delete db[j.r.path];else db[j.r.path]=j.o&&j.o.merge?Object.assign({},db[j.r.path]||{},j.v):j.v;});
      persist();jobs.forEach(j=>notify(j.r.path));return Promise.resolve();}
   };}
 }, mutate:(p,v)=>{if(v===null)delete db[p];else db[p]=Object.assign({},db[p]||{},v);persist();notify(p);},
 notify,persist};
})();""".replace('__IMAGES__',json.dumps(IMAGES))

FS_MODULE = '\n'.join(f'export const {name}=(...args)=>window.__fixture.fs.{name}(...args);' for name in ['getFirestore','collection','doc','getDoc','getDocs','setDoc','deleteDoc','onSnapshot','writeBatch'])
APP_MODULE = 'export const getApps=()=>[]; export const initializeApp=()=>({}); export const getApp=()=>({});'
AUTH_MODULE = 'export const getAuth=()=>({currentUser:{uid:"synthetic-audit"}}); export const signInAnonymously=()=>Promise.resolve({user:{uid:"synthetic-audit"}});'

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path.split('?')[0] in ('/', '/index.html'):
            body=HTML.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(body)
        else: super().do_GET()

class Audit:
    def __init__(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(SOURCE)))
        Thread(target=self.server.serve_forever,daemon=True).start()
        self.base=f'http://127.0.0.1:{self.server.server_port}'
        self.pw=sync_playwright().start()
        launch_options={'args':['--no-sandbox','--disable-dev-shm-usage']}
        if os.environ.get('CHROMIUM_EXECUTABLE'):
            launch_options['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
        self.browser=self.pw.chromium.launch(**launch_options)
        self.contexts=[]
    def open(self,width=390,height=844):
        ctx=self.browser.new_context(viewport={'width':width,'height':height},locale='ko-KR',timezone_id='Asia/Seoul',service_workers='block',accept_downloads=True,has_touch=True)
        self.contexts.append(ctx)
        ctx.add_init_script(BOOT)
        def route(r):
            url=r.request.url
            if url.startswith(self.base+'/'): return r.continue_()
            module=None
            if '/firebasejs/' in url:
                if url.endswith('/firebase-firestore.js'): module=FS_MODULE
                elif url.endswith('/firebase-auth.js'): module=AUTH_MODULE
                elif url.endswith('/firebase-app.js'): module=APP_MODULE
            if module is not None:return r.fulfill(status=200,content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'},body=module)
            return r.abort()
        ctx.route('**/*',route)
        page=ctx.new_page(); page.audit_errors=[]
        page.on('pageerror',lambda e:page.audit_errors.append(str(e)))
        page.on('dialog',lambda d:d.accept())
        page.goto(self.base+'/',wait_until='load')
        page.wait_for_function("window.__audit && document.documentElement.dataset.sync==='live'")
        page.wait_for_function('window.__audit.share.items.length===1')
        page.wait_for_timeout(80)
        return page
    def close(self):
        for c in self.contexts:c.close()
        self.browser.close();self.pw.stop();self.server.shutdown();self.server.server_close()

def check(name,expected,actual,source='',detail=''):
    passed=expected==actual
    RESULTS.append(dict(name=name,passed=passed,expected=expected,actual=actual,source=source,detail=detail))
    print(('PASS' if passed else 'FAIL')+' '+name+('' if passed else ': '+str(actual)[:350]),flush=True)

def colors(page,expression):
    return page.evaluate('''async(urls)=>Promise.all(urls.map(src=>new Promise((resolve,reject)=>{
      const image=new Image();image.onerror=reject;image.onload=()=>{
        const c=document.createElement('canvas');c.width=c.height=1;
        const cx=c.getContext('2d');cx.drawImage(image,0,0,1,1);
        const p=cx.getImageData(0,0,1,1).data;
        resolve(p[0]>p[1]&&p[0]>p[2]?1:(p[1]>p[2]?2:3));
      };image.src=src;
    })))''',page.evaluate(expression))

def scenario(name,fn):
    try:fn()
    except Exception as e:
        RESULTS.append(dict(name=name,passed=False,harness_error=True,error=str(e),traceback=traceback.format_exc()))
        print('ERROR '+name+': '+str(e)[:250],flush=True)

def main():
    audit=Audit()
    try:
        def smoke():
            p=audit.open()
            check('초기 실행 JavaScript 오류',[],p.audit_errors)
            for tab,view in [('capture','viewCapture'),('share','viewShare'),('bunjang','viewBunjang'),('kship','viewKship')]:
                p.evaluate('(tab)=>__audit.setTab(tab)',tab)
                check('탭 열기 '+tab,True,p.locator('#'+view).is_visible())
            check('공유 사진 읽기',3,p.evaluate('async()=>{const a=__audit;return(await a.shareRows(a.share.items[0])).length}'))
        scenario('smoke',smoke)

        def backup():
            p=audit.open()
            p.evaluate("async()=>{for(let i=0;i<3;i++){const b=await(await fetch(__fixture.images[i])).blob();await __audit.idbPut('photo'+(i+1),b)}}")
            with p.expect_download() as pending:p.evaluate('__audit.backup()')
            file=ROOT/'synthetic-backup.json';pending.value.save_as(file)
            data=json.loads(file.read_text())
            check('JSON 백업에 지시서 사진 3장 원본 포함',3,len(data['photos']), 'index.html:8098','3개 원본을 IndexedDB에 넣고 앱의 백업을 다운로드')
            p.evaluate('(data)=>__audit.restoreFile(new File([JSON.stringify(data)],"synthetic.json",{type:"application/json"}))',data)
            p.wait_for_function("document.getElementById('toast').textContent.includes('복원 완료')")
            present=p.evaluate("async()=>{const it=__audit.items.find(x=>x.id==='item1');return Promise.all(['photoKey','photoKey2','photoKey3'].map(async k=>!!(await __audit.idbGet(it[k]))))}")
            check('백업 복원 후 지시서 원본 사진 3장 유지',[True,True,True],present,'index.html:8140')
        scenario('backup',backup)

        def seller_undo():
            p=audit.open()
            p.wait_for_function('__audit.KS_S.dispatches.length===1')
            p.evaluate("__audit.k2Delete('seller','seller1')")
            p.wait_for_function('__audit.KS_S.trash.length===1')
            check('셀러 지시서 삭제 보관함에 세 번째 사진 유지',True,p.evaluate("!!__fixture.db['shops/dream/k2trash/seller1'].img3"),'index.html:12555')
            p.evaluate('__audit.k2UndoLast()')
            p.wait_for_function('__audit.KS_S.dispatches.length===1')
            check('셀러 지시서 복구 후 세 번째 사진 유지',True,p.evaluate("!!__fixture.db['shops/dream-karrot-only/dispatches/seller1'].img3"),'index.html:13128')
        scenario('seller_undo',seller_undo)

        def middle_delete():
            p=audit.open();p.evaluate("__audit.setTab('share')")
            p.evaluate('async()=>{let x=__audit.share.items[0];await __audit.shareRows(x);__audit.shareZoom(x,1)}')
            p.evaluate('__audit.shareZoomDelete()')
            p.wait_for_function('__audit.share.items[0].n===2')
            thumbs=colors(p,"__fixture.db['shops/dream/share/share1'].ths")
            full=p.evaluate("__audit.shareShowRows(__audit.share.items[0]).map(r=>__fixture.images.indexOf(r.d)+1)")
            check('중간 사진 삭제 후 실제 사진 목록',[1,3],full)
            check('중간 사진 삭제 후 저장된 미리보기 목록',[1,3],thumbs,'index.html:11268')
        scenario('middle_delete',middle_delete)

        def stale_photos():
            p=audit.open();p.evaluate("__audit.setTab('share')")
            p.evaluate('async()=>{let x=__audit.share.items[0];await __audit.shareRows(x)}')
            p.evaluate("()=>{__fixture.mutate('shops/dream/share/share1/photos/p0',{i:2});__fixture.mutate('shops/dream/share/share1/photos/p2',{i:0});__fixture.mutate('shops/dream/share/share1',{at:Date.now()})}")
            p.wait_for_timeout(80)
            actual=p.evaluate('async()=>{let x=__audit.share.items[0];return(await __audit.shareRows(x)).map(r=>__fixture.images.indexOf(r.d)+1)}')
            check('다른 기기 사진 순서 변경을 현재 기기에서도 반영',[3,2,1],actual,'index.html:10814','하위 사진 문서 i와 상위 at를 바꾼 원격 스냅샷을 보낸 뒤 다시 읽기')
        scenario('stale_photos',stale_photos)

        def reorder_delete_add():
            p=audit.open();p.evaluate("__audit.setTab('share')")
            p.evaluate('async()=>{let x=__audit.share.items[0];await __audit.shareRows(x);await __audit.shareReorder(x,0,2);__audit.shareZoom(x,2)}')
            p.evaluate('__audit.shareZoomDelete()')
            p.wait_for_function('__audit.share.items[0].n===2')
            original=p.evaluate("()=>Object.entries(__fixture.db).filter(([k])=>k.startsWith('shops/dream/share/share1/photos/')).map(([k,v])=>({id:k.split('/').pop(),d:v.d}))")
            p.evaluate("async()=>{const data=await(await fetch(__fixture.images[0])).blob();__audit.shareAddPhotoFile(__audit.share.items[0],new File([data],'extra.jpg',{type:'image/jpeg'}))}")
            p.wait_for_function('__audit.share.items[0].n===3')
            actual=p.evaluate("()=>Object.keys(__fixture.db).filter(k=>k.startsWith('shops/dream/share/share1/photos/')).length")
            check('사진 순서 변경→끝 사진 삭제→추가 후 기존 2장과 새 1장 보존',3,actual,'index.html:10544')
            retained=p.evaluate("(rows)=>rows.every(r=>__fixture.db['shops/dream/share/share1/photos/'+r.id]?.d===r.d)",original)
            check('사진 추가가 남아 있던 사진 문서를 덮어쓰지 않음',True,retained,'index.html:10545')
        scenario('reorder_delete_add',reorder_delete_add)

        def dates():
            p=audit.open();p.evaluate("__audit.setTab('kship')")
            actual=p.evaluate("()=>{const it=__audit.items.find(i=>i.id==='item1');__audit.k2DateSave(it,false,{value:'13/40'});return it.kdate}")
            check('존재하지 않는 출고 날짜 거부',True,actual!='13/40','index.html:12215')
            result=p.evaluate("()=>{const year=new Date().getFullYear()-1;const date=year+'-12-18';return {year,calculated:__audit.ksRevIso({kdate:date,doneIso:date,doneAt:0}),day:__audit.ksRevDateKey({kdate:date,doneIso:date})}}")
            check('이전 연도 매출 조회의 연도 유지',str(result['year'])+'-12-18',result['calculated'],'index.html:12585')
        scenario('dates',dates)

        def done_and_undo():
            p=audit.open();p.evaluate("()=>{__audit.setTab('kship');__audit.K2.sel.item1=1;__audit.k2DoneSelected()}")
            p.wait_for_function("__fixture.db['shops/dream/ksales/item1']")
            check('출고완료 매출 중복 없이 1건',1,p.evaluate('__audit.ksHistAll().length'))
            p.evaluate('__audit.k2UndoLast()')
            p.wait_for_function("!__fixture.db['shops/dream/ksales/item1']")
            check('출고완료 복구 후 매출 제거',0,p.evaluate('__audit.ksHistAll().length'))
            check('출고완료 복구 후 지시서 복귀',1,p.evaluate("__audit.items.find(i=>i.id==='item1').kst"))
        scenario('done_and_undo',done_and_undo)

        def undo_failure():
            p=audit.open();p.evaluate("__audit.k2Delete('seller','seller1')")
            p.wait_for_function('__audit.KS_S.trash.length===1')
            p.evaluate("()=>{__fixture.fail=true;__audit.k2UndoLast()}")
            p.wait_for_timeout(100)
            check('셀러 지시서 복구 저장 실패 후 재시도 기록 보존',1,p.evaluate('__audit.K2.undo.length'),'index.html:13118','쓰기 실패 시 복구 배치를 먼저 shift하여 재시도 버튼이 사라지는지 확인')
        scenario('undo_failure',undo_failure)

        def offline_delete():
            p=audit.open()
            p.evaluate("()=>{__audit.sync.mode='local';__audit.removeItem(__audit.items.find(i=>i.id==='item2'))}")
            check('오프라인 상품 삭제 직후',False,p.evaluate("__audit.items.some(i=>i.id==='item2')"))
            p.reload(wait_until='load')
            p.wait_for_function("document.documentElement.dataset.sync==='live'")
            p.wait_for_timeout(100)
            check('오프라인 삭제 상품 재접속 후 삭제 유지',False,p.evaluate("__audit.items.some(i=>i.id==='item2')"),'index.html:5322','로컬 상태에서 삭제한 뒤 같은 원격 자료를 가진 채 앱 재시작')
        scenario('offline_delete',offline_delete)

        def zoom_layout():
            for width in [320,390,1440]:
                p=audit.open(width)
                p.evaluate("__audit.setTab('kship')")
                p.locator('.k2card[data-id="item1"] .k2c-shot').first.click()
                p.wait_for_function("document.getElementById('zoomImg').naturalWidth>0")
                p.locator('#zoomImg').dblclick()
                check('큰 사진 두 번 탭 확대 '+str(width),True,p.evaluate('__audit.zoomView.on'))
                p.locator('#zoomImg').dblclick()
                check('큰 사진 두 번 탭 원복 '+str(width),False,p.evaluate('__audit.zoomView.on'))
                p.locator('#zoomNext').click()
                check('지시서 사진 다음 이동 '+str(width),'2 / 3',p.locator('#zoomCnt').inner_text())
                check('모바일 가로 넘침 '+str(width),True,p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                check('레이아웃 실행 오류 '+str(width),[],p.audit_errors)
        scenario('zoom_layout',zoom_layout)

        def capture_save():
            p=audit.open();p.evaluate("__audit.setTab('capture')")
            for n,expected in [(1,7),(4,7),(5,8),(6,9)]:
                p.evaluate("async(n)=>{let files=[];for(let i=0;i<n;i++){const data=await(await fetch(__fixture.images[i%3])).blob();files.push(new File([data],'photo-'+i+'.jpg',{type:'image/jpeg'}))}__audit.photos.splice(0);await __audit.addFiles(files)}",n)
                p.wait_for_function('!__audit.busy && __audit.cuts.length>0')
                check('실제 사진 '+str(n)+'장 분할 컷 수',expected,p.evaluate('__audit.cuts.length'))
            p.locator('#stNoInput').fill('C099')
            p.locator('#stName').fill('분할 저장 테스트')
            p.locator('#stPrice').fill('30000')
            p.locator('#stSave').click()
            p.wait_for_function("__audit.share.items.some(x=>x.no==='C099')",timeout=15000)
            p.wait_for_function("__audit.state.tab==='share'",timeout=15000)
            x=p.evaluate("__audit.share.items.find(x=>x.no==='C099')")
            check('분할 사진 저장 후 공유함 사진 개수',9,x['n'])
            check('사진 저장 후 상품 정보 보존',30000,x['price'])
            check('저장 후 공유 탭으로 자동 이동','share',p.evaluate('__audit.state.tab'))
            check('사진 분할·저장 중 JavaScript 오류',[],p.audit_errors)
        scenario('capture_save',capture_save)

        def language():
            p=audit.open(320)
            if 'setLang' not in HOOKS:raise RuntimeError('language hook missing')
            for lang in ('ko','th','en'):
                p.evaluate('(lang)=>__audit.setLang(lang)',lang)
                p.evaluate("__audit.setTab('kship')")
                check('언어 전환 '+lang,lang,p.locator('html').get_attribute('lang'))
                check('언어별 좁은 화면 가로 넘침 '+lang,True,p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            check('언어 전환 JavaScript 오류',[],p.audit_errors)
        scenario('language',language)

        def date_edges():
            p=audit.open()
            cases=[
                ('2025-12-18',None,'2025-12-18'),('2027-01-01',None,'2027-01-01'),
                ('2026-02-29',None,''),('2024-02-29',None,'2024-02-29'),
                ('02/30',None,''),('13/40',None,''),('12/20wrong',None,''),
                ('12월 20일','2026-12-19','2026-12-20'),('1218','2026-12-19','2026-12-18'),
                ('12/31','2027-01-01','2026-12-31'),('01/01','2026-12-31','2027-01-01'),
            ]
            for value,anchor,expected in cases:
                got=p.evaluate('(a)=>__audit.kdtISO(a.value,a.anchor)',{'value':value,'anchor':anchor})
                check('날짜 경계 '+value+' / '+str(anchor),expected,got)
            got=p.evaluate("__audit.ksRevIso({kdate:'12/18',doneIso:'2025-12-20'})")
            check('구형 월일 자료의 완료 연도 보존','2025-12-18',got)
            check('연도 근거가 없는 과거 매출의 현재 연도 추정 금지','',p.evaluate("__audit.ksRevIso({kdate:'12/18'})"))
            got=p.evaluate("__audit.k2Groups([{kdate:'2025-12-18'},{kdate:'2026-12-18'}]).length")
            check('서로 다른 연도의 같은 월일을 별도 묶음',2,got)
            got=p.evaluate("()=>{const ds=__audit.k2TodayIso();const old=(+ds.slice(0,4)-1)+ds.slice(4);__audit.items.push({id:'last-year',no:'OLD',kst:1,kdate:old,k:true,price:100});return __audit.k2TodayMine().some(x=>x.id==='last-year')}")
            check('작년 같은 날짜 지시서를 오늘 매출에서 제외',False,got)
            p.evaluate("__audit.setTab('kship')")
            p.locator('#k2TabForm').click()
            p.locator('#k2No').fill('FUTURE1');p.locator('#k2Kno').fill('FUTURE-01');p.locator('#k2Name').fill('다음 해 테스트')
            p.evaluate("()=>{const el=document.getElementById('k2DatePick');el.value='2027-01-01';el.dispatchEvent(new Event('change',{bubbles:true}))}")
            p.locator('#k2Make').click()
            p.wait_for_function("__audit.items.some(x=>x.no==='FUTURE1')")
            check('새 지시서 달력 선택의 다음 해 유지','2027-01-01',p.evaluate("__audit.items.find(x=>x.no==='FUTURE1').kdate"))
            p.locator('.k2card[data-id="item1"] .k2c-date').click()
            p.evaluate("()=>{const el=document.querySelector('.k2card[data-id=\"item1\"] .k2c-dpick');el.value='2027-01-01';el.dispatchEvent(new Event('change',{bubbles:true}))}")
            p.locator('.k2card[data-id="item1"] .dok').click()
            check('카드 안 달력 선택의 다음 해 유지','2027-01-01',p.evaluate("__audit.items.find(x=>x.id==='item1').kdate"))
        scenario('date_edges',date_edges)

        def failure_retries():
            p=audit.open();p.evaluate("__audit.k2Delete('seller','seller1')")
            p.wait_for_function('__audit.KS_S.trash.length===1')
            p.evaluate('async()=>{__fixture.fail=true;await __audit.k2UndoLast()}')
            check('셀러 복구 실패 기록 유지',1,p.evaluate('__audit.K2.undo.length'))
            p.evaluate('async()=>{__fixture.fail=false;await __audit.k2UndoLast()}')
            check('실패 후 셀러 복구 재시도 성공',True,p.evaluate("!!__fixture.db['shops/dream-karrot-only/dispatches/seller1']?.img3"))
            check('셀러 복구 성공 후에만 기록 소비',0,p.evaluate('__audit.K2.undo.length'))
            p.evaluate("()=>{__audit.setTab('kship');__audit.K2.sel.item1=1;__audit.k2DoneSelected()}")
            p.wait_for_function("__fixture.db['shops/dream/ksales/item1']")
            p.evaluate('async()=>{__fixture.fail=true;await __audit.k2UndoLast()}')
            check('출고완료 되돌리기 실패 시 완료 상태 유지',2,p.evaluate("__audit.items.find(x=>x.id==='item1').kst"))
            check('출고완료 되돌리기 실패 시 재시도 유지',1,p.evaluate('__audit.K2.undo.length'))
            p.evaluate('async()=>{__fixture.fail=false;await __audit.k2UndoLast()}')
            check('출고완료 되돌리기 재시도 후 매출 정리',0,p.evaluate('__audit.ksHistAll().length'))
        scenario('failure_retries',failure_retries)

        def atomic_photos_and_live_updates():
            p=audit.open();p.evaluate("__audit.setTab('share')")
            p.evaluate('async()=>{const x=__audit.share.items[0];await Promise.all([__audit.shareRows(x),__audit.shareRows(x),__audit.shareRows(x)])}')
            check('사진 변경 구독이 중복 생성되지 않음',1,p.evaluate("__fixture.ops.filter(o=>o.op==='listen'&&o.path==='shops/dream/share/share1/photos').length"))
            p.evaluate('async()=>{__fixture.fail=true;await __audit.shareReorder(__audit.share.items[0],0,2);__fixture.fail=false}')
            check('순서 저장 실패 시 화면 순서 보존',[1,2,3],colors(p,'__audit.share.rows.share1.map(r=>r.d)'))
            check('순서 저장 실패 시 서버 순서 보존',[0,1,2],p.evaluate("['p0','p1','p2'].map(id=>__fixture.db['shops/dream/share/share1/photos/'+id].i)"))
            p.evaluate("()=>__fixture.mutate('shops/dream/share/share1/photos/p3',{i:3,d:__fixture.images[0],kind:'cut'})")
            p.wait_for_function('__audit.share.rows.share1.length===4')
            check('상위 문서 알림 없이 원격 사진 추가 반영',4,p.evaluate('__audit.share.rows.share1.length'))
            p.evaluate("()=>__fixture.mutate('shops/dream/share/share1/photos/p1',null)")
            p.wait_for_function('__audit.share.rows.share1.length===3')
            check('상위 문서 알림 없이 원격 사진 삭제 반영',[1,3,1],colors(p,'__audit.share.rows.share1.map(r=>r.d)'))
            p.evaluate("async()=>{const x=__audit.share.items[0];await __audit.shareAddAiPhoto(x,{d:__fixture.images[1]},'kids')}")
            check('AI 사진 추가 후 기존 사진과 새 사진 보존',4,p.evaluate('__audit.share.rows.share1.length'))
            check('AI 사진 종류·키즈 정보 보존','kids',p.evaluate("__audit.share.rows.share1.find(r=>r.kind==='ai').sex"))
        scenario('atomic_photos_and_live_updates',atomic_photos_and_live_updates)

        def incomplete_restore():
            p=audit.open()
            p.evaluate('window.__beforeItems=JSON.stringify(__audit.items)')
            p.evaluate("()=>{const data={items:__audit.items,photos:{}};__audit.restoreFile(new File([JSON.stringify(data)],'incomplete.json',{type:'application/json'}))}")
            p.wait_for_function("document.getElementById('toast').textContent.includes('기존 자료를 유지')")
            check('사진이 누락된 구형 백업 복원 시 현재 상품 보존',True,p.evaluate('JSON.stringify(__audit.items)===window.__beforeItems'))
            check('누락된 백업 복원 시 원격 상품 삭제 요청 없음',False,p.evaluate("__fixture.ops.some(o=>o.op==='deleteDoc'&&o.path.startsWith('shops/dream/items/'))"))
        scenario('incomplete_restore',incomplete_restore)

        def deletion_retry():
            p=audit.open()
            p.evaluate("()=>{__fixture.fail=true;__audit.removeItem(__audit.items.find(x=>x.id==='item2'));__audit.pushChanges()}")
            p.wait_for_timeout(80)
            check('상품 삭제 실패 시 대기 기록 보존',True,p.evaluate("!!JSON.parse(localStorage.getItem('dkpw_deleted_v40')).item2"))
            p.evaluate('()=>{__fixture.fail=false;__audit.pushChanges()}')
            p.wait_for_function("!__fixture.db['shops/dream/items/item2']")
            check('상품 삭제 재시도 후 원격 자료 삭제',False,p.evaluate("!!__fixture.db['shops/dream/items/item2']"))
            p.reload(wait_until='load');p.wait_for_function("document.documentElement.dataset.sync==='live'")
            check('삭제 전송 성공 후 재시작해도 재등장하지 않음',False,p.evaluate("__audit.items.some(x=>x.id==='item2')"))
        scenario('deletion_retry',deletion_retry)
    finally:
        audit.close()
        (ROOT/'results.json').write_text(json.dumps(RESULTS,ensure_ascii=False,indent=2))
        summary={'checks':len(RESULTS),'passed':sum(r.get('passed',False) for r in RESULTS),'failed':sum(not r.get('passed',False) for r in RESULTS)}
        manifest=dict(summary,source_sha256=SOURCE_SHA256,app_version='40',data='synthetic',firestore='mock',browser=audit.browser.version)
        (ROOT/'test_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
        print(json.dumps(summary,ensure_ascii=False))
        if summary['failed']: raise SystemExit(1)

if __name__=='__main__':main()
