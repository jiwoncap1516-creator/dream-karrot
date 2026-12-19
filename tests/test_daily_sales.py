"""Date aggregation regressions. Synthetic data only; every external request blocked."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from argparse import ArgumentParser
import os
import json
import hashlib
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = ArgumentParser(description=__doc__)
parser.add_argument('--source-html', type=Path, default=ROOT/'index.html')
parser.add_argument('--output-dir', type=Path, default=ROOT/'tests')
parser.add_argument('--benchmark', action='store_true')
parser.add_argument('--benchmark-only', action='store_true')
parser.add_argument('--timezone', action='append', choices=['Asia/Seoul','UTC','America/Los_Angeles'])
parser.add_argument('--verbose', action='store_true')
args = parser.parse_args()
SOURCE = args.source_html.read_text()
timezones=args.timezone or ['Asia/Seoul','UTC','America/Los_Angeles']
args.output_dir.mkdir(parents=True,exist_ok=True)
if not args.benchmark_only:
    (args.output_dir/'daily_results.json').write_text('[]\n')
EXPORT = '''
  window.__daily = {
    k2TodayMine, k2TodayIso, k2KstIso, kdtISO, ksHistAll, ksHistRec, ksRevIso, ksRevPaint,
    sksDoneDateKey, sksDoneGroups, sksDoneInRange, sksNormRec, sksApply, sksSalesOpen,
    listenHistory, listenSeller, stopAllListeners, ksRevOpen, renderKs, resetStateForWorkspace,
    get syncState() { return sync; },
    setWorkspaceForTest(ws) { WS=ws; state.tab='kship'; },
    get history() { return KS_H; }, get sellerHistory() { return KS_S; },
    get seller() { return sks; }, get report() { return KS_REV; },
    seed(rows) { items.splice(0, items.length, ...rows); KS_H.dream=[]; KS_H.local=[]; KS_S.done=[]; KS_S.dispatches=[]; }
  };
'''
assert SOURCE.count('  bootSync();') == 1
# Do not initialize any backend. The production source and authentication remain intact.
HTML = SOURCE.replace('  bootSync();', EXPORT).encode()
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path.split('?')[0] in ('/', '/index.html'):
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(HTML)
        else: super().do_GET()
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
results=[]; benchmarks=[]
with sync_playwright() as p:
    options={'args':['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}
    if os.environ.get('CHROMIUM_EXECUTABLE'): options['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
    browser=p.chromium.launch(**options)
    for timezone in timezones:
        ctx=browser.new_context(timezone_id=timezone, service_workers='block', viewport={'width':390,'height':844})
        ctx.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base+'/') else route.abort())
        page=ctx.new_page(); errors=[]
        page.on('pageerror', lambda error:errors.append(str(error)))
        page.goto(base+'/',wait_until='load'); page.wait_for_function('window.__daily')
        cases=[] if args.benchmark_only else page.evaluate('''() => {
          const a=__daily, now=Date.now(), today=a.k2TodayIso(), md=today.slice(5).replace('-','/');
          const make=(i,legacy=false)=>({id:'sample-'+i,no:'A00'+i,k:true,kst:2,price:10000+i*1000,kdate:legacy?md:today,createdAt:now-60000,...(legacy?{}:{packDate:today})});
          const rows=Array.from({length:7},(_,i)=>make(i+1,i>=4));
          a.seed(rows);
          const todaySales=a.ksHistAll().filter(r=>a.ksRevIso(r)===today);
          const out=[
            {name:'seven completed items retain all dates in daily sales',expected:7,actual:todaySales.length},
            {name:'daily amount includes all seven completed items',expected:98000,actual:todaySales.reduce((n,r)=>n+r.price,0)},
            {name:'top summary sees the same seven completed items',expected:7,actual:a.k2TodayMine().length}
          ];
          a.report.tab='day'; a.ksRevPaint();
          out.push({name:'daily report displays all seven completed items',expected:'7건',actual:document.querySelector('#ksaleBody .ksale-dayhead > span').textContent});
          document.getElementById('ksRevFrom').value=today; document.getElementById('ksRevTo').value=today;
          a.report.tab='range'; a.ksRevPaint();
          out.push({name:'today range report displays the same seven items',expected:'7건',actual:document.querySelector('#ksaleBody .ksale-tot .tot .n').textContent});
          const source={id:'history-only',kdate:md,createdAt:now,price:15000};
          out.push({name:'history normalization retains a reliable creation-date anchor',expected:today,actual:a.ksRevIso(a.ksHistRec(source))});
          out.push({name:'normalized history remains dated after reopening',expected:today,actual:a.ksRevIso(a.ksHistRec(a.ksHistRec(source)))});
          a.history.dream=rows.map((r,i)=>({...r,createdAt:undefined,packDate:undefined,price:i===6?27000:r.price}));
          const merged=a.ksHistAll().filter(r=>a.ksRevIso(r)===today);
          out.push({name:'older undated history copies do not hide current completed items',expected:7,actual:merged.length});
          out.push({name:'date recovery preserves the authoritative sale price',expected:108000,actual:merged.reduce((n,r)=>n+r.price,0)});
          const oldYear=String(Number(today.slice(0,4))-1)+today.slice(4);
          out.push({name:'explicit previous-year seller date is preserved',expected:oldYear,actual:a.sksDoneDateKey({kdate:oldYear,doneAt:now})});
          out.push({name:'unknown-year seller history is not assigned to today',expected:'',actual:a.sksDoneDateKey({kdate:md})});
          out.push({name:'unknown-year seller history is excluded from a dated range',expected:0,actual:a.sksDoneInRange([{kdate:md}],today,today).length});
          const input=rows.map((r,i)=>({...r,kst:i<4?2:1}));
          a.seed(input);
          out.push({name:'pending dispatches do not become completed revenue',expected:4,actual:a.ksHistAll().filter(r=>a.ksRevIso(r)===today).length});
          a.seed(rows); a.report.tab='day'; a.report.open={}; a.report.ready=false; a.ksRevOpen();
          out.push({name:'today opens expanded when the daily report first opens',expected:1,actual:document.querySelectorAll('#ksaleBody .ksale-dayhead[aria-expanded="true"]').length});
          a.setWorkspaceForTest('shop'); a.seed(rows.slice(0,4)); a.ksRevPaint(); a.seed(rows); a.renderKs(true);
          out.push({name:'open store report refreshes when completed items increase',expected:'7건',actual:document.querySelector('#ksaleBody .ksale-tot .tot .n').textContent});
          a.seed(rows.slice(0,4)); a.renderKs(true);
          out.push({name:'open store report refreshes when completion is undone',expected:'4건',actual:document.querySelector('#ksaleBody .ksale-tot .tot .n').textContent});
          a.seed([{...make(1),price:0}]); a.ksRevPaint();
          out.push({name:'zero-price completed items still count',expected:1,actual:a.ksHistAll().filter(r=>a.ksRevIso(r)===today).length});
          a.sellerHistory.done=[{id:'sample-1',no:'B001',kdate:today,doneAt:now,price:20000}];
          out.push({name:'identical IDs in store and seller count as separate sales',expected:2,actual:a.ksHistAll().length});

          const remoteRows=rows.map(r=>({...r,kdate:today,doneAt:now}));
          const snapshot=list=>({forEach:fn=>list.forEach(r=>fn({id:r.id,data:()=>({...r})}))});
          a.setWorkspaceForTest('seller'); a.seller.loaded=true; a.seller.done=remoteRows.slice(0,4);
          a.seller.rangeFrom=today; a.seller.rangeTo=today; a.sksSalesOpen();
          document.getElementById('sksFrom').focus();
          a.sksApply('done',snapshot(remoteRows));
          out.push({name:'open seller sales report refreshes from four to seven after a live update',expected:'7건',actual:document.querySelector('#sksSalesBody [data-km="all-cnt"]').textContent});
          out.push({name:'date-field focus survives live report refresh',expected:'sksFrom',actual:document.activeElement.id});
          out.push({name:'selected report range survives live updates',expected:today,actual:document.getElementById('sksFrom').value});
          a.seller.done=remoteRows; a.sksSalesOpen(); a.sksApply('done',snapshot(remoteRows.slice(0,4)));
          out.push({name:'open seller report also refreshes after completion is undone elsewhere',expected:'4건',actual:document.querySelector('#sksSalesBody [data-km="all-cnt"]').textContent});
          document.getElementById('sksSalesSheet').classList.remove('on');
          document.getElementById('ksaleSheet').classList.remove('on');

          let subscriptions=[];
          a.syncState.fs={collection:(...path)=>({path}),doc:(...path)=>({path}),onSnapshot:(ref,done,error)=>{subscriptions.push({done,error});return()=>{};}};
          a.syncState.db={}; a.seed([]); a.setWorkspaceForTest('shop');
          a.listenHistory(); const oldHistory=subscriptions[0]; a.stopAllListeners(); a.setWorkspaceForTest('seller');
          oldHistory.done(snapshot([remoteRows[0]]));
          out.push({name:'stopped store history cannot enter the seller workspace',expected:0,actual:a.history.dream.length});
          a.history.dream=[]; a.setWorkspaceForTest('shop'); oldHistory.done(snapshot([remoteRows[0]]));
          out.push({name:'stopped history also stays stopped after switching back',expected:0,actual:a.history.dream.length});
          a.history.dream=[]; subscriptions=[]; a.listenSeller(); const oldSeller=subscriptions.slice();
          a.stopAllListeners(); a.setWorkspaceForTest('seller');
          oldSeller[0].done(snapshot([remoteRows[0]])); oldSeller[1].done(snapshot([remoteRows[1]]));
          out.push({name:'stopped seller subscriptions do not update a different workspace',expected:0,actual:a.sellerHistory.dispatches.length+a.sellerHistory.done.length});
          a.sellerHistory.dispatches=[]; a.sellerHistory.done=[]; a.setWorkspaceForTest('shop');
          oldSeller[1].done(snapshot([remoteRows[1]]));
          out.push({name:'old seller callbacks stay stopped after switching back',expected:0,actual:a.sellerHistory.done.length});
          return out;
        }''')
        for case in cases:
            case['timezone']=timezone; case['passed']=case['expected']==case['actual']; results.append(case)
            if args.verbose or not case['passed']:
                print(('PASS ' if case['passed'] else 'FAIL ')+timezone+' '+case['name']+' '+str(case['actual']),flush=True)
        if args.benchmark or args.benchmark_only:
            measured=page.evaluate('''() => {
              const a=__daily, today=a.k2TodayIso(), now=Date.now();
              a.setWorkspaceForTest('shop');
              const rows=Array.from({length:1200},(_,i)=>({id:'load-'+i,no:'A'+i,k:true,kst:2,price:10000,kdate:today,doneAt:now,createdAt:now,packDate:today}));
              a.seed(rows); a.history.dream=rows.map(r=>({...r,itemId:r.id,src:'dream'})); a.history.local=a.history.dream.slice();
              a.report.open={}; a.report.tab='range'; document.getElementById('ksRevFrom').value=today; document.getElementById('ksRevTo').value=today;
              const times=[];
              for(let i=0;i<14;i++){const start=performance.now(); a.ksRevPaint(); if(i>=2)times.push(performance.now()-start);}
              times.sort((x,y)=>x-y);
              return {records:1200,samples:times.length,median_ms:times[Math.floor(times.length/2)],min_ms:times[0],count:document.querySelector('#ksaleBody .ksale-tot .tot .n').textContent,amount:document.querySelector('#ksaleBody .ksale-tot .tot .p').textContent};
            }''')
            measured['timezone']=timezone; benchmarks.append(measured); print('BENCH '+json.dumps(measured),flush=True)
            if not args.benchmark_only:
                for name,expected,actual in [('1200-sale load count','1200건',measured['count']),('1200-sale load amount','12,000,000원',measured['amount'])]:
                    results.append({'name':name,'timezone':timezone,'expected':expected,'actual':actual,'passed':expected==actual})
        results.append({'name':'script errors','timezone':timezone,'expected':[],'actual':errors,'passed':not errors})
        ctx.close()
    browser.close()
server.shutdown(); server.server_close()
print(json.dumps({'passed':sum(r['passed'] for r in results),'total':len(results),'mode':'benchmark-only' if args.benchmark_only else 'regression'},ensure_ascii=False))
args.output_dir.mkdir(parents=True,exist_ok=True)
manifest={'source_sha256':hashlib.sha256(args.source_html.read_bytes()).hexdigest(),'test_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'external_requests':'blocked','data':'synthetic','timezones':timezones,'checks':len(results)}
if not args.benchmark_only:
    (args.output_dir/'daily_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    (args.output_dir/'daily_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
if benchmarks:
    (args.output_dir/'daily_benchmark.json').write_text(json.dumps({'manifest':manifest,'benchmarks':benchmarks},indent=2)+'\n')
raise SystemExit(0 if all(r['passed'] for r in results) else 1)
