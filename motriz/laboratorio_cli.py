"""Opt-in launch on a chosen dedicated profile, not normal MOTRIZ startup."""
import argparse,json
from pathlib import Path
from http.server import ThreadingHTTPServer
from .servico import Fabrica
from .laboratorio import Laboratorio,criar_laboratorio
def create(root,manifest,receipts):
    root=Path(root).resolve()
    # Refuse profiles that don't explicitly declare no external program roots.
    cfg=root/"dados"/"config.json"
    conf=json.loads(cfg.read_text(encoding="utf-8"))
    if conf.get("raizes_publicas")!=[] or conf.get("raizes")!=[] or conf.get("laboratorio_isolado") is not True:
        raise ValueError("dedicated isolated profile required")
    programas=Path(conf.get("raiz_programas","")).resolve()
    if not programas.is_relative_to(root) or not programas.is_dir() or any(programas.iterdir()):raise ValueError("empty program root inside dedicated profile required")
    lab=Laboratorio(root/"laboratorio.sqlite",receipts,manifest)
    fab=Fabrica(str(root))
    return fab,lab,ThreadingHTTPServer(("127.0.0.1",0),criar_laboratorio(fab,lab))
def main():
    p=argparse.ArgumentParser();p.add_argument("--profile",required=True);p.add_argument("--manifest",required=True);p.add_argument("--receipts",required=True);a=p.parse_args()
    fab,lab,s=create(a.profile,json.loads(Path(a.manifest).read_text(encoding="utf-8")),a.receipts)
    lab.verify()
    print("http://127.0.0.1:%d/laboratorio.html"%s.server_port,flush=True)
    try:s.serve_forever()
    finally:s.server_close()
if __name__=="__main__":main()