"""R1 candidate: read-only native catalogue/proof triage; no motor execution or promotion."""
import hashlib,json,math,sqlite3,time,sys
from pathlib import Path
from . import contrato as native
from .prioridade_neural import SAFE
from .mlp_reference import MLPReference

ROOT=Path(__file__).resolve().parent/"cognitive_factories"
NATIVE_REF="f99cc73568849853fe97b300a52f4841d72515d7"
NATIVE_PINS={'mlp_reference.py': '03bbd0a08b8e81b6d0b76f6ae0c940bde8537275ed74a97e4aab5badf32d4a72', 'prioridade_neural.py': '702c96a15517e1d241a2fe75fbb2ad68a18fa01c4f14ac445470ded56efd0935', 'contrato.py': '15bfb9b398cf0c288b954c76b08397901f66c75bbc2ae8aaed70bd3d62ad5465', 'banco.py': '4188dce5e09da915f353f816c3b433000a2e4814c55180481f565f99cb1c1948'}
for name,sha in NATIVE_PINS.items():
    assert hashlib.sha256((ROOT.parent/name).read_bytes()).hexdigest()==sha, name
PINS_SHA="9afb2c2a2779dd04ea9afc4b691ea0731422afd1db1f925834649d78ff57e985"
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def file_sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert file_sha(ROOT/"factory-pins.json")==PINS_SHA
PIN=json.loads((ROOT/"factory-pins.json").read_text())
for item in PIN["sources"]:
    p=ROOT/item["name"]
    assert file_sha(p)==item["sha256"],item["name"]
for name in ("receita","formula","regras","meta"):sys.path.insert(0,str(ROOT/"factories"/name))
from receitas_v32 import grafo_receita
from receitas_v31 import conformidade
from engine import compile_expr,metrics
from mre import MotorRegras,Regra,Observacao,valor_fato,Verdade
import evolucao as meta

OPS=("identidade_catalogo","contrato_nativo","recibo_nativo")
EDGE=[[OPS[0],OPS[1]],[OPS[1],OPS[2]]]
ORDER_PRE=["metacognition_plan","rule_gate","formula_evaluate_or_skip","recipe_graph"]
ORDER_FINAL=["recipe_conformity_or_skip","rule_gate","metacognition_validate/assertion_or_reflect"]
VALID_PARTITIONS={"train","validation","holdout","review"}
FEATURES=("inputs","outputs","params","examples","versions","age")
def gate(action,facts):
    obs=[Observacao(k,v,"motriz-read-only-native") for k,v in sorted(facts.items())]
    if any(type(v) not in (bool,type(None)) for v in facts.values()):raise ValueError("fact type")
    r=Regra("motriz-"+action,(tuple((k,True) for k in sorted(facts)),),"permitir:"+action,1,"validado")
    m=MotorRegras();m.autorizar(r)
    return m.decidir([r],obs,action),{k:str(valor_fato(obs,k)) for k in facts}

def read_scope(path):
    data=json.loads(Path(path).read_text())
    if set(data)!={"schema","revision","allowed"} or data["schema"]!="motriz.cognitive.scope/1" or type(data["revision"]) is not int or data["revision"]<1:raise ValueError("scope")
    out={}
    for x in data["allowed"]:
        if set(x)!={"project","slug","version","contract_sha","partition"} or x["project"].casefold() not in SAFE or x["partition"] not in VALID_PARTITIONS or len(x["contract_sha"])!=64:raise ValueError("scope entry")
        key=tuple(x[k] for k in ("project","slug","version"))
        if key in out:raise ValueError("duplicate scope")
        out[key]=x
    return data["revision"],out,digest(data)
def typed(c,side):
    rows=c[side]
    if len(rows)>64 or any(not isinstance(r,dict) or not isinstance(r.get("nome"),str) or not r["nome"] or r.get("tipo") not in native.TIPOS for r in rows):raise ValueError("typed contract required")
    out=tuple((r["nome"],r["tipo"]) for r in rows)
    if len({x[0] for x in out})!=len(out):raise ValueError("duplicate typed name")
    return out
