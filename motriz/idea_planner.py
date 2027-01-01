"""Native creative proposal review; no build/admission. Host descriptors are pre-reviewed metadata."""
import re
from .fila_experiencias import digest,hashok,LABEL
BLOCKED=("arma","weapon","attack","drone","missil","target","ataque","exploit","malware","credential","senha","token")
def _text(s,n=120):return isinstance(s,str) and 1<=len(s.strip())<=n and not any(ord(x)<32 for x in s)
def validate_descriptor(d):
 required={"schema","goal","scope","purpose","source_metadata_sha256","link","authorization_scope"}
 if not isinstance(d,dict) or set(d)!=required or d["schema"]!="motriz-structural-idea-descriptor/1" or d["authorization_scope"]!="own_static_metadata_only" or not hashok(d["source_metadata_sha256"]) or d["scope"] not in ("general","series","design") or not _text(d["goal"],160) or not _text(d["purpose"],300):raise ValueError("descritor semântico ausente/inválido")
 if any(w in (d["goal"]+" "+d["purpose"]).casefold() for w in BLOCKED):raise ValueError("descritor fora do escopo civil")
 x=d["link"];fields={"from_slug","from_version","out_name","to_slug","to_version","in_name","type","semantic","unit"}
 if not isinstance(x,dict) or set(x)!=fields or any(not _text(v,100) for v in x.values()) or x["from_slug"]==x["to_slug"] or any(not LABEL.fullmatch(x[k]) or any(w in x[k].casefold() for w in BLOCKED) for k in ("from_slug","to_slug")) or any(not re.fullmatch(r"\d+\.\d+\.\d+",x[k]) for k in ("from_version","to_version")) or x["type"] not in ("numero","inteiro","lista_numeros","texto","booleano"):raise ValueError("portas ou unidade semântica inválidas")
 return d
def plan_idea(ticket,descriptor,creative):
 base={"schema":"motriz-structural-idea-plan/1","idea_id":ticket["idea_id"],"candidate_id":ticket["candidate_id"],"ticket_sha256":digest(ticket),"motor_created":False,"code_read":False,"code_executed":False,"registered":False,"activated":False,"published":False,"factory_execution_claimed":False}
 if descriptor is None:
  body={**base,"status":"awaiting_semantic_contract","reason":"descritor autorizado não disponível: solicitar objetivo/portas/unidades/evidência; nenhum CAIN chamado","descriptor_sha256":None,"proposal":None,"cain_receipt":None,"factory_review_requests":[]}
  return {**body,"plan_sha256":digest(body)}
 d=validate_descriptor(descriptor);x=d["link"];ds=digest(d)
 if creative is None or not callable(getattr(creative,"suggest",None)) or not callable(getattr(creative,"inventory",None)):raise ValueError("provedor CAIN nativo indisponível")
 rows,typed,info=creative.inventory()
 def motor(slug,ver):
  rr=[r for r in rows if r.get("slug")==slug and r.get("versao_ativa")==ver and r.get("estado")=="ok"]
  tt=[t for t in typed if t.get("slug")==slug and t.get("version")==ver and t.get("public_meta") is True]
  if len(rr)!=1 or len(tt)!=1:raise ValueError("motor ativo/contrato não localizado")
  return tt[0]["ports"]
 a=motor(x["from_slug"],x["from_version"]);b=motor(x["to_slug"],x["to_version"])
 if {"name":x["out_name"],"type":x["type"]} not in a["saidas"] or {"name":x["in_name"],"type":x["type"]} not in b["entradas"]:raise ValueError("portas nativas incompatíveis")
 out=creative.suggest({"scope":d["scope"],"goal":d["goal"],"limit":12})
 if not isinstance(out,dict) or out.get("inventory",{}).get("catalog_sha256")!=info.get("catalog_sha256"):raise ValueError("catálogo alterado durante proposta")
 pairs=[]
 for r in out.get("proposals",[]):
  parents=r.get("parents",[])
  if r.get("family")=="review" and r.get("buildable") is False and r.get("provenance")=="live catalog typed port search" and [(z.get("slug"),z.get("version")) for z in parents]==[(x["from_slug"],x["from_version"]),(x["to_slug"],x["to_version"])] and r.get("fields")==[x["in_name"]]:pairs.append(r)
 if len(pairs)!=1:
  body={**base,"status":"abstained_no_exact_native_proposal","descriptor_sha256":ds,"proposal":None,"reason":"CAIN não retornou par estrutural exato; não inventar composição","cain_receipt":out.get("cain"),"factory_review_requests":[]}
  return {**body,"plan_sha256":digest(body)}
 q=pairs[0];gate=out.get("cain",{})
 # Verify native selection AST without executing unknown motor code. Reuse CAIN verifier from reviewed source.
 from .criativo import eval_ast
 if not isinstance(gate,dict) or not hashok(gate.get("receipt")) or any(eval_ast(gate.get("ast"),i)!=((128>>i)&1) for i in range(8)):raise ValueError("gate CAIN não reproduzível")
 # Recheck catalog snapshot after planner returned and compare selected native typed ports.
 _,_,after=creative.inventory()
 if after.get("catalog_sha256")!=info.get("catalog_sha256"):raise ValueError("catálogo mudou após proposta")
 reviews=[
 {"factory":"Regras","state":"requested_not_executed","input":{"purpose":d["purpose"],"conditions":"declare authorization, semantics and limitations","link":x},"expected":"conditions and disqualifying cases"},
 {"factory":"Formulas","state":"requested_not_executed","input":{"type":x["type"],"semantic":x["semantic"],"unit":x["unit"]},"expected":"unit invariants and no invented formula"},
 {"factory":"Receitas","state":"requested_not_executed","input":{"nodes":[x["from_slug"],x["to_slug"]],"edge":[x["out_name"],x["in_name"]],"ordering":"source before destination"},"expected":"typed DAG and explicit adapter; no run"},
 {"factory":"Metacognicao","state":"requested_not_executed","input":{"idea_id":ticket["idea_id"],"catalog_sha256":info["catalog_sha256"],"candidate":q["id"],"evidence":d["source_metadata_sha256"]},"expected":"counterexamples, duplicate review, acceptance or abstention"}]
 body={**base,"status":"proposal_for_review","descriptor_sha256":ds,"proposal":{"id":q["id"],"name":q["name"],"parents":q["parents"],"fields":q["fields"],"link":x,"scope":"native typed hypothesis; not verified semantic composition","buildable":False},"catalog_sha256":info["catalog_sha256"],"cain_receipt":gate,"factory_review_requests":reviews,"reason":"native CAIN gate and registered typed port pair verified; no execution or admission"}
 return {**body,"plan_sha256":digest(body)}
