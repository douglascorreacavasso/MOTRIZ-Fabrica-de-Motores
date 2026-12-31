"""Synthetic QA of actual R3 source route/processor/fila and actual native CAIN gate.

Unrelated runtime constructor interfaces are explicitly stubbed; no motor source, user
data, existing catalog, or live profile is accessed. CAIN bridge JS matches official pins.
"""
import hashlib,json,tempfile,sys,pathlib,types,sqlite3,threading,urllib.request,urllib.error,time
from http.server import ThreadingHTTPServer
from unittest.mock import patch
if not getattr(sys,"frozen",False):sys.path.insert(0,str(pathlib.Path.cwd()))
from motriz.fila_experiencias import Fila,digest
from motriz.campanha_geracao import Campaign
from motriz.idea_service import IdeaHostProfile
from motriz import criativo,contrato
ROOT=pathlib.Path.cwd()
def forbid(*a,**k):raise AssertionError("forbidden motor execution/build")
def stub(name,**attrs):
 m=types.ModuleType("motriz."+name)
 for k,v in attrs.items():setattr(m,k,v)
 sys.modules[m.__name__]=m
 return m
class DB:
 def __init__(self):
  self.db=sqlite3.connect(":memory:",check_same_thread=False);self.db.row_factory=sqlite3.Row
  self.db.executescript("CREATE TABLE motores(slug,nome,categoria,origem,versao_ativa,estado); CREATE TABLE versoes(slug,versao,contrato,pasta);")
  for slug,name,inputs,outputs in [("civil-medida","Medida validada",[],[{"nome":"medida_validada","tipo":"numero"}]),("civil-resumo","Resumo medida validada",[{"nome":"medida_validada","tipo":"numero"}],[{"nome":"resumo","tipo":"numero"}])]:
   self.db.execute("INSERT INTO motores VALUES(?,?,?,?,?,?)",(slug,name,"validacao","proprio","1.0.0","ok"))
   self.db.execute("INSERT INTO versoes VALUES(?,?,?,?)",(slug,"1.0.0",json.dumps({"entradas":inputs,"saidas":outputs}),"motores/"+slug+"/1.0.0"))
  self.db.commit()
 def q(self,query,args=()):return [dict(r) for r in self.db.execute(query,args)]
class Workshop:
 def __init__(self,fab):self.fab=fab;self.fila=Fila(fab.dir_dados);self.bundle=pathlib.Path(fab.raiz)/"no-bundle"
 def _folder(self,*a):raise ValueError("no audited fixture package")
 def _verify(self,*a):raise ValueError("no audited fixture package")
class Gerador:
 def __init__(self,*a):pass
 def generate(self,*a):forbid()
def init_creative(self,fab):
 # Real suggest/inventory/bridge methods, synthetic catalog/no historical pool.
 self.fab=fab;self.root=pathlib.Path(fab.dir_dados)/"synthetic-cain";self.lock=threading.Lock();self.token="fixture-origin-token"
 self.manifest=criativo.read(criativo.A/"MANIFEST.json");self.verify_asset(criativo.A/"parents/pins.json");self.pins=criativo.read(criativo.A/"parents/pins.json");self.pool=[];self.poolmap={}