def _num(n,cap):return min(1.,max(0.,float(n)/cap))
def native_snapshot(conn,scope,key):
    if key not in scope:return {"state":"out_of_scope","source_digest":None,"revision":None}
    project,slug,version=key; allowed=scope[key]
    row=conn.execute("""SELECT m.programa,m.slug,v.versao,v.contrato,v.criado
                       FROM motores m JOIN versoes v ON v.slug=m.slug
                       WHERE m.programa=? AND m.slug=? AND v.versao=?""",key).fetchone()
    if not row:return {"state":"unknown","source_digest":None,"revision":None}
    trace=[OPS[0]]
    try:
        c=json.loads(row[3]);cs=digest(c)
        if cs!=allowed["contract_sha"]:return {"state":"contract_changed","source_digest":None,"revision":None}
        errs=native.validar(c); ins=typed(c,"entradas"); outs=typed(c,"saidas")
        ok=not errs;trace.append(OPS[1])
    except (TypeError,ValueError,KeyError,AttributeError):return {"state":"contract_invalid","source_digest":None,"revision":None}
    proof=conn.execute("""SELECT id,quando,resultado,aprovado FROM provas WHERE slug=? AND versao=? ORDER BY quando DESC,id DESC LIMIT 1""",(slug,version)).fetchone()
    trace.append(OPS[2]); verdict=None; result_digest=None; revision=0; age=0
    if proof:
        revision=int(proof[0])
        try:
            payload=json.loads(proof[2]);v=proof[3]
            if type(v) is int and v in (0,1) and type(payload.get("aprovado")) is bool and payload["aprovado"]==bool(v) and proof[1]>=row[4]:
                verdict=bool(v);result_digest=digest(payload);age=max(0,proof[1]-row[4])
        except (TypeError,ValueError,AttributeError):pass
    n=conn.execute("SELECT count(*) FROM versoes WHERE slug=? AND criado<=?",(slug,proof[1] if proof else row[4])).fetchone()[0]
    x=dict(zip(FEATURES,(_num(len(ins),12),_num(len(outs),12),_num(len(c.get("parametros",[])),12),_num(len(c.get("exemplos",[])),24),_num(n,12),_num(math.log1p(age/3600),8))))
    src=digest({"identity":key,"contract":cs,"proof":result_digest,"revision":revision,"verdict":verdict,"native_contract_valid":ok})
    return {"state":"observed","source_digest":src,"revision":revision,"contract_valid":ok,"native_verdict":verdict,"result_digest":result_digest,"trace":trace,"inputs":ins,"outputs":outs,"features":x,"partition":allowed["partition"],"proof_id":digest([key,revision,result_digest])}
def model_state(m):return {"n":m.n,"W":m.W,"hb":m.hb,"out":m.out,"b":m.b}
def model_load(raw):
    m=MLPReference()
    if raw:
        v=json.loads(raw);assert v["n"]==12 and len(v["hb"])==12 and len(v["out"])==12 and all(len(w)==12 for w in v["W"].values())
        m.W=v["W"];m.hb=v["hb"];m.out=v["out"];m.b=v["b"]
    return m

