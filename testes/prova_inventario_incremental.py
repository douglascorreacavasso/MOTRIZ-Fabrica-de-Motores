"""Run against two disposable pinned checkouts (test modifies then restores one)."""
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
import hashlib,json,shutil,sys,tempfile,time,urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from motriz.servico import Fabrica
from motriz.servidor import criar
SEED=Path(__file__).resolve().parents[1]/"dados"/"base_aprendida.json"
REPOS={"NexSQL":"1157f24d1a9b94b33dd9535d2e6086a39079ab7a","-Arquiteto-Infinity":"708d6abf2fdf9e40744c70a193221498e617c295"}
LEGACY=["motores","versoes","nos","arestas","programas","consumo","provas","treinos"]

def main(repos):
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(max_workers=1) as pool:
        folder=Path(tmp); (folder/"dados").mkdir()
        shutil.copy2(SEED,folder/"dados"/"base_aprendida.json")
        det="motores/nexsqldetectar/0.1.1"
        shutil.copytree(SEED.parents[1]/det,folder/det)
        detector=Path("ferramentas_instalador/detectar.py")
        old_bytes=(folder/det/"fonte"/detector.name).read_bytes()
        new_bytes=(repos/"NexSQL"/detector).read_bytes()
        assert old_bytes!=new_bytes
        fab=Fabrica(str(folder),str(repos))
        before={t:fab.b.q("SELECT * FROM "+t) for t in LEGACY}
        def counts():return {t:fab.b.q("SELECT COUNT(*) AS n FROM "+t)[0]["n"] for t in ("inventario_inc_conteudo","inventario_inc_atual","inventario_inc_vistas")}
        srv=ThreadingHTTPServer(("127.0.0.1",0),criar(fab))
        pool.submit(srv.serve_forever)
        def api(route,p=None):
            req=urllib.request.Request("http://127.0.0.1:"+str(srv.server_port)+"/api/"+route,
                None if p is None else json.dumps(p).encode(),{"Content-Type":"application/json"})
            return json.load(urllib.request.urlopen(req,timeout=10))
        def job(name):
            j=api("varrer_incremental",{"programa":name})["trabalho"]
            end=time.monotonic()+70
            while time.monotonic()<end:
                out=api("trabalho/"+j)
                if out.get("estado")!="rodando":return out
                time.sleep(.03)
            raise AssertionError("timeout")
        def scan(name):
            out=job(name);assert out["estado"]=="pronto",out
            return out["resultado"]
        rows={}
        try:
            for n,rev in REPOS.items():
                first=scan(n); snap=counts(); repeat=scan(n)
                assert first["revisao"]==rev and first["vistos"]>0 and first["reanalisados"]==first["vistos"],first
                assert repeat["reanalisados"]==0 and repeat["reusados"]==first["vistos"] and counts()==snap,repeat
                rows[n]={"primeira":first,"repetida":repeat}
            assert rows["NexSQL"]["primeira"]["estados"].get("provado",0)==0
            filepath=repos/"NexSQL"/"APP"/"grafo_relacional.py"
            original=filepath.read_bytes()
            try:
                filepath.write_bytes(original+b"\nraise RuntimeError('fixture must never execute')\n")
                changed=scan("NexSQL");assert changed["reanalisados"]==1 and changed["alterados"]==["APP/grafo_relacional.py"],changed
                assert changed["locais"]>=1
                filepath.unlink()
                removed=scan("NexSQL");assert removed["ausentes_ou_inelegiveis"]==["APP/grafo_relacional.py"],removed
            finally: filepath.write_bytes(original)
            restored=scan("NexSQL")
            assert restored["reanalisados"]==0 and restored["alterados"]==["APP/grafo_relacional.py"],restored
            assert len(fab.b.q("SELECT * FROM inventario_inc_vistas WHERE arquivo='APP/grafo_relacional.py'"))==3
            assert job("../NexSQL")["estado"]=="erro"
            assert before=={t:fab.b.q("SELECT * FROM "+t) for t in LEGACY}
            return dict(baseline_seed_sha256=hashlib.sha256(SEED.read_bytes()).hexdigest(),
                        legado_inalterado={t:len(v) for t,v in before.items()},
                        repos=rows,alterada=changed,ausente=removed,restaurada=restored,fora_da_raiz_rejeitado=True,prova_historica_divergente_nao_transferida=True,
                        sem_execucao_da_fonte=True,escopo="Linux, dois snapshots parciais de fontes reais; Windows não acessado")
        finally: srv.shutdown();srv.server_close()
if __name__=="__main__":print(json.dumps(main(Path(sys.argv[1]).resolve()),ensure_ascii=False,indent=2))
