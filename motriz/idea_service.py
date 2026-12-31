"""Bounded metadata-only tickets for incomplete own native contracts.

Tickets are separate from Fila, catalog, campaign and proof state. Never imports,
reads executable content, generates code, admits a motor or authorizes a campaign.
"""
import json,os,re,threading
from pathlib import Path
from .fila_experiencias import digest,hashok
SCHEMA="motriz-structural-idea/1"
TICKET_STATE="idea_review_required"
LABEL=re.compile(r"[a-zA-Z0-9_-]{1,80}\Z")
def _safe_dir(path,base):
 p=Path(path)
 if p.is_symlink() or p.resolve()!=p or base not in p.parents or (p.exists() and (not p.is_dir() or getattr(p.lstat(),"st_file_attributes",0)&0x400)):raise ValueError("pasta de ideia não autorizada")
 return p
def _ticket(sid,meta,head,authorization):
 # Do not derive actual semantics from a label. The complete structure is missing.
 return {"schema":SCHEMA,"idea_id":digest([SCHEMA,sid,meta["receipt_sha256"]]),"candidate_id":sid,"native_receipt_sha256":meta["receipt_sha256"],
 "source_queue_head":head,"host_authorization_sha256":authorization,"state":TICKET_STATE,
 "source":{"label":meta["label"],"category":meta["category"],"origin":"proprio","source_status":meta["source_status"],"authorized_metadata":True,"rights_for_execution_verified":False},
 "missing":["purpose_and_semantic_definition","typed_inputs_outputs_and_units","independent_positive_negative_cases","rights_scope_and_provenance","existing_capability_and_semantic_duplicate_review"],
 "review_plan":[{"role":"CAIN","request":"review structural idea only after semantic ports are declared; compare existing capabilities, no generation now"},
 {"role":"Fabrica de Regras","request":"request conditions, restrictions and evidence; no rules executed"},
 {"role":"Fabrica de Formulas","request":"request meanings, units and invariants; no formula invented"},
 {"role":"Fabrica de Receitas","request":"request typed dependency graph; no workflow executed"},
 {"role":"Fabrica de Metacognicao","request":"request counterexamples and duplicate/quality review; no proof asserted"}],
 "dedup_scope":"exact candidate and receipt; similar labels are not proof of equivalence",
 "code_read":False,"code_executed":False,"motor_created":False,"registered":False,"activated":False,"published":False,"campaign_authorized":False}
def _validate_ticket(t):
 if not isinstance(t,dict) or t.get("schema")!=SCHEMA or t.get("state")!=TICKET_STATE or not all(hashok(t.get(k)) for k in ("idea_id","candidate_id","native_receipt_sha256","source_queue_head","host_authorization_sha256")):raise ValueError("recibo de ideia inválido")
 if t["idea_id"]!=digest([SCHEMA,t["candidate_id"],t["native_receipt_sha256"]]):raise ValueError("identidade de ideia divergente")
 if not all(t.get(k) is False for k in ("code_read","code_executed","motor_created","registered","activated","published","campaign_authorized")):raise ValueError("ideia não executável")
 src=t.get("source",{})
 if src.get("origin")!="proprio" or src.get("authorized_metadata") is not True or src.get("rights_for_execution_verified") is not False or any(not isinstance(src.get(k),str) or not LABEL.fullmatch(src[k]) for k in ("label","category")) or src.get("source_status") not in ("generated","extracted","duplicate_extracted_reference"):raise ValueError("proveniência de ideia inválida")
 meta={"label":src["label"],"category":src["category"],"source_status":src["source_status"],"receipt_sha256":t["native_receipt_sha256"]}
 if t!=_ticket(t["candidate_id"],meta,t["source_queue_head"],t["host_authorization_sha256"]):raise ValueError("estrutura de ideia adulterada")
 return t