class Cognitive:
    def __init__(self,native_conn,scope_file,sidecar):
        self.native=native_conn
        if self.native.execute("PRAGMA query_only").fetchone()[0]!=1:raise ValueError("native connection must be query_only")
        self.revision,self.scope,self.scope_digest=read_scope(scope_file)
        path=Path(sidecar)
        if path.is_symlink() or path.name!="cognitive-r2.sqlite":raise ValueError("separate sidecar required")
        self.db=sqlite3.connect(path);self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS preflight(key TEXT PRIMARY KEY,receipt TEXT);
        CREATE TABLE IF NOT EXISTS ledger(id TEXT PRIMARY KEY,identity TEXT,receipt TEXT,partition TEXT,approved INTEGER,label INTEGER,features TEXT);
        CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY,identity TEXT,weight REAL,x REAL,y REAL,z REAL,inputs TEXT,outputs TEXT,source_digest TEXT,revision INTEGER,active INTEGER);
        CREATE TABLE IF NOT EXISTS edges(src TEXT,dst TEXT,kind TEXT,PRIMARY KEY(src,dst,kind));
        CREATE TABLE IF NOT EXISTS queue(key TEXT PRIMARY KEY,request TEXT,status TEXT,receipt TEXT,lease REAL,owner TEXT);
        CREATE TABLE IF NOT EXISTS model(id INT PRIMARY KEY CHECK(id=1),state TEXT,updates INT);
        CREATE TABLE IF NOT EXISTS meta_scope(id INT PRIMARY KEY CHECK(id=1),revision INT,digest TEXT);
        CREATE TABLE IF NOT EXISTS latest(identity TEXT PRIMARY KEY,revision INTEGER,source_digest TEXT);""")
        prev=self.db.execute("SELECT revision,digest FROM meta_scope").fetchone()
        if prev and (prev[0]!=self.revision or prev[1]!=self.scope_digest):raise ValueError("scope revision changed; new sidecar required")
        self.db.execute("INSERT OR IGNORE INTO meta_scope VALUES(1,?,?)",(self.revision,self.scope_digest));meta.setup(self.db)
        # R2 development sidecar migration: only recover exact current receipts, never retrain.
        if not self.db.execute("SELECT count(*) FROM latest").fetchone()[0]:
            for row in self.db.execute("SELECT identity,receipt FROM ledger ORDER BY rowid").fetchall():
                identity=row[0];r=json.loads(row[1]);snap=self.snapshot(json.loads(identity))
                if snap["state"]!="observed" or snap["revision"]!=r["revision"] or snap["result_digest"]!=r["resultDigest"]:
                    self.db.rollback();raise ValueError("legacy receipt drift: migration refused")
                self.db.execute("INSERT OR REPLACE INTO latest VALUES(?,?,?)",(identity,snap["revision"],snap["source_digest"]))
        self.db.commit()
    def close(self):self.db.close()
    def snapshot(self,key):return native_snapshot(self.native,self.scope,tuple(key))
    def request(self,key):
        s=self.snapshot(key)
        return {"identity":list(key),"source_digest":s["source_digest"],"revision":s["revision"],"operation":"catalog_receipt","scope":self.scope_digest}
    def model(self):
        r=self.db.execute("SELECT state,updates FROM model WHERE id=1").fetchone()
        return model_load(r[0] if r else None),r[1] if r else 0
    def preflight(self,req,snap):
        key=digest([PINS_SHA,self.scope_digest,req,list(OPS),EDGE])
        old=self.db.execute("SELECT receipt FROM preflight WHERE key=?",(key,)).fetchone()
        if old:return json.loads(old[0]),True
        plan=meta.choose_recipe(limited=True)
        if not meta.validate(plan["escolhida"]["passos"])[0]:raise ValueError("canonical plan rejected")
        decision,known=gate("admit",{"scope":True,"read_only":True,"typed":True,"source_exact":True})
        if decision!="permitido":raise ValueError("canonical admission denied")
        a,b=len(snap["inputs"]),len(snap["outputs"]);values=compile_expr("a+b",["a","b"])([[a,b]])
        metric=metrics(values,[a+b],1e-12,1e-12)
        if metric["acerto"]!=1 or metric["invalidos"]!=0:raise ValueError("formula mismatch")
        g=grafo_receita({"nos":list(OPS),"arestas":EDGE})
        if g["ordem"]!=list(OPS):raise ValueError("recipe order")
        receipt={"key":key,"revision":req["revision"],"stages":ORDER_PRE,"perStep":{"plan":plan["escolhida"],"rule":known,"formula":{"operation":"typed_port_count","metric":metric}},"order":ORDER_PRE,"steps":list(OPS),"factory_revision":PIN["factory_revision"]}
        self.db.execute("INSERT OR IGNORE INTO preflight VALUES(?,?)",(key,canonical(receipt)));self.db.commit();return receipt,False
    def run(self,req):
        if set(req)!={"identity","source_digest","revision","operation","scope"} or req["operation"]!="catalog_receipt" or req["scope"]!=self.scope_digest or not isinstance(req["identity"],list) or len(req["identity"])!=3:raise ValueError("typed request")
        key=tuple(req["identity"]);snap=self.snapshot(key)
        if snap["state"]!="observed" or req["source_digest"]!=snap["source_digest"] or req["revision"]!=snap["revision"]:
            return {"state":"abstain","reason":snap["state"] if snap["state"]!="observed" else "stale_source","approved":False,"graph_written":False}
        pre,hit=self.preflight(req,snap)
        # Always fresh native snapshot, including warm reuse; exact proof id alone is insufficient.
        fresh=self.snapshot(key)
        if fresh!=snap:return {"state":"abstain","reason":"source_changed_during_read","approved":False,"graph_written":False}
        pid=digest([fresh["proof_id"],fresh["source_digest"],self.scope_digest])
        self.db.execute("BEGIN IMMEDIATE")
        try:
            latest=self.db.execute("SELECT revision,source_digest FROM latest WHERE identity=?",(canonical(key),)).fetchone()
            if latest and (fresh["revision"]<latest[0] or fresh["revision"]==latest[0] and fresh["source_digest"]!=latest[1]):
                self.db.commit();return {"state":"abstain","reason":"nonmonotonic_or_tampered_revision","approved":False,"graph_written":False}
            prior=self.db.execute("SELECT receipt FROM ledger WHERE id=?",(pid,)).fetchone()
            if prior:
                self.db.commit();r=json.loads(prior[0]);return {**r,"reused":True,"cache_hit":hit,"native_fresh":True,"graph_written":False}
            cf=conformidade({"variantes":[list(OPS)],"observado":fresh["trace"]})
            status,facts=gate("final",{"native_contract_valid":fresh["contract_valid"],"native_proof":fresh["native_verdict"],"native_trace":cf["conforme"],"source_exact":True})
            approved=status=="permitido";label=fresh["native_verdict"]
            m,u=self.model();pred=m.probability(fresh["features"])
            r={"state":"audited","proof_id":pid,"revision":fresh["revision"],"preflightKey":pre["key"],"approved":approved,"resultDigest":fresh["result_digest"],"stages":ORDER_FINAL,"rule":status,"truth":facts,"native_fresh":True,"partition":fresh["partition"],"native_label":label,"neural_advisory":pred,"neural_updates_before":u,"reused":False,"cache_hit":hit,"graph_written":False,"promoted":False}
            node=digest(key)
            if approved and fresh["partition"] in ("train","review"):
                meta.assertion(self.db,pid,"native_catalog_receipt_verified",True,0,None,"motriz-candidate")
                x=fresh["features"];old=self.db.execute("SELECT weight,x,y,z FROM nodes WHERE id=?",(node,)).fetchone();w=1.+x["examples"]
                xyz=[x["inputs"],x["outputs"],x["versions"]]
                if old:
                    xyz=[(old[0]*old[i+1]+w*xyz[i])/(old[0]+w) for i in range(3)];w+=old[0]
                self.db.execute("INSERT OR REPLACE INTO nodes VALUES(?,?,?,?,?,?,?,?,?,?,1)",(node,canonical(key),w,*xyz,canonical(fresh["inputs"]),canonical(fresh["outputs"]),fresh["source_digest"],fresh["revision"]))
                self.db.execute("DELETE FROM edges WHERE src=? OR dst=?",(node,node))
                r["graph_written"]=True
                for other in self.db.execute("SELECT id,inputs,outputs FROM nodes WHERE id<>? AND active=1",(node,)).fetchall():
                    for a,b,outs,ins in ((node,other["id"],fresh["outputs"],json.loads(other["inputs"])),(other["id"],node,json.loads(other["outputs"]),fresh["inputs"])):
                        oo=set(map(tuple,outs));ii=set(map(tuple,ins))
                        if ii and ii<=oo and all(t!="qualquer" for _,t in ii):
                            self.db.execute("INSERT OR IGNORE INTO edges VALUES(?,?,?)",(a,b,"typed_compatible_not_executed"))
            elif not approved and fresh["partition"] in ("train","review"):
                meta.reflect(self.db,"catalog_receipt","motriz-candidate",{"proof":pid,"decision":status})
                self.db.execute("UPDATE nodes SET active=0 WHERE id=? AND revision<=?",(node,fresh["revision"]))
            if fresh["partition"]=="train" and type(label) is bool:
                m.learn(fresh["features"],int(label));u+=1
                self.db.execute("INSERT OR REPLACE INTO model VALUES(1,?,?)",(canonical(model_state(m)),u))
            r["neural_updates_after"]=u
            r["metacognition_validation"]=meta.validate(meta.choose_recipe(limited=True)["escolhida"]["passos"])[0]
            self.db.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?,?)",(pid,canonical(key),canonical(r),fresh["partition"],int(approved),None if label is None else int(label),canonical(fresh["features"])))
            self.db.execute("INSERT OR REPLACE INTO latest VALUES(?,?,?)",(canonical(key),fresh["revision"],fresh["source_digest"]))
            self.db.commit();return r
        except Exception:
            self.db.rollback();raise
    def enqueue(self,req):
        key=digest(req)
        with self.db:self.db.execute("INSERT OR IGNORE INTO queue VALUES(?,?,'pending',NULL,NULL,NULL)",(key,canonical(req)))
        return key
    def pulse(self,limit=8):
        if type(limit) is not int or not 1<=limit<=16:raise ValueError("bounded pulse")
        out=[];owner=hashlib.sha256(str(time.time_ns()).encode()).hexdigest()
        for _ in range(limit):
            self.db.execute("BEGIN IMMEDIATE")
            try:
                now=time.time()
                row=self.db.execute("SELECT key,request FROM queue WHERE status='pending' OR (status='running' AND lease<?) ORDER BY rowid LIMIT 1",(now,)).fetchone()
                if row is None:self.db.commit();break
                self.db.execute("UPDATE queue SET status='running',lease=?,owner=? WHERE key=?",(now+120,owner,row[0]));self.db.commit()
            except Exception:self.db.rollback();raise
            try:r=self.run(json.loads(row[1]))
            except (ValueError,TypeError,KeyError):r={"state":"abstain","reason":"invalid_request","approved":False,"graph_written":False}
            with self.db:self.db.execute("UPDATE queue SET status='done',receipt=?,lease=NULL,owner=NULL WHERE key=? AND owner=?",(canonical(r),row[0],owner))
            out.append(r)
        return out
    def current(self,row):
        if not row or not row["active"]:return False
        s=self.snapshot(json.loads(row["identity"]))
        return s["state"]=="observed" and s["native_verdict"] is True and s["contract_valid"] and s["revision"]==row["revision"] and s["source_digest"]==row["source_digest"]
    def retrieve(self,xyz,limit=5):
        if len(xyz)!=3 or any(type(x) not in (float,int) or not math.isfinite(x) or not 0<=x<=1 for x in xyz) or type(limit) is not int or not 1<=limit<=16:raise ValueError("xyz")
        rows=[dict(r) for r in self.db.execute("SELECT * FROM nodes WHERE active=1") if self.current(r)]
        # Exact complete candidate list; weighted rank is advisory, never skips evidence.
        return sorted(rows,key=lambda r:(sum((r[k]-v)**2 for k,v in zip(("x","y","z"),xyz))/(1+r["weight"]),r["id"]))[:limit]
    def compose(self,first,second):
        if first==second:return {"state":"abstain","reason":"cycle"}
        a,b=[self.db.execute("SELECT * FROM nodes WHERE id=?",(x,)).fetchone() for x in (first,second)]
        if not self.current(a) or not self.current(b):return {"state":"abstain","reason":"unverified_node"}
        out=set(map(tuple,json.loads(a["outputs"])));ins=set(map(tuple,json.loads(b["inputs"])))
        if not ins or not ins<=out or any(t=="qualquer" for _,t in ins):return {"state":"abstain","reason":"typed_mismatch"}
        return {"state":"proposal_only","graph":grafo_receita({"nos":[first,second],"arestas":[[first,second]]}),"executed":False,"promoted":False}
    def status(self):
        return {**{k:self.db.execute("SELECT count(*) FROM "+k).fetchone()[0] for k in ("ledger","nodes","edges","preflight","queue")},"updates":self.model()[1],"authority":"native read-only","promoted":False,"factory_revision":PIN["factory_revision"]}

