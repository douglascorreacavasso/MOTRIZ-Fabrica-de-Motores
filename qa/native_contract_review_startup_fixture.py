"""QA only: actual native HTTP + Processor + official executor with fixed civil TRAMA.
Synthetic receipt/profile, no real user data, no arbitrary source paths accepted."""
import sys,os,json,hashlib,tempfile,time,shutil,threading,urllib.request,urllib.error
from pathlib import Path
from types import SimpleNamespace
from http.server import ThreadingHTTPServer
ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parents[1]))
if not getattr(sys,"frozen",False):sys.path.insert(0,str(ROOT))
from motriz import contrato,executor
from motriz.banco import Banco
from motriz.fila_experiencias import Fila,digest
from motriz.campanha_geracao import Campaign
from motriz.contract_review_service import HostProfile
from motriz import servidor
from unittest.mock import patch
SOURCE="c46c5c9e3f6fd4cb624c6b8661e5bc77c376d7f4280551d38b0d5a1d8269eef8"
CONTRACT="5fa4f7e36a3cdfa3d616b36eba73c3bb79194f85c44609c95b7b5c4ca91c96ae"
sha=lambda b:hashlib.sha256(b).hexdigest()
def verified_folder(folder):
 p=Path(folder)
 return p.is_dir() and p.resolve(strict=True)==p and {x.name for x in p.iterdir()}=={"motor.py","motor.json"} and sha((p/"motor.py").read_bytes())==SOURCE and sha((p/"motor.json").read_bytes())==CONTRACT
if len(sys.argv)==3 and sys.argv[1]=="--motriz-executor":
 # Only the fixed reviewed fixture may be executed via this QA entrypoint.
 if not verified_folder(Path(sys.argv[2])):raise SystemExit(2)
 sys.argv=[sys.argv[0],sys.argv[2]]
 executor.main();raise SystemExit(0)
def component(ref="R1",valor=10,unidade="ohm",term=("a","b")):
 return {"ref":ref,"tipo":"R","valor":valor,"unidade":unidade,"terminais":list(term)}
SUITE={"schema":"motriz-native-fixture-suite/1","cases":[
 {"entrada":{"componentes":[component(),component("R2",20,term=("b","a"))]},"expected":{"consistente":True,"componentes_validos":2,"ilhas":[["a","b"]]}},
 {"entrada":{"componentes":[component(unidade="F")]},"expected":{"consistente":False,"componentes_validos":0}},
 {"entrada":{"componentes":[component(),component()]},"expected":{"consistente":False,"componentes_validos":2}},
 {"entrada":{"componentes":[]},"expected":{"erro":"componentes: lista de 1 a 2000 itens"}},
 {"entrada":{"componentes":[component(),component("R2",term=("c","d"))]},"expected":{"consistente":True,"ilhas":[["a","b"],["c","d"]]}},
 {"entrada":{"componentes":[component(valor=True)]},"expected":{"consistente":False,"componentes_validos":0}}]}
RUNNER=digest(["qa-native-trama-fixed-only",sha(Path(sys.executable).read_bytes()),SOURCE,CONTRACT])
class Provider:
 def __init__(self):self.revoke=None;self.calls=0
 def verify(self,pin):return pin==RUNNER
 def run(self,folder,c,suite):
  assert verified_folder(folder) and contrato.validar(c)==[]
  cases=suite["cases"]
  raw=contrato.rodar(str(folder),[{"entrada":x["entrada"],"parametros":{}} for x in cases],limite_s=20)
  res=raw.get("resultados",[]);checks=[]
  for i,x in enumerate(cases):
   item=res[i] if i<len(res) else {};got=item.get("saida",{})
   checks.append({"case":i+1,"passed":item.get("ok") is True and isinstance(got,dict) and all(got.get(k)==v for k,v in x["expected"].items())})
  self.calls+=1
  if self.revoke:self.revoke()
  return {"checks":len(cases),"passed_checks":sum(x["passed"] for x in checks),"fixture_only":True,"details":checks,"memory_kb":raw.get("memoria_kb",0)}
