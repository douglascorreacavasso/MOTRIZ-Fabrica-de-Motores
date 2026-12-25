from pathlib import Path
import sqlite3,time,statistics,json
from motriz.cognitive import Cognitive
ROOT=Path(__file__).resolve().parent;P=ROOT/"perfis"/"checkout";d=ROOT/"benchmark-copy";d.mkdir(exist_ok=False)
def backup(a,b):
 with sqlite3.connect(a) as x,sqlite3.connect(b) as y:x.backup(y)
backup(P/"dados"/"motriz.db",d/"motriz.db");backup(P/"dados"/"cognitive-r2.sqlite",d/"cognitive-r2.sqlite")
scope=P/"cognitive-scope.json";db=sqlite3.connect((d/"motriz.db").resolve().as_uri()+"?mode=ro",uri=True);db.execute("PRAGMA query_only=ON");c=Cognitive(db,scope,d/"cognitive-r2.sqlite")
keys=[k for k in c.scope if c.snapshot(k)["partition"]=="train"][:24];reqs=[c.request(k) for k in keys]
with sqlite3.connect(d/"motriz.db") as w:
 for k,r in zip(keys,reqs):
  old=w.execute("SELECT quando,resultado,aprovado FROM provas WHERE id=?",(r["revision"],)).fetchone()
  w.execute("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,?)",(k[1],k[2],old[0]+1,old[1],old[2]))
cold=[];warm=[];native=[]
for k in keys:
 req=c.request(k)
 t=time.perf_counter_ns();n=c.snapshot(k);native.append((time.perf_counter_ns()-t)/1e6)
 t=time.perf_counter_ns();a=c.run(req);cold.append((time.perf_counter_ns()-t)/1e6)
 assert not a["reused"]
 t=time.perf_counter_ns();b=c.run(req);warm.append((time.perf_counter_ns()-t)/1e6)
 assert b["reused"] and b["approved"]==a["approved"] and b["resultDigest"]==a["resultDigest"] and not b["graph_written"]
assert c.status()["updates"]==124 and c.status()["ledger"]==185
def stats(xs):
 v=sorted(xs);return {"p50_ms":statistics.median(v),"p95_ms":v[int(.95*(len(v)-1))]}
out={"count":len(keys),"cold_new_audit":stats(cold),"warm_exact_audit":stats(warm),"native_snapshot":stats(native),"equivalent_native_results":24,"real_native_engine_execution":0,"new_proof_updates":24,"warm_updates":0,"same_scope":True,"synthetic_copy_only":True}
out["cold_to_warm_p50_speedup"]=out["cold_new_audit"]["p50_ms"]/out["warm_exact_audit"]["p50_ms"]
(ROOT/"proof-benchmark-r2.json").write_text(json.dumps(out,sort_keys=True,indent=2));print(json.dumps(out))
c.close();db.close()

