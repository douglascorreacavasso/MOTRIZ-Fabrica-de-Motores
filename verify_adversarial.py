from pathlib import Path
import sqlite3,json,subprocess,sys,time,threading
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from motriz import laboratorio_neural as lab
from motriz.cognitive import Cognitive,canonical,digest
ROOT=Path(__file__).resolve().parent;P=ROOT/"perfis"/"checkout";DB=P/"dados"/"motriz.db";SIDE=P/"dados"/"cognitive-r2.sqlite";SCOPE=P/"cognitive-scope.json"
checks=[]
def chk(x,name):
    if not x:raise AssertionError(name)
    checks.append(name)
def readonly(path):
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True);db.execute("PRAGMA query_only=ON");return db
def backup(src,dst):
    with sqlite3.connect(src) as a, sqlite3.connect(dst) as b:a.backup(b)
def main():
    # Actual native lab HTTP entrypoint, no mutating POST or unapproved origin.
    f=lab.abrir("checkout")
    try:
        before=lab.counts(f.b.con)
        with lab.serve(f,"checkout",0) as srv:
            th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
            base=f"http://127.0.0.1:{srv.server_port}"
            try:
                with urlopen(base+"/api/lab/cognitive?experimental=1",timeout=10) as r:data=json.load(r)
                chk(data["ledger"]==161 and data["updates"]==100 and not data["executa_motores"],"native HTTP candidate read-only status")
                for req,code in [(Request(base+"/api/lab/cognitive"),400),(Request(base+"/api/lab/cognitive",data=b"{}"),405),(Request(base+"/api/lab/cognitive?experimental=1",headers={"Host":"external.invalid"}),403)]:
                    try:urlopen(req,timeout=10)
                    except HTTPError as e:chk(e.code==code,"native HTTP control "+str(code))
                    else:raise AssertionError("HTTP gate")
            finally:srv.shutdown();th.join()
        chk(lab.counts(f.b.con)==before,"native lab tables intact")
    finally:f.b.con.close()
    d=ROOT/"adversarial-copy";d.mkdir(exist_ok=False);nd=d/"motriz.db";sd=d/"cognitive-r2.sqlite";backup(DB,nd);backup(SIDE,sd)
    with readonly(nd) as db:
        c=Cognitive(db,SCOPE,sd);key=next(k for k in c.scope if c.snapshot(k)["partition"]=="train" and c.snapshot(k)["native_verdict"] is True);old=c.request(key);node=digest(key);w=c.db.execute("SELECT weight FROM nodes WHERE id=?",(node,)).fetchone()[0];count=c.status();c.close()
    # New distinct actual native receipt on disposable copy; same unchanged contract.
    with sqlite3.connect(nd) as db:
        row=db.execute("SELECT quando,resultado FROM provas WHERE id=?",(old["revision"],)).fetchone()
        db.execute("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,1)",(key[1],key[2],row[0]+1,row[1]))
    with readonly(nd) as db:
        c=Cognitive(db,SCOPE,sd)
        chk(c.run(old)["reason"]=="stale_source","old source/revision refuses after new native proof")
        chk(node not in [x["id"] for x in c.retrieve([0.,0.,0.],16)],"stale node not retrieved before fresh proof")
        req=c.request(key);c.enqueue(req)
        # Expired running lease simulates worker terminating; only copy is modified.
        c.db.execute("UPDATE queue SET status='running',lease=?,owner='expired' WHERE key=?",(time.time()-1,digest(req)));c.db.commit();c.close()
    worker="""import sqlite3,sys,json;from pathlib import Path;from motriz.cognitive import Cognitive;p=Path(sys.argv[1]);db=sqlite3.connect((p/'motriz.db').resolve().as_uri()+'?mode=ro',uri=True);db.execute('PRAGMA query_only=ON');c=Cognitive(db,sys.argv[2],p/'cognitive-r2.sqlite');print(json.dumps(c.pulse(1)));c.close();db.close()"""
    a=subprocess.Popen([sys.executable,"-c",worker,str(d),str(SCOPE)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    b=subprocess.Popen([sys.executable,"-c",worker,str(d),str(SCOPE)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    results=[]
    for proc in (a,b):
        o,e=proc.communicate(timeout=30);chk(proc.returncode==0,"concurrent worker safe");results+=json.loads(o)
    chk(len(results)==1 and results[0]["approved"],"expired lease recovered exactly once")
    with readonly(nd) as db:
        c=Cognitive(db,SCOPE,sd);now=c.status()
        chk(now["ledger"]==count["ledger"]+1 and now["updates"]==count["updates"]+1,"one real neural update after genuine new proof")
        chk(now["nodes"]==count["nodes"] and c.db.execute("SELECT weight FROM nodes WHERE id=?",(node,)).fetchone()[0]>w,"stable semantic node strengthened, no duplication")
        chk(c.run(req)["reused"] and c.status()==now,"direct replay no repeat learning")
        c.close()
    # Tamper same proof revision on disposable fixture; cannot be accepted or learn.
    with sqlite3.connect(nd) as db:
        db.execute("UPDATE provas SET resultado=? WHERE id=?",(json.dumps({"aprovado":True,"different":"tampered same id"}),req["revision"]))
    with readonly(nd) as db:
        c=Cognitive(db,SCOPE,sd);q=c.request(key);r=c.run(q)
        chk(r["reason"]=="nonmonotonic_or_tampered_revision" and c.status()["updates"]==now["updates"],"same native proof id changed digest abstains")
        chk(node not in [x["id"] for x in c.retrieve([0.,0.,0.],16)],"tampered node rejected by live readback")
        c.close()
    with sqlite3.connect(nd) as db:
        row=db.execute("SELECT quando FROM provas WHERE id=?",(req["revision"],)).fetchone()
        db.execute("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,0)",(key[1],key[2],row[0]+1,json.dumps({"aprovado":False,"scope":"synthetic revised negative receipt"})))
    with readonly(nd) as db:
        c=Cognitive(db,SCOPE,sd);r=c.run(c.request(key));chk(not r["approved"] and r["native_label"] is False,"new negative receipt audited without positive graph")
        chk(c.db.execute("SELECT active FROM nodes WHERE id=?",(node,)).fetchone()[0]==0,"negative current proof deactivates, does not delete node")
        chk(c.compose(node,node+"x")["reason"]=="unverified_node","stale/negative composition denied");c.close()
    original=lab.abrir("checkout")
    try:chk(lab.counts(original.b.con)==before,"original isolated fixture still unchanged")
    finally:original.b.con.close()
    out={"checks":checks,"passed":len(checks),"native_http":True,"no_engine_execution":True,"native_profile_original_untouched":True,"adversarial_copy_only":True}
    (ROOT/"proof-adversarial-r2.json").write_text(canonical(out));print(json.dumps(out))
if __name__=="__main__":main()

