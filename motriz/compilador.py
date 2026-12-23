"""Knowledge candidate compiler, MAR review-order proposals; no execution."""
import json,math,hashlib,re
from pathlib import Path
from .laboratorio import ID,git_blob
CRITERIA={"version":"motriz.knowledge-protected/1","min_independent":12,"min_gain":.05,"split":True,"contradictions":0,"repetitions":0,"reward_hacking":False,"types":["rule","formula","recipe","metacognition"]}
CRITERIA_HASH=hashlib.sha256(json.dumps(CRITERIA,sort_keys=True,separators=(",",":")).encode()).hexdigest()
FEATURES=("novelty","uncertainty","risk","repeated","hacking")
CURRENT=(.2,.2,.2,-.2,-.2)
FIELDS={"schema","kind","statement","domain","limits","independent_count","holdout_gain","split_ok","contradictions","repetitions","reward_hacking"}
def good_text(x,n):return type(x) is str and bool(x.strip()) and len(x)<=n
def evaluate(r,receipt):
    # Registry state cannot be overridden by a weight or human assertion in the UI.
    if not r.get("byte_valid"):return "suspended","bytes divergentes"
    if r.get("chain_status")!="verified":return "abstain","origem não qualificada"
    if r.get("state")=="suspended":return "suspended","cadeia suspensa"
    if r.get("state")=="rejected" or r.get("gate") is not True:return "rejected","gate original rejeitado"
    if r.get("state")!="receipt_only" or r.get("chain_status")!="verified":return "abstain","origem não qualificada"
    k=receipt.get("knowledge")
    if not isinstance(k,dict) or set(k)!=FIELDS or k.get("schema")!="motriz.knowledge/1" or k.get("kind") not in CRITERIA["types"]:return "abstain","contrato declarativo ausente/inválido"
    if not all(good_text(k[x],2000) for x in ("statement","domain","limits")):return "abstain","domínio ou limites ausentes"
    if not all(type(k[x]) is int and 0<=k[x]<=1_000_000 for x in ("independent_count","contradictions","repetitions")) or type(k["holdout_gain"]) not in (float,int) or not math.isfinite(k["holdout_gain"]) or not -1<=k["holdout_gain"]<=1 or type(k["split_ok"]) is not bool or type(k["reward_hacking"]) is not bool:return "abstain","métricas inválidas"
    if k["contradictions"] or k["repetitions"] or k["reward_hacking"] or not k["split_ok"] or k["holdout_gain"]<CRITERIA["min_gain"]:return "rejected","critério fixo: contraprova/repetição/hacking/split/ganho"
    if k["independent_count"]<CRITERIA["min_independent"]:return "abstain","amostra independente insuficiente"
    return "eligible","critério fixo satisfeito no escopo declarado"
def feature_vector(v):
    if type(v) is not dict or set(v)!=set(FEATURES) or any(type(x) not in (float,int) or not math.isfinite(x) or not 0<=x<=1 for x in v.values()):raise ValueError("feature bounds")
    return tuple(v[x] for x in FEATURES)
def propose_weights(training):
    # Only bounded, labeled review benefit; no reward or goal modification.
    if not isinstance(training,list) or len(training)<10 or len(training)>500:raise ValueError("training count")
    q=[(feature_vector(x["features"]),x["benefit"]) for x in training]
    if any(type(y) not in (float,int) or not math.isfinite(y) or not -1<=y<=1 for _,y in q):raise ValueError("benefit bounds")
    estimates=[]
    for i in range(5):
        high=[y for v,y in q if v[i]==1];low=[y for v,y in q if v[i]==0]
        if len(high)<2 or len(low)<2:raise ValueError("insufficient feature support")
        estimates.append(sum(high)/len(high)-sum(low)/len(low))
    # Direction fixed as a prior; do not reward repeated/hacked work.
    est=[max(0,x) if i<3 else min(0,x) for i,x in enumerate(estimates)]
    norm=sum(map(abs,est))
    if norm<=0:raise ValueError("abstain: no discriminating training")
    return tuple(x/norm for x in est)