def main():
 stub("servico",Fabrica=object);stub("design");stub("janela");stub("geracao_r24",Gerador=Gerador)
 stub("supermotor_serial",Workshop=Workshop,STAGES=[],SUPER=None);stub("provas",rodar_provas=forbid)
 from motriz.servidor import criar
 from motriz import processador_fila
 # Fixture resource guard only; native planning gate still invokes real pinned CAIN bridge.
 resources=lambda:{"fixture_guard":True}
 with tempfile.TemporaryDirectory() as d,patch.object(criativo.Criativo,"__init__",init_creative),patch.object(criativo,"guard",resources),patch.object(processador_fila,"guard",resources),patch.object(contrato,"rodar",forbid),patch.object(criativo.Criativo,"build",forbid):
  root=pathlib.Path(d).resolve();data=root/"dados";data.mkdir();(root/"motores").mkdir()
  db=DB();fab=types.SimpleNamespace(raiz=str(root),dir_dados=str(data),dir_motores=str(root/"motores"),b=db)
  fila=Fila(data);records=[]
  for i in range(72):
   sid=digest(["synthetic-contract",i]);r=digest(["synthetic-receipt",i]);records.append({"sha256":sid,"receipt_sha256":r,"kind":"contract","label":"fixture_same_label" if i<2 else f"fixture_{i}","category":"validacao","origin":"proprio","authorized":True,"protected":False,"priority":65,"source_status":"generated" if i%2==0 else "extracted"})
  # One public/non-contract and one protected entry should not enter idea scope.
  public={**records[0],"sha256":digest(["public"]),"receipt_sha256":digest(["public-receipt"]),"origin":"publico"}
  metadata={**records[0],"sha256":digest(["metadata"]),"receipt_sha256":digest(["metadata-receipt"]),"kind":"metadata"}
  protected={**records[0],"sha256":digest(["protected"]),"receipt_sha256":digest(["protected-receipt"]),"protected":True}
  assert fila.ingest({"schema":"motriz-experience-inbox/1","records":[*records,public,metadata,protected]})["held_outside_scope"]==1
  head=fila.status()["head"];pins={r["sha256"]:r["receipt_sha256"] for r in [*records,public,metadata,protected]}
  campaign=Campaign(fila.root);campaign.data.update(enabled=True,status="ready",mode="series-r24",batch_size=1,max_batches=2,used_batches=1,deadline=time.time()-60,seeds=[7,8],consumed=[7]);campaign._save(campaign.path,campaign.data)
  before=fila.ledger.read_bytes();campaign_before=campaign.path.read_bytes();catalog_before=db.q("SELECT * FROM motores ORDER BY slug")
  descriptor={"schema":"motriz-structural-idea-descriptor/1","goal":"medida validada","scope":"general","purpose":"review civil numeric measure summary","source_metadata_sha256":digest(["fixture reviewed purpose and declared semantic contract"]),"authorization_scope":"own_static_metadata_only","link":{"from_slug":"civil-medida","from_version":"1.0.0","out_name":"medida_validada","to_slug":"civil-resumo","to_version":"1.0.0","in_name":"medida_validada","type":"numero","semantic":"validated abstract measurement","unit":"pontos"}}
  assert IdeaHostProfile.from_native_registry(fab) is None
  registry={"schema":"motriz-idea-authorization/1","confirmed":True,"scope":"metadata-only","pins":pins,"descriptors":{records[0]["sha256"]:descriptor}}
  registry["sha256"]=digest(registry)
  rp=fila.root/"idea-authorization.json";rp.write_text(json.dumps(registry,ensure_ascii=False),encoding="utf8")
  assert IdeaHostProfile.from_native_registry(fab).pins==pins
  srv=ThreadingHTTPServer(("127.0.0.1",0),criar(fab));srv.daemon_threads=True;threading.Thread(target=srv.serve_forever,daemon=True).start()
  base=f"http://127.0.0.1:{srv.server_port}";op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  path="/api/supermotor/processor/"
  def req(route,body=None,token="fixture-origin-token"):
   headers={}
   if body is not None:headers={"Origin":base,"Content-Type":"application/json","X-CAIN-CSRF":token}
   request=urllib.request.Request(base+path+route,data=json.dumps(body).encode() if body is not None else None,headers=headers,method="POST" if body is not None else "GET")
   try:
    with op.open(request,timeout=45) as resp:return resp.status,json.load(resp)
   except urllib.error.HTTPError as e:return e.code,json.load(e)
  def body(r):return {"confirmed":True,"candidate_id":r["sha256"],"native_receipt_sha256":r["receipt_sha256"],"expected_head":head}
  checks=[]
  def ck(label,condition):assert condition,label;checks.append(label)
  try:
   st=req("status")[1];ck("72 own + 1 public pending, zero tickets",st["contract_review_pending"]==73 and st["nonexecutable_ideas"]["ticket_count"]==0)
   ck("bad CSRF",req("propor-ideia-estrutural",body(records[0]),"invalid")[0]==403)
   ck("arbitrary field rejected",req("propor-ideia-estrutural",{**body(records[0]),"source_path":"arbitrary"})[0]==409)
   ck("stale queue head",req("propor-ideia-estrutural",{**body(records[0]),"expected_head":"0"*64})[0]==409)
   ck("wrong receipt",req("propor-ideia-estrutural",{**body(records[0]),"native_receipt_sha256":"0"*64})[0]==409)
   for r,name in [(public,"public refused"),(metadata,"metadata kind refused"),(protected,"protected refused")]:ck(name,req("propor-ideia-estrutural",body(r))[0]==409)
   receipts=[]
   for r in records:
    code,res=req("propor-ideia-estrutural",body(r));assert code==200,res;assert res["created"] and not res["registered"] and not res["activated"] and not res["published"];receipts.append(res)
   ck("72 unique tickets",len({x["receipt_sha256"] for x in receipts})==72)
   ck("same label distinct identities preserved",receipts[0]["receipt_sha256"]!=receipts[1]["receipt_sha256"])
   code,retry=req("propor-ideia-estrutural",body(records[0]));ck("retry dedup",code==200 and retry["created"] is False and retry["receipt_sha256"]==receipts[0]["receipt_sha256"])
   code,recovered=req("recibo-ideia-estrutural",{"confirmed":True,"candidate_id":records[0]["sha256"]});ck("durable receipt",code==200 and recovered["receipt_sha256"]==receipts[0]["receipt_sha256"])
   # No descriptor: never call creative or invent a proposal.
   code,ab=req("planejar-ideia-estrutural",{"confirmed":True,"candidate_id":records[1]["sha256"],"receipt_sha256":receipts[1]["receipt_sha256"]});ck("explicit semantic abstention",code==200 and ab["plan"]["status"]=="awaiting_semantic_contract" and ab["plan"]["cain_receipt"] is None)
   code,pr=req("planejar-ideia-estrutural",{"confirmed":True,"candidate_id":records[0]["sha256"],"receipt_sha256":receipts[0]["receipt_sha256"]});ck("actual native CAIN proposal",code==200 and pr["plan"]["status"]=="proposal_for_review" and pr["plan"]["proposal"]["buildable"] is False)
   ck("native gate and proposal receipt",len(pr["plan"]["cain_receipt"]["receipt"])==64 and pr["plan"]["proposal"]["parents"][0]["slug"]=="civil-medida")
   ck("four factory review requests",len(pr["plan"]["factory_review_requests"])==4 and all(x["state"]=="requested_not_executed" for x in pr["plan"]["factory_review_requests"]))
   code,retryplan=req("planejar-ideia-estrutural",{"confirmed":True,"candidate_id":records[0]["sha256"],"receipt_sha256":receipts[0]["receipt_sha256"]});ck("proposal idempotence",code==200 and not retryplan["created"] and retryplan["plan"]["plan_sha256"]==pr["plan"]["plan_sha256"])
   st=req("status")[1];ck("native pending unchanged",st["contract_review_pending"]==73 and st["nonexecutable_ideas"]["ticket_count"]==72)
   ck("ledger/campaign byte identical",fila.ledger.read_bytes()==before and campaign.path.read_bytes()==campaign_before)
   ck("default startup native registry enabled",st["nonexecutable_ideas"]["enabled"] is True)
   ck("catalog unchanged",db.q("SELECT * FROM motores ORDER BY slug")==catalog_before and len(list((root/"motores").iterdir()))==0)
   old_queue=fila.ledger.read_bytes();fila.transition(records[2]["sha256"],"hold",{"receipt_sha256":records[2]["receipt_sha256"],"reason":"synthetic source hold"})
   ck("plan blocked after source hold",req("planejar-ideia-estrutural",{"confirmed":True,"candidate_id":records[2]["sha256"],"receipt_sha256":receipts[2]["receipt_sha256"]})[0]==409)
   fila.ledger.write_bytes(old_queue)
   ck("no motor execution/admission",all(pr["plan"][k] is False for k in ("motor_created","code_read","code_executed","registered","activated","published","factory_execution_claimed")))
   tickets=fila.root/"ideias_estruturais"/"tickets.json";original=tickets.read_bytes();tamper=json.loads(original);tamper["events"][0]["ticket"]["state"]="registered";tickets.write_text(json.dumps(tamper),encoding="utf8")
   ck("tampered idea chain refused",req("recibo-ideia-estrutural",{"confirmed":True,"candidate_id":records[0]["sha256"]})[0]==409);tickets.write_bytes(original)
   proof={"scope":"synthetic real R3 route/processor/Fila/Campaign and actual native CAIN suggest/inventory/bridge; unrelated factory/runtime constructors stubbed; fixture resource guard; no motor code execution or user data","checks":checks,"passed":len(checks),"tickets":72,"pending_contracts_unchanged":73,"own_pending_contracts_unchanged":72,"proposal":pr["plan"],"abstention":ab["plan"],"native_queue_head":head,"catalog_fixture_count":2,"live_changes":False,"frozen":bool(getattr(sys,"frozen",False))}
   (ROOT/"PROVA-R4-IDEIAS.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf8");print(json.dumps({"passed":len(checks),"tickets":72,"proposal":pr["plan"]["proposal"]["id"],"cain_receipt":pr["plan"]["cain_receipt"]["receipt"],"abstention":ab["plan"]["status"],"queue_unchanged":True,"campaign_unchanged":True,"catalog_unchanged":True},ensure_ascii=False))
  finally:srv.shutdown();srv.server_close();db.db.close()
if __name__=="__main__":main()
