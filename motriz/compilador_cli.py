"""Opt-in compiler launch using native isolated Lab profile requirements."""
import argparse,json
from pathlib import Path
from http.server import ThreadingHTTPServer
from .laboratorio_cli import create
from .compilador import Compilador,criar_compilador
def setup(profile,manifest,receipts,training):
    fab,lab,s=create(profile,manifest,receipts);s.server_close();lab.verify()
    compiler=Compilador(lab,training)
    return fab,lab,compiler,ThreadingHTTPServer(("127.0.0.1",0),criar_compilador(fab,lab,compiler))
def main():
    p=argparse.ArgumentParser();p.add_argument("--profile",required=True);p.add_argument("--manifest",required=True);p.add_argument("--receipts",required=True);p.add_argument("--training",required=True);a=p.parse_args()
    def load(p):return json.loads(Path(p).read_text(encoding="utf-8"))
    fab,lab,c,s=setup(a.profile,load(a.manifest),a.receipts,load(a.training))
    print("http://127.0.0.1:%d/compilador.html"%s.server_port,flush=True)
    try:s.serve_forever()
    finally:s.server_close()
if __name__=="__main__":main()