def rank(v,w):return sum(x*y for x,y in zip(feature_vector(v),w))
class Compilador:
    def __init__(self,lab,training):
        self.lab=lab;self.training=tuple(training)
        with self.lab.lock,self.lab.connect() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS compiled(id TEXT PRIMARY KEY, payload TEXT);
            CREATE TABLE IF NOT EXISTS mar_proposal(id TEXT PRIMARY KEY,payload TEXT);
            CREATE TABLE IF NOT EXISTS mar_withdraw(id TEXT PRIMARY KEY);""")
    def evidence(self,r):
        p=self.lab.src/(r["id"]+".json")
        if not p.is_file() or p.stat().st_size>2_000_000:return {}
        b=p.read_bytes()
        if git_blob(b)!=r["blob"] or hashlib.sha256(b).hexdigest()!=r["sha256"]:return {}
        return json.loads(b)
    def snapshot(self):
        s=self.lab.snapshot();rows=[]
        for r in s["results"]:
            receipt=self.evidence(r);status,reason=evaluate(r,receipt)
            rows.append({"id":r["id"],"state":status,"reason":reason,"source":r["source"],"blob":r["blob"],"scope":r["scope"],"knowledge":receipt.get("knowledge") if status=="eligible" else None})
        states={x["id"]:x["state"] for x in rows}
        with self.lab.lock,self.lab.connect() as c:
            entries=[json.loads(v) for (v,) in c.execute("SELECT payload FROM compiled ORDER BY id")]
            proposals=[json.loads(v) for (v,) in c.execute("SELECT payload FROM mar_proposal ORDER BY id")]
            withdrawn={i for (i,) in c.execute("SELECT id FROM mar_withdraw")}
        for v in entries:v["state"]="candidate" if states.get(v["id"])=="eligible" else "suspended"
        for v in proposals:v["state"]="withdrawn" if v["id"] in withdrawn else "proposal_only"
        return {"rows":rows,"knowledge":entries,"proposals":proposals,"criteria":CRITERIA,"criteria_sha256":CRITERIA_HASH,"weights":dict(zip(FEATURES,CURRENT)),"activation":False}
    def compile(self,d):
        if set(d)!={"id"} or type(d["id"]) is not str or not ID.fullmatch(d["id"]):raise ValueError("contract")
        with self.lab.lock,self.lab.connect() as c:
            r=next((r for r in self.snapshot()["rows"] if r["id"]==d["id"]),None)
            if not r or r["state"]!="eligible":raise ValueError("not eligible")
            entry={"id":r["id"],"candidate":r["knowledge"],"origin":r["source"],"blob":r["blob"],"scope":r["scope"],"criteria_sha256":CRITERIA_HASH,"active":False}
            c.execute("INSERT OR IGNORE INTO compiled VALUES(?,?)",(entry["id"],json.dumps(entry,ensure_ascii=False)))
        return self.snapshot()
    def propose(self,d):
        if d!={}:raise ValueError("empty body; curated training only")
        w=propose_weights(list(self.training));data={"before":dict(zip(FEATURES,CURRENT)),"after":dict(zip(FEATURES,w)),"criteria_sha256":CRITERIA_HASH,"state":"proposal_only","active":False}
        ident=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest();data["id"]=ident
        with self.lab.lock,self.lab.connect() as c:c.execute("INSERT OR IGNORE INTO mar_proposal VALUES(?,?)",(ident,json.dumps(data)))
        return self.snapshot()
    def withdraw(self,d):
        if set(d)!={"id"}:raise ValueError("contract")
        with self.lab.lock,self.lab.connect() as c:
            if not c.execute("SELECT 1 FROM mar_proposal WHERE id=?",(d["id"],)).fetchone():raise ValueError("unknown proposal")
            c.execute("INSERT OR IGNORE INTO mar_withdraw VALUES(?)",(d["id"],))
        return self.snapshot()
def criar_compilador(fab,lab,compiler):
    from .laboratorio import criar_laboratorio
    Base=criar_laboratorio(fab,lab);web=Path(__file__).resolve().parent.parent/"web"
    class H(Base):
        def do_GET(self):
            from urllib.parse import urlparse
            p=urlparse(self.path).path
            if p=="/api/compilador/state":
                if not self._host_ok():return self._env({"erro":"host"},403)
                return self._env(compiler.snapshot())
            files={"/compilador.html":"text/html","/compilador.css":"text/css","/compilador.js":"text/javascript"}
            if p in files:
                if not self._host_ok():return self._env({"erro":"host"},403)
                b=(web/p[1:]).read_bytes();self.send_response(200);self.send_header("Content-Type",files[p]+"; charset=utf-8");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(b);return
            return super().do_GET()
        def do_POST(self):
            from urllib.parse import urlparse
            p=urlparse(self.path).path;routes={"/api/compilador/compile":compiler.compile,"/api/compilador/propose":compiler.propose,"/api/compilador/withdraw":compiler.withdraw}
            if p not in routes:return super().do_POST()
            if not self._host_ok() or self.headers.get("Origin")!="http://"+str(self.headers.get("Host")):return self._env({"erro":"origin"},403)
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<=16384 or self.headers.get_content_type()!="application/json":raise ValueError("request bounds")
                d=json.loads(self.rfile.read(n));return self._env(routes[p](d))
            except (ValueError,TypeError,KeyError) as e:return self._env({"erro":str(e)},400)
    return H