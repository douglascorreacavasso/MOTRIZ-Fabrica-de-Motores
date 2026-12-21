from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from dataclasses import asdict
import argparse, json, mimetypes, os, webbrowser, tempfile, threading, time
from praxis.core import SCENES, plan_task, verify, fk, PlanError, valid
from praxis.memory import Memory
from praxis.physics3d import SCENES3, simulate
from praxis.grasp import Grip, simulate_grip
from praxis.skills3d import Skills3D
from praxis.planner3d import search
from praxis.hand import simulate_hand
from praxis.parallel import batch
from multiprocessing import freeze_support
from dataclasses import replace
import importlib.util
ROOT=Path(__file__).resolve().parent
BATCH_LOCK=threading.BoundedSemaphore(1)
parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8765);parser.add_argument('--no-browser',action='store_true');parser.add_argument('--data',default=str(Path(os.getenv('LOCALAPPDATA',str(Path.home()/'.local/share')))/'PRAXIS'/'episodes.sqlite3'))
if __name__ != '__mp_main__':
    args=parser.parse_args(); memory=Memory(args.data); skills=Skills3D(args.data)
def payload(s,p):
    return {'scene':asdict(s),'frames':[{'q':q,'points':fk(q,s.lengths),'phase':phase} for q,phase in p.frames()], 'length':round(p.length(),4),'strategy':p.strategy,'verified':verify(p,s),'seed':p.seed}
class Handler(BaseHTTPRequestHandler):
    def send(self,body,typ='application/json',code=200):
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
    def js(self,x,code=200):self.send(json.dumps(x,ensure_ascii=False).encode(), 'application/json; charset=utf-8',code)
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{args.port}',f'localhost:{args.port}'):
            return self.js({'error':'Host recusado'},403)
        path=urlparse(self.path).path
        if path=='/api/physics/scenes': return self.js({n:asdict(s) for n,s in SCENES3.items()})
        if path=='/api/physics/status': return self.js({'mujoco_installed':importlib.util.find_spec('mujoco') is not None,'active':'PRÁXIS 3D experimental','hardware':False})
        if path=='/api/memory': return self.js(memory.summary())
        if path=='/api/export':
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'episodes.json';memory.export(f);return self.send(f.read_bytes())
        if path=='/api/scenes':return self.js({n:asdict(s) for n,s in SCENES.items()})
        f={'/':ROOT/'ui/index.html','/physics':ROOT/'ui/physics.html','/hand':ROOT/'ui/hand.html','/hand.js':ROOT/'ui/hand.js','/physics.js':ROOT/'ui/physics.js','/physics.css':ROOT/'ui/physics.css','/app.js':ROOT/'ui/app.js','/style.css':ROOT/'ui/style.css','/icon.png':ROOT/'assets/praxis.png'}.get(path)
        if not f:return self.js({'error':'Rota inexistente'},404)
        if path=='/icon.png' and not f.exists(): f=ROOT/'assets/praxis.svg'
        return self.send(f.read_bytes(),mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
    def do_POST(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{args.port}',f'localhost:{args.port}'):
            return self.js({'error':'Host recusado'},403)
        if self.headers.get('Origin') not in (None,f'http://127.0.0.1:{args.port}',f'http://localhost:{args.port}'):
            return self.js({'error':'Origem recusada'},403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<10000: raise ValueError('Tamanho da requisição inválido')
            x=json.loads(self.rfile.read(n))
            if not isinstance(x,dict): raise ValueError('Objeto JSON esperado')
            if self.path=='/api/hand':
                return self.js(simulate_hand(x.get('mode','power'),**{k:float(x[k]) for k in ('radius','mass','friction','pressure_limit') if k in x}))
            if self.path=='/api/parallel':
                count=int(x.get('count',8)); workers=int(x.get('workers',4))
                if not 1<=count<=32: raise ValueError('1–32 cenas na interface')
                base=SCENES3[x['scene']]; scenes=[replace(base,mass=base.mass) for _ in range(count)]
                if not BATCH_LOCK.acquire(blocking=False): return self.js({'error':'Lote já em execução'},409)
                try:
                    a=batch(scenes,workers,False); b=batch(scenes,workers,True)
                    return self.js({'serial':a,'parallel':b,'speedup':a['seconds']/b['seconds']})
                finally: BATCH_LOCK.release()
            if self.path in ('/api/physics/warm','/api/physics/plan','/api/physics/learn','/api/physics/demo','/api/physics/recall'):
                s=SCENES3[x['scene']]; changes={k:float(x[k]) for k in ('mass','friction','normal','height') if k in x}; s=replace(s,**changes)
                if self.path.endswith('/warm'): return self.js(skills.warm_plan(s,int(x.get('budget',7))))
                if self.path.endswith('/demo'): return self.js(skills.demonstrate(s,x['waypoints']))
                if self.path.endswith('/recall'): return self.js(skills.recall(s))
                budget=int(x.get('budget',7))
                return self.js(skills.learn(s,budget) if self.path.endswith('/learn') else search(s,budget=budget))
            if self.path=='/api/physics/grip':
                s=SCENES3[x['scene']]; changes={k:float(x[k]) for k in ('mass','height') if k in x}
                grip=Grip(**{k:float(v) for k,v in x.get('grip',{}).items()});return self.js(simulate_grip(replace(s,**changes),grip))
            if self.path=='/api/physics/run':
                s=SCENES3[x['scene']]; changes={k:float(x[k]) for k in ('mass','friction','normal','height') if k in x};return self.js(simulate(replace(s,**changes)))
            s=SCENES[x['scene']];seed=int(x.get('seed',42))
            if not 0<=seed<=1000000: raise ValueError('Semente fora dos limites')
            if self.path=='/api/batch':
                results=[]
                for i in range(min(8,max(1,int(x.get('count',4))))):
                    try:
                        p=plan_task(s,seed+i);results.append({'seed':seed+i,'verified':verify(p,s),'length':round(p.length(),4)})
                    except PlanError as e:results.append({'seed':seed+i,'verified':False,'error':str(e)})
                return self.js(results)
            if self.path=='/api/pose':
                q=tuple(map(float,x['q']))
                from math import isfinite
                if len(q)!=2 or not all(isfinite(v) for v in q): raise ValueError('Pose inválida')
                return self.js({'points':fk(q,s.lengths),'valid':valid(q,s)})
            if self.path=='/api/recover':
                p=memory.best(s)
                if p is None:raise ValueError('Nenhuma experiência validada nesta cena.')
            elif self.path in ('/api/plan','/api/record'):
                p=plan_task(s,seed)
                if self.path=='/api/record':memory.record(s,p)
            else:return self.js({'error':'Rota inexistente'},404)
            return self.js(payload(s,p))
        except (ValueError,KeyError,TypeError,AssertionError,OverflowError) as e:return self.js({'error':str(e) or 'Dados inválidos'},400)
if __name__=='__main__':
    freeze_support()
    url=f'http://127.0.0.1:{args.port}/';print('PRÁXIS local:',url,flush=True)
    if not args.no_browser:threading.Timer(.6,lambda:webbrowser.open(url)).start()
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