class IdeaService:
 def __init__(self,fila,root,*,verify_registry,descriptors=None,creative=None):
  self.fila=fila;self.root=Path(root);self.path=self.root/"tickets.json";self.lock=threading.RLock();self.verify_registry=verify_registry;self.descriptors=dict(descriptors or {});self.creative=creative
 def _read(self):
  _safe_dir(self.root,self.fila.root)
  if not self.path.exists():return {"schema":1,"events":[]},{},{}
  if self.path.is_symlink() or self.path.resolve()!=self.path or not self.path.is_file() or self.path.stat().st_size>16*1024*1024:raise ValueError("registro de ideias inválido")
  d=json.loads(self.path.read_text("utf8"))
  return self._replay(d)
 def _replay(self,d):
  if not isinstance(d,dict) or set(d)!={"schema","events"} or d["schema"]!=1 or not isinstance(d["events"],list) or len(d["events"])>10000:raise ValueError("registro de ideias inválido")
  prev="0"*64;rows={};receipts={}
  for e in d["events"]:
   if not isinstance(e,dict) or set(e)!={"prev","ticket","ticket_sha256","event_sha256"} or e["prev"]!=prev or digest({k:v for k,v in e.items() if k!="event_sha256"})!=e["event_sha256"]:raise ValueError("cadeia de ideias divergente")
   t=_validate_ticket(e["ticket"])
   if digest(t)!=e["ticket_sha256"] or t["candidate_id"] in rows or t["native_receipt_sha256"] in receipts:raise ValueError("recibo/duplicata de ideia divergente")
   rows[t["candidate_id"]]=e;receipts[t["native_receipt_sha256"]]=t["candidate_id"];prev=e["event_sha256"]
  return d,rows,receipts
 def status(self):
  with self.lock:
   d,rows,_=self._read()
   return {"schema":SCHEMA,"enabled":True,"ticket_count":len(rows),"head":d["events"][-1]["event_sha256"] if d["events"] else None,"scope":"metadata-only; no motor admission"}
 def _result(self,e,created):
  return {"state":TICKET_STATE,"created":created,"ticket":e["ticket"],"receipt_sha256":e["ticket_sha256"],"idea_event_sha256":e["event_sha256"],"queue_unchanged":True,"registered":False,"activated":False,"published":False}
 def propose(self,request):
  if not isinstance(request,dict) or set(request)!={"confirmed","candidate_id","native_receipt_sha256","expected_head"} or request["confirmed"] is not True or not all(hashok(request[k]) for k in ("candidate_id","native_receipt_sha256","expected_head")):raise ValueError("pedido de ideia inválido")
  sid=request["candidate_id"];receipt=request["native_receipt_sha256"]
  # Registry is host startup, individual authorized metadata pins; not caller-provided grants.
  auth=self.verify_registry(sid,receipt) if callable(self.verify_registry) else None
  if not hashok(auth):raise ValueError("autorização individual de ideia ausente")
  with self.fila.lock,self.lock:
   q,rows=self.fila._read_replayed();head=q["events"][-1]["event_sha256"] if q["events"] else None
   if head!=request["expected_head"]:raise ValueError("fila alterada; obter novo snapshot")
   row=rows.get(sid);meta=row.get("metadata",{}) if row else {}
   if not row or row["state"] not in ("descoberto","selecionado") or meta.get("kind")!="contract" or meta.get("sha256")!=sid or meta.get("receipt_sha256")!=receipt or meta.get("origin")!="proprio" or meta.get("authorized") is not True or meta.get("protected") is not False:raise ValueError("candidato não autorizado, indisponível ou fora do escopo")
   d,known,receipts=self._read()
   if sid in known:return self._result(known[sid],False)
   if receipt in receipts:raise ValueError("recibo já associado a outra identidade")
   ticket=_ticket(sid,meta,head,auth);_validate_ticket(ticket)
   e={"prev":d["events"][-1]["event_sha256"] if d["events"] else "0"*64,"ticket":ticket,"ticket_sha256":digest(ticket)};e["event_sha256"]=digest(e)
   d["events"].append(e);self._replay(d)
   _safe_dir(self.root,self.fila.root);self.root.mkdir(parents=False,exist_ok=True)
   tmp=self.root/"tickets.tmp"
   if tmp.exists() or tmp.is_symlink():raise ValueError("arquivo temporário pré-existente; revisar")
   with tmp.open("x",encoding="utf8") as f:json.dump(d,f,ensure_ascii=False,separators=(",",":"));f.flush();os.fsync(f.fileno())
   os.replace(tmp,self.path)
   return self._result(e,True)
 def receipt(self,request):
  if not isinstance(request,dict) or set(request)!={"confirmed","candidate_id"} or request["confirmed"] is not True or not hashok(request["candidate_id"]):raise ValueError("pedido de recibo inválido")
  with self.lock:
   _,rows,_=self._read();e=rows.get(request["candidate_id"])
   if e is None:return {"state":"pending"}
   auth=self.verify_registry(e["ticket"]["candidate_id"],e["ticket"]["native_receipt_sha256"]) if callable(self.verify_registry) else None
   if not hashok(auth):raise ValueError("autorização de recibo ausente")
   return self._result(e,False)
 def plan(self,request):
  if not isinstance(request,dict) or set(request)!={"confirmed","candidate_id","receipt_sha256"} or request["confirmed"] is not True or not all(hashok(request[k]) for k in ("candidate_id","receipt_sha256")):raise ValueError("pedido de proposta inválido")
  from .idea_planner import plan_idea
  with self.fila.lock,self.lock:
   _,rows,_=self._read();e=rows.get(request["candidate_id"])
   if e is None or e["ticket_sha256"]!=request["receipt_sha256"]:raise ValueError("recibo de ideia inexistente/divergente")
   t=e["ticket"];auth=self.verify_registry(t["candidate_id"],t["native_receipt_sha256"])
   _,native=self.fila._read_replayed();row=native.get(t["candidate_id"]);m=row.get("metadata",{}) if row else {}
   if not row or row["state"] not in ("descoberto","selecionado") or m.get("receipt_sha256")!=t["native_receipt_sha256"] or m.get("origin")!="proprio" or m.get("authorized") is not True or m.get("protected") is not False:raise ValueError("fonte de ideia mudou/fora do escopo")
   if not hashok(auth):raise ValueError("autorização de ideia ausente")
   descriptor=self.descriptors.get(t["candidate_id"])
   catalog=None
   if descriptor is not None:
    if self.creative is None or not callable(getattr(self.creative,"inventory",None)):raise ValueError("CAIN indisponível")
    _,_,info=self.creative.inventory();catalog=info.get("catalog_sha256")
    if not hashok(catalog):raise ValueError("snapshot de catálogo ausente")
   key=digest(["motriz-idea-plan-key/1",e["ticket_sha256"],digest(descriptor) if descriptor is not None else None,catalog])
   plans=_safe_dir(self.root/"plans",self.root);f=plans/(key+".json")
   if f.exists():
    if not f.is_file() or f.is_symlink() or f.resolve()!=f or f.stat().st_size>256000:raise ValueError("recibo de proposta inválido")
    obj=json.loads(f.read_text("utf8"))
    if obj.get("plan_sha256")!=digest({k:v for k,v in obj.items() if k!="plan_sha256"}) or obj.get("ticket_sha256")!=e["ticket_sha256"]:raise ValueError("proposta adulterada")
    return {"created":False,"plan":obj,"queue_unchanged":True}
   obj=plan_idea(t,descriptor,self.creative)
   if obj.get("catalog_sha256") not in (catalog,None):raise ValueError("catálogo divergente")
   _safe_dir(plans,self.root);plans.mkdir(exist_ok=True)
   tmp=plans/(key+".tmp")
   if tmp.exists() or tmp.is_symlink():raise ValueError("temporário pré-existente")
   with tmp.open("x",encoding="utf8") as fo:json.dump(obj,fo,ensure_ascii=False,separators=(",",":"));fo.flush();os.fsync(fo.fileno())
   os.replace(tmp,f)
   return {"created":True,"plan":obj,"queue_unchanged":True}
