"""Laboratory-only MOTRIZ entry point. Separate cloned profiles; no motor execution."""
import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit, parse_qs
from . import inventario_incremental as inc, prioridade_neural as nn
from .servidor import criar
from .servico import Fabrica
from .banco import Banco

VERSION="0.4.0-lab.neural.1"
ROOT=Path(__file__).resolve().parent.parent
NATIVE=("motores","versoes","provas","treinos","nos","arestas","programas","consumo","retorno","diario")
READ={"/","/index.html","/app.js","/app.css","/icone.png","/icone.ico","/icone.svg",
      "/api/motores","/api/grafo","/api/design","/api/conexoes","/api/trabalhos","/api/retornos"}

def config():
    return json.loads((ROOT/"laboratorio.json").read_text(encoding="utf-8"))

def counts(db):
    return {t:db.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for t in NATIVE}

def abrir(perfil):
    p=ROOT/"perfis"/perfil
    if p.resolve()!=p or not (p/"dados"/"motriz.db").is_file() or (p/"dados"/"motriz.db").is_symlink():
        raise ValueError("Perfil de laboratorio ausente.")
    # The production constructor auto-registers factory records. Laboratory profiles must not merge.
    marker=json.loads((p/"perfil-laboratorio.json").read_text(encoding="utf-8"))
    if marker.get("copia_restaurada") is not True or marker.get("perfil")!=perfil:
        raise ValueError("Laboratorio exige perfil restaurado explicito; sem cadastro automatico.")
    f=Fabrica.__new__(Fabrica)
    f.raiz=str(p);f.dir_motores=str(p/"motores");f.dir_locais=str(p/"motores_locais");f.dir_dados=str(p/"dados")
    f.b=Banco(str(p/"dados"/"motriz.db"))
    if counts(f.b.con)!=marker.get("contagens_origem"):
        f.b.con.close()
        raise ValueError("Perfil de laboratorio divergiu do backup original.")
    f.cfg={"raiz_programas":config()["raiz_de_fontes"]}
    f.trabalhos={};f._sem=threading.Semaphore(1)
    f.cfg_arq=str(p/"dados"/"config.json")
    def protect(action,name,*args):
        if action in {sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE,sqlite3.SQLITE_DROP_TABLE,sqlite3.SQLITE_ALTER_TABLE} and (name in NATIVE or (action==sqlite3.SQLITE_ALTER_TABLE and args and args[0] in NATIVE)):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    f.b.con.set_authorizer(protect)
    return f

def estado(f,perfil):
    return {"versao":VERSION,"perfil":perfil,"nativo":counts(f.b.con),"executa_motores":False,
            "neural_sombra":True,"original_intocado":True}

def varrer_escopo(f,projeto):
    allowed=config()["escopo"]
    entry=allowed.get(projeto)
    if not entry:raise ValueError("Projeto fora do escopo do laboratorio.")
    scope=frozenset(entry["arquivos"])
    original,legacy=inc._elegivel,inc._status_legado
    def scoped_legacy(db,name):
        v,p=legacy(db,name)
        selected=[]
        for r in v:
            try: c=json.loads(r["contrato"])
            except (TypeError,ValueError):continue
            if not isinstance(c,dict) or str(c.get("arquivo_original","")).replace(chr(92),"/") not in scope:continue
            if str(r["pasta"] or "").startswith("motores/"):selected.append(r)
        return selected,p
    try:
        inc._elegivel=lambda n:n in scope and original(n)
        inc._status_legado=scoped_legacy
        return inc.varrer(f,entry["diretorio"])
    finally:
        inc._elegivel,inc._status_legado=original,legacy

def cognitive_status(perfil):
    path=ROOT/"perfis"/perfil/"dados"/"cognitive-r2.sqlite"
    if not path.is_file() or path.is_symlink():
        return {"estado":"sem_candidato","promovido":False,"executa_motores":False}
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
        summary={k:db.execute("SELECT count(*) FROM "+k).fetchone()[0] for k in ("ledger","nodes","edges","preflight","queue")}
        updates=db.execute("SELECT updates FROM model WHERE id=1").fetchone()
        return {**summary,"updates":updates[0] if updates else 0,"executa_motores":False,"promovido":False}

