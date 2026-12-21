"""Desktop Windows entry point; requires pywebview and WebView2 runtime."""
import argparse, threading, sys
from pathlib import Path
from http.server import ThreadingHTTPServer
from app import handler, ROOT, main as browser_main
from temis.service import store_path
from temis.storage import migrate
from temis.monitor import worker

def main():
    if '--no-browser' in sys.argv or '--restore' in sys.argv:
        return browser_main()
    import webview
    p=argparse.ArgumentParser();p.add_argument('--db',type=Path,default=store_path());a=p.parse_args();migrate(a.db)
    stop=threading.Event()
    with ThreadingHTTPServer(('127.0.0.1',0),handler(a.db)) as server:
        th=threading.Thread(target=server.serve_forever,daemon=True);th.start();mon=threading.Thread(target=worker,args=(a.db,stop),daemon=True);mon.start()
        try:
            webview.create_window('TÊMIS — Avaliação de Riscos',f'http://127.0.0.1:{server.server_port}',width=1440,height=900,min_size=(900,650))
            webview.start(gui='edgechromium',debug=False,private_mode=True,icon=str(ROOT/'assets/temis.ico'))
        finally: stop.set();server.shutdown();th.join();mon.join(10)
if __name__=='__main__':main()
