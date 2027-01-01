"""Native HTTP/SQLite QA; synthetic fixtures only. No actual program data."""
import concurrent.futures
import hashlib
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from http.server import ThreadingHTTPServer
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motriz.banco import Banco
from motriz.servidor import criar
from motriz.evidence_review import EvidenceReview, EvidenceConflict, digest

def h(text):
    return hashlib.sha256(text.encode()).hexdigest()

def fixture(program="PLAYER", capability="material-trio", suffix="a"):
    return {"schema":"motriz.review-evidence.v1","scope":"synthetic-civil-software",
            "program":program,"capability":capability,"revision":"1"*40,
            "fixture_sha256":h("synthetic fixture "+suffix),
            "proof_sha256":h("synthetic proof "+suffix),"ci_run_id":"123456",
            "outcome":"passed","checks_total":13,"checks_passed":13}

class NativeReview(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="motriz-review-fixture-")
        self.root=Path(self.tmp.name)
        self.db=Banco(str(self.root/"dados"/"motriz.db"))
        self.fab=SimpleNamespace(raiz=str(self.root),b=self.db,dir_dados=str(self.root/"dados"),
                                 dir_motores=str(self.root/"motores"))
        self.srv=ThreadingHTTPServer(("127.0.0.1",0),criar(self.fab));self.srv.daemon_threads=True
        self.th=threading.Thread(target=self.srv.serve_forever,daemon=True);self.th.start()
        self.port=self.srv.server_address[1];self.origin=f"http://127.0.0.1:{self.port}"
        code,data=self.call("GET","/api/cain/status");self.assertEqual(code,200)
        self.token=data["token"]
        self.protected=("motores","versoes","provas","treinos","nos","arestas","programas","consumo","retorno","diario")
    def tearDown(self):
        self.srv.shutdown();self.srv.server_close();self.th.join(5);self.db.con.close();self.tmp.cleanup()
    def call(self,method,path,body=None,headers=None):
        req=http.client.HTTPConnection("127.0.0.1",self.port,timeout=5)
        try:
            req.request(method,path,body=body,headers=headers or {})
            r=req.getresponse();return r.status,json.loads(r.read())
        finally:req.close()
    def post(self,r,confirmed=True,**overrides):
        hd={"Content-Type":"application/json","Origin":self.origin,"X-CAIN-CSRF":self.token}
        hd.update(overrides)
        return self.call("POST","/api/experiencias/revisar",json.dumps({"confirmed":confirmed,"record":r}),hd)
    def snapshot(self):
        return {t:self.db.q("SELECT * FROM "+t) for t in self.protected}
    def test_three_programs_and_review_only(self):
        before=self.snapshot()
        for p,c in [("PLAYER","material-trio"),("ROBOFICINA","scanner-geometry"),("BIM","review-bridge")]:
            r=fixture(p,c,p);code,receipt=self.post(r);self.assertEqual(code,200)
            self.assertEqual(receipt["evidence_sha256"],digest(r));self.assertFalse(receipt["origin_verified"])
            for k in ["trained","graph_mutated","motor_created","promoted","reused"]:self.assertIs(receipt[k],False)
            rc,found=self.call("GET","/api/experiencias/recibo?sha256="+digest(r));self.assertEqual(rc,200)
            self.assertEqual(found["record"],r);self.assertEqual(found["receipt"]["receipt_sha256"],receipt["receipt_sha256"])
        code,status=self.call("GET","/api/experiencias/status");self.assertEqual(code,200)
        self.assertEqual(status["counts"],{"PLAYER":1,"ROBOFICINA":1,"BIM":1})
        self.assertEqual(self.snapshot(),before)
    def test_replay_and_restart(self):
        r=fixture();a=self.post(r)[1];z=self.post(r)[1]
        self.assertEqual(a["receipt_sha256"],z["receipt_sha256"]);self.assertTrue(z["reused"])
        second=Banco(str(self.root/"dados"/"motriz.db"))
        try:self.assertTrue(EvidenceReview(second).submit({"record":r,"confirmed":True})["reused"])
        finally:second.con.close()
        self.assertEqual(len(self.db.q("SELECT * FROM review_evidence")),1)
    def test_concurrent_replay_one_insert(self):
        r=fixture()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            rows=list(pool.map(lambda _:self.post(r),range(16)))
        self.assertEqual({x[0] for x in rows},{200})
        self.assertEqual(len({x[1]["receipt_sha256"] for x in rows}),1)
        self.assertEqual(sum(not x[1]["reused"] for x in rows),1)
        self.assertEqual(len(self.db.q("SELECT * FROM review_evidence")),1)
    def test_conflict_and_failed_receipt(self):
        r=fixture();self.assertEqual(self.post(r)[0],200)
        changed=dict(r,proof_sha256=h("different"));self.assertEqual(self.post(changed)[0],409)
        failed=fixture(suffix="failed");failed.update(outcome="failed",checks_passed=12)
        self.assertEqual(self.post(failed)[0],200)
        self.assertEqual(self.snapshot(),{k:[] for k in self.protected})
    def test_guards(self):
        r=fixture()
        self.assertEqual(self.post(r,False)[0],400)
        self.assertEqual(self.post(r,**{"Origin":"http://evil.invalid"})[0],403)
        self.assertEqual(self.post(r,**{"X-CAIN-CSRF":"x"})[0],403)
        self.assertEqual(self.post(r,**{"Content-Type":"text/plain"})[0],400)
        self.assertEqual(self.post(r,**{"Host":"evil.invalid"})[0],403)
        self.assertEqual(self.db.q("SELECT * FROM review_evidence"),[])
    def test_strict_schema(self):
        bad=[dict(fixture(),program="MOTRIZ"),dict(fixture(),capability="review-bridge"),
             dict(fixture(),scope="production"),dict(fixture(),proof_sha256="../example"),
             dict(fixture(),ci_run_id="https://invalid"),dict(fixture(),checks_total=True),
             dict(fixture(),checks_passed=12),dict(fixture(),raw_input={"private":True}),
             dict(fixture(),path="example"),dict(fixture(),revision="not-a-commit"),
             dict(fixture(),outcome={"type":"passed"})]
        for r in bad:self.assertEqual(self.post(r)[0],400,r)
        self.assertEqual(self.db.q("SELECT * FROM review_evidence"),[])
    def test_duplicate_json_and_size(self):
        hdr={"Content-Type":"application/json","Origin":self.origin,"X-CAIN-CSRF":self.token}
        bad='{"confirmed":false,"confirmed":true,"record":{}}'
        self.assertEqual(self.call("POST","/api/experiencias/revisar",bad,hdr)[0],400)
        self.assertEqual(self.call("POST","/api/experiencias/revisar","x"*4097,hdr)[0],413)
        self.assertEqual(self.call("POST","/api/experiencias/revisar?x=1","{}",hdr)[0],404)
        self.assertEqual(self.call("GET","/api/experiencias/recibo?sha256="+h("absent"))[0],404)
    def test_tamper_receipt_detected(self):
        r=fixture();self.assertEqual(self.post(r)[0],200)
        self.db.x("UPDATE review_evidence SET receipt=?",("{}",))
        self.assertEqual(self.call("GET","/api/experiencias/recibo?sha256="+digest(r))[0],409)
        self.assertEqual(self.post(r)[0],409)
    def test_schema_additive_old_database(self):
        old=Path(self.tmp.name)/"old.db"
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(old)) as db, db:
            db.execute("CREATE TABLE nos(id INTEGER PRIMARY KEY AUTOINCREMENT,tipo TEXT,nome TEXT,dados TEXT,peso REAL DEFAULT 1,criado REAL,UNIQUE(tipo,nome))")
            db.execute("INSERT INTO nos(tipo,nome,dados,peso,criado) VALUES ('fixture','existing','{}',7,0)")
        b=Banco(str(old));orig=b.q("SELECT * FROM nos")
        try:
            self.assertEqual(orig[0]["peso"],7)
            EvidenceReview(b).submit({"record":fixture(),"confirmed":True})
            self.assertEqual(b.q("SELECT * FROM nos"),orig)
            self.assertEqual(b.q("SELECT * FROM treinos"),[])
        finally:b.con.close()

if __name__=="__main__":unittest.main(verbosity=2)