def queue_snapshot_qa():
 """Synthetic 195 and 5000 candidate ledgers; every status is a fresh validated snapshot."""
 from motriz.fila_experiencias import STATES
 class MemoryLedger:
  def __init__(self,raw):self.raw=raw;self.reads=0
  def exists(self):return True
  def read_text(self,*args):self.reads+=1;return self.raw
 class CountedFila(Fila):
  def __init__(self,root):super().__init__(root);self.replays=0
  def _replay(self,d):self.replays+=1;return super()._replay(d)
 def data(n):
  f=Fila(".");d={"schema":1,"events":[]}
  for i in range(n):
   sid=digest(["qa-fixture",i]);r=digest(["qa-receipt",i])
   row={"sha256":sid,"receipt_sha256":r,"kind":"contract" if i%3==0 else "metadata","label":f"fixture_{i}","category":"civil","origin":"proprio","authorized":True,"protected":False,"priority":i%101,"source_status":"generated"}
   f._append(d,sid,"descoberto",row)
   if i%10==0:f._append(d,sid,"hold",{"receipt_sha256":r,"reason":"fixture"})
   elif i%10==1:f._append(d,sid,"selecionado",{"receipt_sha256":r})
  return d
 out=[]
 for n in (195,5000):
  d=data(n);legacy=Fila(".");rows=legacy._replay(d)
  counts={x:0 for x in (*STATES,"hold")}
  for row in rows.values():counts[row["state"]]+=1
  sample=sorted(rows.values(),key=lambda x:(-x["metadata"]["priority"],x["id"]))[:30]
  expected={"counts":counts,"total":n,"event_count":len(d["events"]),"head":d["events"][-1]["event_sha256"],"sample":[{"id":x["id"],"state":x["state"],"label":x["metadata"]["label"],"kind":x["metadata"]["kind"],"priority":x["metadata"]["priority"],"reason":x["last_evidence"].get("reason")} for x in sample]}
  active=[x for x in rows.values() if x["state"] in ("descoberto","selecionado")]
  expected_meta=any(x["metadata"]["kind"]=="metadata" for x in active)
  expected_contracts=sum(x["metadata"]["kind"]=="contract" for x in active)
  f=CountedFila(".");f.ledger=MemoryLedger(json.dumps(d,ensure_ascii=False,separators=(",",":")))
  assert f.status_bundle()==(expected,expected_meta,expected_contracts) and f.replays==1 and f.ledger.reads==1
  assert f.status()==expected and bool(f.pending_metadata(1))==expected_meta and f.pending_contract_count()==expected_contracts
  d["events"][-1]["evidence"]["reason"]="tampered"
  f.ledger.raw=json.dumps(d)
  try:f.status_bundle();raise AssertionError("corrupt chain accepted")
  except ValueError:pass
  f.ledger.raw=json.dumps(data(n+1));assert f.status_bundle()[0]["total"]==n+1
  out.append({"candidates":n,"status_exact":True,"reads":1,"replays":1,"tamper_rejected":True,"fresh_mutation_observed":True})
 return out
