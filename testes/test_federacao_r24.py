"""Isolated Federation view + actual R24 native route, no real profile or user base."""
import hashlib,json,os,shutil,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from contextlib import contextmanager,closing
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from motriz.federacao_r24 import FederacaoQA,digest
from motriz.banco import Banco
from motriz.servidor import criar
from motriz.geracao_r24 import PINS

def record(slug="fixture-eco",n=1):
    return {"kind":"contract","slug":slug,"version":"0.1.0","contract_sha":digest(["synthetic-contract",n])}
def experience(n=1,score=70):
    return {"kind":"experience","domain":"synthetic-benign-software","event":digest(["synthetic-event",n]),"score":score,"passed":True,"proof_sha":digest(["synthetic-proof",n,score])}
@contextmanager
def profile():
    with tempfile.TemporaryDirectory(prefix="motriz-federacao-r24-") as d:
        f=FederacaoQA.create(Path(d).resolve());yield f
@contextmanager
def live_fixture(f):
    root=f.runtime;data=root/"dados";motors=root/"motores";data.mkdir();motors.mkdir()
    b=Banco(str(data/"motriz.db"))
    for sl,(ver,want) in PINS.items():
        orig=ROOT/"motores"/sl/ver;dst=motors/sl/ver;dst.mkdir(parents=True)
        for n in ("motor.py","motor.json"):shutil.copy2(orig/n,dst/n)
        assert hashlib.sha256((dst/"motor.py").read_bytes()).hexdigest()==want
        contract=json.loads((dst/"motor.json").read_text(encoding="utf-8-sig"))
        # Only two public technical parents, synthetic metadata; no inherited catalogue or learning files.
        b.x("INSERT INTO motores VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(sl,sl,"fixture","pure numerical fixture","fixture","[]",ver,None,"{}","ok",None,0,0))
        b.x("INSERT INTO versoes VALUES(?,?,?,?,?,?,?,?)",(sl,ver,"ativa",f"motores/{sl}/{ver}",json.dumps(contract),"{}","fixture",0))
    fab=SimpleNamespace(raiz=str(root),dir_dados=str(data),dir_motores=str(motors),b=b)
    srv=ThreadingHTTPServer(("127.0.0.1",0),criar(fab,federacao_qa=f));srv.daemon_threads=True
    w=threading.Thread(target=srv.serve_forever,daemon=True);w.start()
    base=f"http://127.0.0.1:{srv.server_port}"
    def request(path,body=None,headers=None,method=None):
        h={} if headers is None else headers.copy()
        data=None if body is None else json.dumps(body).encode()
        if body is not None:h.setdefault("Content-Type","application/json")
        try:
            with urlopen(Request(base+path,data=data,headers=h,method=method),timeout=75) as r:
                raw=r.read();return r.status,json.loads(raw) if "json" in r.headers.get("Content-Type","") else raw
        except HTTPError as e:
            with closing(e):
                raw=e.read();return e.code,json.loads(raw) if "json" in e.headers.get("Content-Type","") else raw
    try:yield request,base,b
    finally:srv.shutdown();srv.server_close();w.join(3);b.con.close()

class TestFusion(unittest.TestCase):
    def test_scope_and_marker(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):FederacaoQA.create(Path(d))
        with profile() as f:
            with self.assertRaises(ValueError):FederacaoQA(f.root,"a"*64)
            with self.assertRaises(ValueError):f.assert_runtime(SimpleNamespace(raiz=str(f.root.parent)))
            self.assertEqual(f.status()["mode"],"synthetic-only")
    def test_idempotent_provenance_conflict_restore(self):
        with profile() as f:
            a,b=record(),experience()
            self.assertEqual(f.import_fixture("runtime-fixture",[a,b]),{"new_records":2,"new_origins":2})
            self.assertEqual(f.import_fixture("legacy-fixture-a",[a,b]),{"new_records":0,"new_origins":2})
            self.assertEqual(f.import_fixture("legacy-fixture-a",[a,b]),{"new_records":0,"new_origins":0})
            self.assertEqual(f.import_fixture("legacy-fixture-b",[record(n=2),experience(score=90)]),{"new_records":2,"new_origins":2})
            self.assertEqual(f.status()["counts"],{"slugs":1,"contracts":2,"experiences":2,"conflicts":2})
            self.assertTrue(any(x[-1]==["legacy-fixture-a","runtime-fixture"] for x in f.catalog("fixture-eco")["source_candidates"]))
            f.choose("legacy-fixture-a")
            reopened=FederacaoQA(f.root,f.token)
            self.assertEqual(reopened.status()["current"],"legacy-fixture-a")
            self.assertEqual(reopened.rollback_selection()["current"],"runtime-fixture")
            self.assertEqual(reopened.backup_restore_fixture()["status"],"restored_fixture_identical")
            self.assertEqual(reopened.verify(reopened.db),reopened.verify(reopened.root/"restored-fixture.sqlite"))
            with self.assertRaises(ValueError):reopened.backup_restore_fixture()
            with self.assertRaises(ValueError):f.import_fixture("real-profile",[a])
            with self.assertRaises(ValueError):f.import_fixture("runtime-fixture",[{**b,"domain":"unknown"}])
            self.assertEqual(f.status()["counts"]["experiences"],2)
    def test_real_handler_whitelist_and_selection(self):
        with profile() as f:
            f.import_fixture("runtime-fixture",[record()])
            f.import_fixture("legacy-fixture-a",[record(n=2)])
            with live_fixture(f) as (req,base,b):
                self.assertEqual(req("/")[0],200)
                self.assertIn(b"Federa",req("/")[1])
                s=req("/api/federacao/status")[1];h={"Origin":base,"X-FEDERACAO-QA":s["qa_token"]}
                self.assertEqual(req("/api/federacao/catalog?slug=fixture-eco")[0],200)
                self.assertEqual(req("/api/federacao/catalog?slug=../etc")[0],400)
                self.assertEqual(req("/api/federacao/catalog?slug=fixture-eco&slug=other")[0],400)
                self.assertEqual(req("/api/federacao/status",headers={"Host":"evil.test"})[0],403)
                self.assertEqual(req("/api/cain/status")[0],403)
                c=req("/api/cain/status",headers=h)[1];h["X-CAIN-CSRF"]=c["token"]
                valid={"mode":"ruido","seed":4381,"confirmed":True}
                self.assertEqual(req("/api/ativar",{},h)[0],404)
                self.assertEqual(req("/api/cain/construir",{},h)[0],404)
                self.assertEqual(req("/api/federacao/select",{"source":"legacy-fixture-a"},headers={"Origin":base})[0],403)
                self.assertEqual(req("/api/federacao/select",{"source":"legacy-fixture-a"},h)[0],200)
                self.assertEqual(req("/api/cain/gerar-r24",valid,h)[0],403)
                self.assertEqual(req("/api/cain/status",headers=h)[0],403)
                self.assertEqual(req("/api/federacao/rollback",{},h)[1]["current"],"runtime-fixture")
                self.assertEqual(req("/api/cain/gerar-r24",{**valid,"confirmed":False},h)[0],400)
                self.assertEqual(req("/api/cain/gerar-r24",{**valid,"mode":"external"},h)[0],400)
                self.assertEqual(req("/api/cain/gerar-r24",valid,{**h,"X-CAIN-CSRF":"bad"})[0],403)
                self.assertEqual(req("/api/cain/gerar-r24",valid,{**h,"Origin":"https://invalid.test"})[0],403)
                self.assertEqual(req("/api/cain/geracao-pacote?id=../private",headers=h)[0],400)
                self.assertEqual(req("/api/grafo")[0],404)
                with patch("motriz.geracao_r24.guard",side_effect=ValueError("resource refusal")):
                    self.assertEqual(req("/api/cain/gerar-r24",valid,h)[0],400)
                self.assertFalse((f.runtime/"dados"/"cain_r24_geracao").exists())
                self.assertEqual(req("/api/federacao/select",{"source":"real"},h)[0],400)
                self.assertEqual(req("/api/federacao/status",method="DELETE")[0],405)
    @unittest.skipUnless(os.environ.get("MOTRIZ_CI_NATIVE")=="1","native generation reserved for CI, no local heavy work")
    def test_ci_native_generation_and_feedback(self):
        with profile() as f:
            f.import_fixture("runtime-fixture",[record(),experience()])
            with live_fixture(f) as (req,base,b):
                h={"Origin":base,"X-FEDERACAO-QA":f.token}
                h["X-CAIN-CSRF"]=req("/api/cain/status",headers=h)[1]["token"]
                tables=("motores","versoes","nos","arestas","provas","treinos","consumo","programas","retorno","diario")
                def pin():return {t:digest(b.q("SELECT * FROM "+t+" ORDER BY rowid")) for t in tables}
                before=pin();fed_before=f.verify(f.db)
                # Remote CI only. Product guard is untouched; refusal already tested.
                with patch("motriz.geracao_r24.guard",return_value={"ram_gib":16,"cpu_pct":10,"fixture":True}):
                    status,r=req("/api/cain/gerar-r24",{"mode":"ruido","seed":4381,"confirmed":True},h)
                self.assertEqual(status,200,r);self.assertEqual(r["status"],"ready")
                out=r["results"]
                self.assertGreaterEqual(len(out),1)
                self.assertTrue(all(x["status"]=="approved_fixture" and x["checks"]==x["passed_checks"]==12 for x in out))
                rid=out[0]["recipe_sha"]
                self.assertEqual(req("/api/cain/geracao-pacote?id="+rid,headers=h)[0],200)
                self.assertTrue(req("/api/cain/feedback-r24",{"recipe_sha":rid,"rating":"useful"},h)[1]["ok"])
                self.assertEqual(req("/api/cain/feedback-r24",{"recipe_sha":rid,"rating":"useful"},h)[0],400)
                self.assertEqual(pin(),before);self.assertEqual(f.verify(f.db),fed_before)
                self.assertEqual(r["neural"]["status"],"cold_start")
                print("FUSION-CI-NATIVE",json.dumps({"candidate_count":len(out),"checks":sum(x["checks"] for x in out),"native_host_unchanged":True,"ledger_unchanged":True,"neural":r["neural"]},separators=(",",":")))
if __name__=="__main__":unittest.main(verbosity=2)


