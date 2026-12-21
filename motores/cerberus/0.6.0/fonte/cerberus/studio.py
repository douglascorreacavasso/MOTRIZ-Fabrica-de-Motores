"""Local-only UI. Does not execute target code or contact remote services."""
import argparse, json, os, secrets, threading, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from .core import Store, audit, snapshot, load, stress, dump
from ui.banks import BANKS
from .validators import validate, VALIDATORS
ROOT=Path(__file__).resolve().parents[1]

def serve(home, port=0, open_browser=True):
    store=Store(home); plans_path=Path(home)/'studio-plans-v05.json'; legacy_plans=Path(home)/'studio-plans-v03.json'; older_plans=Path(home)/'studio-plans.json'; token=secrets.token_urlsafe(32); lock=threading.Lock()
    # Keep previous plan file intact. Migrate only banks whose field definitions did not change.
    if not plans_path.exists() and (legacy_plans.exists() or older_plans.exists()):
        old=load(legacy_plans if legacy_plans.exists() else older_plans)
        changed={'10','17','18','20'}
        if not legacy_plans.exists(): changed.update({'7','8','9','11','12','13','16','23'})
        dump(plans_path,{k:v for k,v in old.items() if k not in changed})
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self, status, data, mime='application/json; charset=utf-8'):
            if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"); self.end_headers(); self.wfile.write(data)
        def hostok(self): return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
        def auth(self): return self.hostok() and self.headers.get('X-Cerberus-Token')==token and self.headers.get('Origin',f'http://127.0.0.1:{self.server.server_port}')==f'http://127.0.0.1:{self.server.server_port}'
        def do_GET(self):
            if not self.hostok(): return self.send(403,{'error':'Host inválido'})
            path=urlsplit(self.path).path
            files={'/':('ui/index.html','text/html; charset=utf-8'),'/style.css':('ui/style.css','text/css'),'/app.js':('ui/app.js','text/javascript'),'/icon.png':('assets/cerberus.png','image/png'),'/flow.svg':('ui/flow.svg','image/svg+xml')}
            if path in files:
                p,m=files[path]; return self.send(200,(ROOT/p).read_bytes(),m)
            if path=='/api/banks' and self.auth(): return self.send(200,BANKS)
            if path=='/api/plans' and self.auth():
                with lock: return self.send(200,load(plans_path) if plans_path.exists() else {})
            self.send(404,{'error':'Não encontrado'})
        def do_POST(self):
            if not self.auth(): return self.send(403,{'error':'Sessão local inválida'})
            if self.path!='/api/action': return self.send(404,{'error':'Não encontrado'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=65536: raise ValueError('Tamanho inválido')
                d=json.loads(self.rfile.read(n)); a=d['action']; v=d.get('values',[])
                with lock:
                    if a=='audit':
                        r=audit(v[0],load(v[1]) if len(v)>1 and v[1] else None,load(v[2]) if len(v)>2 and v[2] else None); r['report_path']=str(store.save(r))
                    elif a in VALIDATORS:
                        r=validate(a,v); r['report_path']=str(store.save(r))
                    elif a=='plan':
                        idx=int(d['bank'])
                        if not 0<=idx<len(BANKS): raise ValueError('Bancada inválida')
                        plans=load(plans_path) if plans_path.exists() else {}
                        r={'bancada':BANKS[idx][0],'status':'PLANEJADO / NÃO EXECUTADO','values':v}; plans[str(idx)]=r; dump(plans_path,plans)
                    elif a=='scan': r=snapshot(v[0]); r={'status':'INVENTÁRIO','snapshot':r,'count':len(r['files']),'issues':r['issues']}
                    elif a=='stress': r=stress(int(v[0] or 1000),int(v[1] or 42))
                    elif a=='history': r={'status':'HISTÓRICO','records':[dict(zip(('data','projeto','estado','relatório'),x)) for x in store.history() if not v or v[0].lower() in x[1].lower()]}
                    elif a=='defects': r={'status':'DEFEITOS','records':[dict(zip(('id','título','reprodução','estado'),x)) for x in store.defects() if not v or v[0].lower() in x[1].lower()]}
                    elif a=='defect': r={'status':'REGISTRADO','id':store.defect(v[0],v[1])}
                    else: raise ValueError('Ação não habilitada')
                self.send(200,r)
            except Exception as e: self.send(400,{'error':str(e)[:500]})
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{server.server_port}/#{token}'
    print(url,flush=True)
    if open_browser: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--home',default=str(Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'CERBERUS')); p.add_argument('--port',type=int,default=0); p.add_argument('--no-browser',action='store_true'); a=p.parse_args(); serve(a.home,a.port,not a.no_browser)
if __name__=='__main__': main()