class IdeaHostProfile:
 """Trusted startup-only profile; not constructed via HTTP. No raw paths or sources."""
 def __init__(self,pins,descriptors=None):
  if not isinstance(pins,dict) or not 1<=len(pins)<=100 or any(not hashok(k) or not hashok(v) for k,v in pins.items()):raise ValueError("pins individuais de ideia inválidos")
  self.pins=dict(pins);self.descriptors=dict(descriptors or {})
  if any(k not in self.pins for k in self.descriptors):raise ValueError("descritor sem pin de ideia")
  from .idea_planner import validate_descriptor
  for v in self.descriptors.values():validate_descriptor(v)
 @classmethod
 def from_native_registry(cls,fab):
  """Fixed local startup registry supplied under separate operator authorization.
  Absent is disabled; invalid is fail closed. No HTTP creation or arbitrary path.
  """
  data=Path(fab.dir_dados).resolve(strict=True);base=data/"fila_experiencias";p=base/"idea-authorization.json"
  if not p.exists():return None
  if base.resolve()!=base or base.is_symlink() or p.resolve(strict=True)!=p or p.is_symlink() or not p.is_file() or getattr(p.lstat(),"st_file_attributes",0)&0x400 or not 0<p.stat().st_size<=256000:raise ValueError("registro autorizado de ideias inválido")
  obj=json.loads(p.read_text("utf8"))
  if not isinstance(obj,dict) or set(obj)!={"schema","confirmed","scope","pins","descriptors","sha256"} or obj["schema"]!="motriz-idea-authorization/1" or obj["confirmed"] is not True or obj["scope"]!="metadata-only" or digest({k:v for k,v in obj.items() if k!="sha256"})!=obj["sha256"]:raise ValueError("registro de ideias não autorizado")
  return cls(obj["pins"],obj["descriptors"])
 def build(self,fila,fab,creative=None):
  data=Path(fab.dir_dados).resolve(strict=True)
  if fila.root!=data/"fila_experiencias" or not fila.root.is_dir() or fila.root.resolve()!=fila.root or fila.root.is_symlink():raise ValueError("fila nativa fora do perfil")
  root=_safe_dir(fila.root/"ideias_estruturais",fila.root)
  def verify(sid,receipt):
   if self.pins.get(sid)!=receipt:return None
   return digest(["motriz-idea-host-authorization/1",sid,receipt,"metadata-only"])
  return IdeaService(fila,root,verify_registry=verify,descriptors=self.descriptors,creative=creative)