def cognitive_pulse(perfil,limit,refresh=False):
    from .cognitive import Cognitive
    p=ROOT/"perfis"/perfil; scope=p/"cognitive-scope.json"
    if not scope.is_file() or scope.is_symlink():raise ValueError("Escopo explicito revisado necessario.")
    with sqlite3.connect((p/"dados"/"motriz.db").resolve().as_uri()+"?mode=ro",uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        c=Cognitive(db,scope,p/"dados"/"cognitive-r2.sqlite")
        try:
            if refresh or c.status()["queue"]==0:
                for k in c.scope:c.enqueue(c.request(k))
            results=c.pulse(limit)
            return {"results":results,"status":c.status(),"executa_motores":False}
        finally:c.close()

def serve(f,perfil,porta):
    Native=criar(f)
    class Handler(Native):
        def valid(self):
            expected="127.0.0.1:"+str(self.server.server_port)
            return self.headers.get("Host")==expected and self.headers.get("Origin","http://"+expected)=="http://"+expected
        def do_POST(self):
            return self._env({"erro":"Laboratorio somente consulta; use CLI para indexar escopo"},405)
        def do_GET(self):
            if not self.valid():return self._env({"erro":"Origem local invalida"},403)
            u=urlsplit(self.path);p=u.path
            if p=="/api/lab/status":
                return self._env(estado(f,perfil))
            if p=="/api/lab/neural":
                if parse_qs(u.query).get("experimental")!=["1"]:
                    return self._env({"erro":"Neural somente sob opt-in"},400)
                return self._env(nn.avaliar(nn.extrair(f.b.con)))
            if p=="/api/lab/cognitive":
                if parse_qs(u.query).get("experimental")!=["1"]:
                    return self._env({"erro":"Candidato somente sob opt-in"},400)
                return self._env(cognitive_status(perfil))
            if p=="/api/lab/godot":
                return self._env(config().get("godot",{"componentes":0,"motores_executaveis":0}))
            if p not in READ:return self._env({"erro":"Rota fora do laboratorio de leitura"},404)
            return super().do_GET()
    return ThreadingHTTPServer(("127.0.0.1",porta),Handler)

def teste(f,perfil):
    before=counts(f.b.con)
    with serve(f,perfil,0) as srv:
        th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
        base=f"http://127.0.0.1:{srv.server_port}"
        def get(path):
            with urlopen(base+path,timeout=15) as r:return json.load(r)
        try:
            with urlopen(base+"/",timeout=10) as r:assert b"MOTRIZ" in r.read()
            motors=get("/api/motores")
            graph=get("/api/grafo")
            s=get("/api/lab/status")
            n=get("/api/lab/neural?experimental=1")
            g=get("/api/lab/godot")
            assert len(motors)==before["motores"] and graph["total_nos"]==before["nos"] and graph["total_arestas"]==before["arestas"]
            assert counts(f.b.con)==before and not s["executa_motores"] and not n["promovido"]
            assert g.get("motores_executaveis")==0
            for req,wanted in [(Request(base+"/api/extrair_todos",data=b"{}"),405),
                               (Request(base+"/api/lab/status",headers={"Host":"externo.invalid"}),403),
                               (Request(base+"/api/lab/neural"),400)]:
                try:urlopen(req,timeout=10)
                except HTTPError as e:assert e.code==wanted
                else:raise AssertionError("Controle HTTP foi contornado")
            return {"api_real":True,"contagens":before,"neural":n["estado"],"atualizacoes":n["atualizacoes"],
                    "catalogo_com_arquivo_adaptador":sum(bool(x.get("executavel")) for x in motors),"execucoes":0,
                    "regra_nativa":True,"perfil":perfil,"godot_componentes":g.get("componentes",0)}
        finally:srv.shutdown();th.join(timeout=5)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--perfil",choices=("checkout","instalado"),default="checkout")
    p.add_argument("--modo",choices=("status","neural","varrer","servidor","testar","cognitive"),default="status")
    p.add_argument("--projeto")
    p.add_argument("--porta",type=int,default=8876)
    p.add_argument("--experimental",action="store_true")
    p.add_argument("--limit",type=int,default=8)
    p.add_argument("--refresh",action="store_true",help="Reobserva apenas recibos do escopo; não roda motores.")
    a=p.parse_args()
    f=abrir(a.perfil)
    try:
        if a.modo=="servidor":
            with serve(f,a.perfil,a.porta) as s:
                print("MOTRIZ Laboratorio "+VERSION+"; http://127.0.0.1:"+str(s.server_port)+"/",flush=True)
                s.serve_forever()
            return
        if a.modo=="testar":data=teste(f,a.perfil)
        elif a.modo=="neural":data=nn.avaliar(nn.extrair(f.b.con))
        elif a.modo=="cognitive":
            if not a.experimental:p.error("Candidato cognitive requer --experimental")
            data=cognitive_pulse(a.perfil,a.limit,a.refresh)
        elif a.modo=="varrer":data=varrer_escopo(f,a.projeto)
        else:data=estado(f,a.perfil)
        print(json.dumps(data,ensure_ascii=True,sort_keys=True))
    finally:f.b.con.close()
if __name__=="__main__":main()
