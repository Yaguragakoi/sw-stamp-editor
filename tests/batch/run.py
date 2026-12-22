# 画面なしのまとめ実行。MOD フォルダを読み、書き込みは別フォルダ（overlay）に貯める。
# python3 tests/batch/run.py <html> <mod> <rom> <overlay> <ops.json> [png の頭]
import sys,asyncio,json,os,threading,http.server,urllib.parse
from playwright.async_api import async_playwright
html,modd,romd,over,opsf=sys.argv[1:6];png=sys.argv[6] if len(sys.argv)>6 else '/tmp/batch'
ROOT={'mod':[over,modd],'rom':[romd],'shot':[os.path.dirname(os.path.abspath(png))]}
def find(r,p):
    for d in ROOT[r]:
        f=os.path.join(d,p)
        if os.path.exists(f): return f
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def out(s,c,b=b''):
        s.send_response(c);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Access-Control-Allow-Methods','*');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def q(s):
        u=urllib.parse.urlparse(s.path);return u.path,dict(urllib.parse.parse_qsl(u.query,keep_blank_values=True))
    def do_OPTIONS(s): s.out(204)
    def do_GET(s):
        k,q=s.q()
        if k=='/': return s.out(200,open(html,'rb').read())
        r,p=q['r'],q['p']
        if k=='/ls':
            o={}
            for d in ROOT[r]:
                f=os.path.join(d,p)
                if os.path.isdir(f):
                    for e in os.scandir(f): o.setdefault(e.name,'d' if e.is_dir() else 'f')
            ok=any(os.path.isdir(os.path.join(d,p)) for d in ROOT[r])
            return s.out(200 if ok else 404,json.dumps(o).encode())
        f=find(r,p)
        if k=='/st': return s.out(200,(b'n' if not f else b'd' if os.path.isdir(f) else b'f'))
        if f and os.path.isfile(f): return s.out(200,open(f,'rb').read())
        s.out(404)
    def do_POST(s):
        k,q=s.q();b=s.rfile.read(int(s.headers.get('Content-Length') or 0));f=os.path.join(ROOT[q['r']][0],q['p']);os.makedirs(os.path.dirname(f),exist_ok=True);open(f,'wb').write(b);s.out(200)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
JS='''
const U=(k,r,p)=>`/${k}?r=${r}&p=${encodeURIComponent(p)}`,J=(a,b)=>a?a+'/'+b:b;
const NF=()=>new DOMException('not found','NotFoundError');
class FH{constructor(r,p){this.kind='file';this.r=r;this.p=p;this.name=p.split('/').pop();}
 async getFile(){const q=await fetch(U('f',this.r,this.p));if(!q.ok)throw NF();return new File([await q.arrayBuffer()],this.name,{lastModified:1});}
 async createWritable(){const c=[],t=this;return{write:async d=>{c.push(d&&d.type==='write'?d.data:d)},close:async()=>{const q=await fetch(U('w',t.r,t.p),{method:'POST',body:new Blob(c)});if(!q.ok)throw Error('write '+t.p)}}}
 async queryPermission(){return'granted'}async requestPermission(){return'granted'}}
class DH{constructor(r,p,n){this.kind='directory';this.r=r;this.p=p;this.name=n||p.split('/').pop()||r;}
 async getDirectoryHandle(n,o){const p=J(this.p,n);if(!(o&&o.create)&&await(await fetch(U('st',this.r,p))).text()!=='d')throw NF();return new DH(this.r,p)}
 async getFileHandle(n,o){const p=J(this.p,n);if(!(o&&o.create)&&await(await fetch(U('st',this.r,p))).text()!=='f')throw NF();return new FH(this.r,p)}
 async*entries(){const q=await fetch(U('ls',this.r,this.p));if(!q.ok)return;for(const[n,k]of Object.entries(await q.json()))yield[n,k==='d'?new DH(this.r,J(this.p,n)):new FH(this.r,J(this.p,n))]}
 async*values(){for await(const[,h]of this.entries())yield h}async*keys(){for await(const[n]of this.entries())yield n}[Symbol.asyncIterator](){return this.entries()}
 async queryPermission(){return'granted'}async requestPermission(){return'granted'}async removeEntry(){}async isSameEntry(o){return o.r===this.r&&o.p===this.p}}
window.__DH=DH;window.U=U;'''
async def main():
    ops=json.load(open(opsf))
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--js-flags=--max-old-space-size=6000'])
        pg=await b.new_page(viewport={'width':1500,'height':950});errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)[:300]));pg.on('dialog',lambda d:asyncio.ensure_future(d.accept()))
        await pg.add_init_script(JS);await pg.goto(f'http://127.0.0.1:{srv.server_port}/');await pg.wait_for_timeout(500)
        print('open',await pg.evaluate('''async()=>{const E=window.__swEditor;await E.openRomHandle(new __DH('rom','','rom'));await E.useMod(new __DH('mod','','izu'));return document.getElementById('status').textContent.slice(0,200)}'''))
        bad=0
        for i,o in enumerate(ops):
            if o['op']=='shot':
                await pg.wait_for_timeout(300);await pg.screenshot(path=f"{png}_{o['name']}.png");continue
            fn=o['op'];a={k:v for k,v in o.items() if k not in('op','opt','note')}
            r=await pg.evaluate('''async([f,a])=>{const E=window.__swEditor;try{if(f==='js')return {ok:await (new (Object.getPrototypeOf(async()=>{}).constructor)('E','THREE',a.code))(E,E.THREE)};return {ok:await E.llmOps[f](a,{writeBlob:async(d,n,b)=>{await fetch(U('w','shot',n),{method:'POST',body:b})}})}}catch(e){return {err:String(e.message||e).slice(0,600)+(a.trace?e.stack:''),st:document.getElementById('status').textContent.slice(0,300)}}}''',[fn,a])
            t=json.dumps(r,ensure_ascii=False);print(i,fn,o.get('note',''),t if len(t)<int(o.get('max',700)) else t[:int(o.get('max',700))]+'…',flush=True)
            if 'err' in r and not o.get('opt'): bad=1;break
        print('errors',errs[:6],'STOP' if bad else 'DONE');await b.close();sys.exit(bad)
asyncio.run(main())