def main():
 queue_snapshot_proof=queue_snapshot_qa()
 fixtures=ROOT/"qa"/"contract-review-fixture";assert verified_folder(fixtures)
 sid=digest(["synthetic-native-review",SOURCE,CONTRACT])
 ev={"identity":sid,"slug":"trama-passiva","version":"0.1.0","source_sha256":SOURCE,"contract_sha256":CONTRACT,"rights":"own_public_civil_fixture","review_only":True}
 rec={"sha256":sid,"receipt_sha256":digest(ev),"kind":"contract","label":"trama-passiva_qa","category":"validacao","origin":"proprio","authorized":True,"protected":False,"priority":65,"source_status":"generated"}
 with tempfile.TemporaryDirectory() as tmp:
  profile=Path(tmp).resolve();data=profile/"dados";data.mkdir();motors=profile/"motores";motors.mkdir();b=Banco(str(data/"motriz.db"));srv=None
  try:
   fab=SimpleNamespace(raiz=str(profile),dir_dados=str(data),dir_motores=str(motors),b=b)
   q=Fila(data);assert q.ingest({"schema":"motriz-experience-inbox/1","records":[rec]})["added"]==1
   assert q.pending_metadata()==[] and q.pending_contract_count()==1
   campaign=Campaign(q.root);campaign.data.update(enabled=True,status="ready",mode="series-r24",batch_size=1,max_batches=2,used_batches=1,deadline=time.time()-60,seeds=[4384,4385],consumed=[4384]);campaign._save(campaign.path,campaign.data)
   original_campaign=campaign.path.read_bytes()
   cache=data/"review-cache";(cache/"authorizations").mkdir(parents=True);(cache/"bundles").mkdir();folder=cache/"bundles"/sid;shutil.copytree(fixtures,folder)
   grant={"schema":"motriz-contract-review-grant/1","approved":True,"candidate_id":sid,"native_receipt_sha256":digest(ev),"source_sha256":SOURCE,"contract_sha256":CONTRACT,"suite_sha256":digest(SUITE),"runner_sha256":RUNNER,"expires":time.time()+900,"review_only":True,"activation":False,"publication":False}
   auth={"grant":grant,"evidence":ev,"suite":SUITE}
   ap=cache/"authorizations"/(sid+".json");ap.write_text(json.dumps(auth,ensure_ascii=False),encoding="utf8")
   provider=Provider();profile_obj=HostProfile(cache,{sid:digest(auth)},lambda e:e==ev,provider)
   # The actual startup default does not bind a review profile, even with a local cache present.
   with patch.object(servidor,"Fabrica",return_value=fab):
    srv,_,_=servidor.subir(profile,0)
    default_base=f"http://127.0.0.1:{srv.server_address[1]}"
    default_op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with default_op.open(default_base+"/api/supermotor/processor/status",timeout=10) as response:default=json.loads(response.read())
    cap_file=q.root/"runtime-capability.json";default_cap=json.loads(cap_file.read_text("utf8"))
    assert default["contract_review_enabled"] is False and default_cap["contract_review_enabled"] is False and default_cap["candidate"]=="r4"
    srv.shutdown();srv.server_close();srv=None
    srv,_,_=servidor.subir(profile,0,contract_review_profile=profile_obj)
   enabled_cap=json.loads((q.root/"runtime-capability.json").read_text("utf8"));assert enabled_cap["contract_review_enabled"] is True and enabled_cap["candidate"]=="r4"
   base=f"http://127.0.0.1:{srv.server_address[1]}"
   op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
   def req(path,body=None,token=None):
    headers={"Accept":"application/json"}
    if body is not None:headers.update({"Content-Type":"application/json","Origin":base,"X-CAIN-CSRF":token or "invalid"})
    r=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    try:
     with op.open(r,timeout=30) as x:return x.status,json.loads(x.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
   status,initial=req("/api/supermotor/processor/status");assert status==200 and initial["contract_review_pending"]==1 and initial["contract_review_enabled"] is True and initial["campaign"]["status"]=="expired"
   token=initial["token"];path="/api/supermotor/processor/revisar-contrato";body={"confirmed":True,"candidate_id":sid};before=q.ledger.read_bytes()
   assert req(path,body,"invalid")[0]==403 and q.ledger.read_bytes()==before
   assert req(path,{**body,"path":"arbitrary"},token)[0]==409 and q.ledger.read_bytes()==before
   collision=motors/"trama-passiva"/"0.1.0";collision.mkdir(parents=True)
   assert req(path,body,token)[0]==409 and q.ledger.read_bytes()==before;collision.rmdir()
   original=(folder/"motor.py").read_bytes();(folder/"motor.py").write_bytes(original+b"\n")
   assert req(path,body,token)[0]==409 and q.ledger.read_bytes()==before;(folder/"motor.py").write_bytes(original)
   assert verified_folder(folder)
   # Revocation after the fixed fixture executed but before ledger commit: no transition.
   provider.revoke=ap.unlink
   assert req(path,body,token)[0]==409 and q.ledger.read_bytes()==before and provider.calls==1
   ap.write_text(json.dumps(auth,ensure_ascii=False),encoding="utf8");provider.revoke=None
   status,result=req(path,body,token);assert status==200 and result["receipt"]["passed_checks"]==6 and result["native"]["state"]=="testado" and provider.calls==2
   after=q.ledger.read_bytes()
   assert req(path,body,token)[0]==409 and q.ledger.read_bytes()==after
   status,recovered=req("/api/supermotor/processor/recibo-revisao-contrato",body,token);assert status==200 and recovered["receipt"]==result["receipt"] and recovered["replayed"] is False
   status,final=req("/api/supermotor/processor/status");assert status==200 and final["contract_review_pending"]==0 and final["campaign"]["status"]=="expired"
   assert campaign.path.read_bytes()==original_campaign and q.current(sid)=="testado"
   assert all(b.q("SELECT count(*) AS n FROM "+t)[0]["n"]==0 for t in ("motores","versoes","provas"))
   assert all(result["native"][k] is False for k in ("registered","activated","published"))
   proof={"schema":"motriz-native-contract-review-frozen-qa/1","frozen":bool(getattr(sys,"frozen",False)),"before":1,"after":0,"native_receipt":result["native"],"checks":result["proof"]["checks"],"passed":result["proof"]["passed_checks"],"no_catalog_rows":True,"campaign_unchanged":True,"rollback_preconditions":4,"durable_receipt":True,"replay_denied":True,"source_sha256":SOURCE,"contract_sha256":CONTRACT,"queue_snapshot":queue_snapshot_proof,"default_review_disabled":True,"explicit_profile_enabled":True,"revoked_no_commit":True,"review_runner_calls":provider.calls}
   print(json.dumps(proof,ensure_ascii=True),flush=True)
  finally:
   if srv:srv.shutdown();srv.server_close()
   b.con.close()
if __name__=="__main__":main()
