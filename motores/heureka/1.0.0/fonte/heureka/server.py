"""Servidor local de desktop; não escuta rede externa nem aceita origens remotas."""
import argparse
import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from multiprocessing import freeze_support
from .workspace import Workspace, SUPPORTED, NAMES
from .updater import UpdateManager
from .version import VERSION

ROOT=Path(__file__).parent/'ui'
ASSETS={'/':'index.html','/backend.js':'backend.js','/assets/icone.svg':'assets/icone.svg','/assets/icone.ico':'assets/icone.ico','/assets/icone.png':'assets/icone.png'}

def make_server(port=0,db='heureka.sqlite'):
    ws=Workspace(db);updates=UpdateManager(db);token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,body,mime='application/json; charset=utf-8'):
            self.send_response(status);self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY')
            self.end_headers();self.wfile.write(body)
        def out(self,status,value):
            self.send(status,json.dumps(value,ensure_ascii=False,allow_nan=False).encode())
        def trusted(self):
            expected=f'127.0.0.1:{self.server.server_port}'
            return self.headers.get('Host')==expected and self.headers.get('Origin',f'http://{expected}')==f'http://{expected}'
        def do_GET(self):
            if not self.trusted():return self.out(403,{'error':'Origem inválida'})
            path=urlparse(self.path).path
            if path in ASSETS:
                file=ROOT/ASSETS[path];raw=file.read_bytes()
                if path=='/':raw=raw.replace(b'__HEUREKA_TOKEN__',token.encode())
                return self.send(200,raw,{'/':'text/html; charset=utf-8','/backend.js':'text/javascript; charset=utf-8','/assets/icone.svg':'image/svg+xml','/assets/icone.ico':'image/x-icon','/assets/icone.png':'image/png'}[path])
            if self.headers.get('X-Heureka-Token')!=token:return self.out(403,{'error':'Token inválido'})
            if path=='/api/status':return self.out(200,{'supported':sorted(SUPPORTED),'names':NAMES,'version':VERSION})
            if path=='/api/update/status':return self.out(200,updates.status())
            if path=='/api/history':return self.out(200,ws.inventory())
            if path.startswith('/api/evidence/'):
                try:return self.out(200,ws.get(path.split('/')[-1]))
                except ValueError:return self.out(404,{'error':'Evidência inexistente'})
            self.out(404,{'error':'Rota inexistente'})
        def do_POST(self):
            if not self.trusted() or self.headers.get('X-Heureka-Token')!=token:return self.out(403,{'error':'Origem/token inválido'})
            if self.path not in {'/api/run','/api/update/check','/api/update/configure','/api/update/stage'}:return self.out(404,{'error':'Rota inexistente'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=8_000_000:raise ValueError('Tamanho de requisição inválido')
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict):raise ValueError('Contrato inválido')
                if self.path=='/api/update/check':return self.out(200,updates.check())
                if self.path=='/api/update/configure':return self.out(200,updates.configure(body['enabled']))
                if self.path=='/api/update/stage':return self.out(200,updates.stage(body['version']))
                result=ws.run(body['bench'],body['data'],body.get('mode','fallback'),body.get('note',''))
                self.out(200,result)
            except (ValueError,KeyError,TypeError,OverflowError,OSError,RuntimeError) as e:self.out(400,{'error':str(e)[:1000]})
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

def main():
    freeze_support()
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=0);p.add_argument('--db',default='heureka.sqlite');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    with make_server(a.port,a.db) as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print(url,flush=True)
        if not a.no_browser:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass

if __name__=='__main__':main()
