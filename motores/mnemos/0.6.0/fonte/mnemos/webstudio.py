"""Offline loopback Studio, with session token for all writes."""
import argparse, json, secrets, webbrowser, importlib.util, uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from .validated import ValidatedEngine as ContinuousEngine
from .demo import seed
from .core import identifier
WEB=Path(__file__).parent/'web'

def server(engine,port=0):
    token=secrets.token_urlsafe(24)
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,body,kind='application/json'):
            if not isinstance(body,bytes): body=json.dumps(body,ensure_ascii=False).encode()
            self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)
        def valid_host(self): return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
        def do_GET(self):
            if not self.valid_host(): return self.send(403,{'error':'Host inválido'})
            p=urlsplit(self.path).path
            if p=='/api/session': return self.send(200,{'token':token})
            files={'/':('studio.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css'),'/app.js':('app.js','application/javascript'),'/icon.svg':('icon.svg','image/svg+xml'),'/flow.svg':('flow.svg','image/svg+xml')}
            if p not in files: return self.send(404,{'error':'Não encontrado'})
            file,kind=files[p]; self.send(200,(WEB/file).read_bytes(),kind)
        def do_POST(self):
            if not self.valid_host() or self.headers.get('X-Mnemos-Session')!=token or self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}'): return self.send(403,{'error':'Sessão inválida'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=2_000_000: raise ValueError('Limite de 2 MB por solicitação')
                d=json.loads(self.rfile.read(size)); a=d['action']; scope=tuple(identifier(d.get(k,v)) for k,v in [('project','DEMO'),('task','binary'),('schema','numeric-v1')]); project,task,schema=scope
                if a=='state':
                    s=engine.stats(); s['history']=[{**r,'metrics':json.loads(r['metrics'])} for r in s['history'] if (r['project'],r['task'],r['schema_id'])==scope]; s['drift']=engine.drift(*scope)
                    with engine.db() as c:
                        s['active_version']=None; active=engine._active(c,scope)
                        if active: s['active_version']=active['id']
                        s['events_scope']=[dict(r) for r in c.execute('SELECT split,count(*) AS count FROM events WHERE project=? AND task=? AND schema_id=? GROUP BY split',scope)]
                        s['samples']=[dict(r) for r in c.execute('SELECT id,split,x,y,share,source FROM events WHERE project=? AND task=? AND schema_id=? ORDER BY rowid DESC LIMIT 12',scope)]
                        s['grants']=[dict(r) for r in c.execute('SELECT * FROM grants WHERE src=? AND task=? AND schema_id=?',scope)]
                    s['passport']=engine.passport(*scope)
                    s['backends']={'sgd-reference':True,'river':bool(importlib.util.find_spec('river')),'sklearn-online':bool(importlib.util.find_spec('sklearn'))}; result=s
                elif a=='demo':
                    if scope!=('DEMO','binary','numeric-v1'): raise ValueError('Demonstração restrita ao escopo DEMO')
                    result=seed(engine)
                elif a=='train': result=engine.train(*scope,d['backend'])
                elif a=='recall': result=engine.recall(*scope,d['x'])
                elif a=='recall_normalized': result=engine.recall_normalized(*scope,d['x'],d.get('limit',5))
                elif a=='quarantine_stage': result=engine.stage(*scope,d['x'],d['y'],d['id'],d['reason'])
                elif a=='quarantine_review': result=engine.review(*scope,d['id'],d['approve'],d['note'])
                elif a=='quarantine_list': result=engine.quarantine_list(*scope,d.get('state','pending'),d.get('limit',100))
                elif a=='predict': result=engine.predict(*scope,d['x'])
                elif a=='observe': result=engine.observe(*scope,d['x'],d['y'],uuid.uuid4().hex)
                elif a=='grant': result=engine.grant(project,d['destination'],task,schema,d['allow'])
                elif a=='transfer_validate': result=engine.validate_transfer(project,d['destination'],task,schema,d.get('backend','sgd-reference'),d.get('commit',False))
                elif a=='transfer': result={'transferidos':engine.transfer(project,d['destination'],task,schema)}
                elif a=='rollback': engine.rollback(*scope,d['version']); result={'restaurado':d['version']}
                elif a=='backup': result={'backup':engine.backup(engine.path.parent/'backups'/f'{uuid.uuid4().hex}.sqlite')}
                elif a=='passport': result=engine.register_passport(*scope,d['contract'])
                elif a=='replay': result=engine.replay_lab(*scope,d['backend'],d['size'])
                elif a=='adwin': result=engine.adwin_report(*scope)
                elif a=='import': result=engine.import_batch(*scope,d['rows'])
                else: raise ValueError('Ação desconhecida')
                self.send(200,{'result':result})
            except Exception as e: self.send(400,{'error':str(e)})
        def log_message(self,*args): pass
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

def launch(engine,port=0,open_browser=True):
    s=server(engine,port); url=f'http://127.0.0.1:{s.server_port}/'; print(url,flush=True)
    if open_browser: webbrowser.open(url)
    try: s.serve_forever()
    finally: s.server_close()

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--port',type=int,default=0); p.add_argument('--no-browser',action='store_true'); a=p.parse_args(); launch(ContinuousEngine(a.db),a.port,not a.no_browser)
