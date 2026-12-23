"""Opt-in MOTRIZ registry: no execution, promotion or access to production."""
import hashlib,json,re,sqlite3,threading
from pathlib import Path
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
SHA=re.compile(r"[0-9a-f]{64}\Z")
def git_blob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def valid(s,limit):
    if type(s) is not str or not s.strip() or len(s)>limit:raise ValueError("texto inválido")
    return s.strip()
class Laboratorio:
    def __init__(self,db,evidence_dir,manifest):
        self.db=Path(db).resolve();self.src=Path(evidence_dir).resolve();self.manifest=tuple(manifest);self.lock=threading.RLock()
        if self.db.exists() and not self.db.is_file():raise ValueError("registro inválido")
        with self.connect() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS hypothesis(id TEXT PRIMARY KEY, title TEXT, criterion TEXT, deps TEXT, holdout TEXT);
            CREATE TABLE IF NOT EXISTS invalidation(seq INTEGER PRIMARY KEY, id TEXT, reason TEXT);
            CREATE TABLE IF NOT EXISTS verified(id TEXT PRIMARY KEY, blob TEXT, sha256 TEXT, result TEXT);""")
    def connect(self):return sqlite3.connect(self.db)
    def verify(self):
        with self.lock,self.connect() as c:
            for m in self.manifest:
                ident=m["id"]
                if not ID.fullmatch(ident):raise ValueError("ID manifesto")
                p=self.src/(ident+".json")
                if not p.is_file():continue
                b=p.read_bytes()
                if len(b)>2_000_000 or git_blob(b)!=m["blob"] or hashlib.sha256(b).hexdigest()!=m["sha256"]:continue
                v=json.loads(b)
                gate=v.get(m.get("gate_field","gate"))
                if type(gate) is not bool or type(v.get("checks")) is not dict:continue
                # Byte integrity is not scientific adjudication, nor chain verification.
                r={"gate":gate,"scope":v.get("scope",""),"checks":v["checks"],"metrics":v.get("metrics",{}),"source":m["source"],"deps":m.get("dependencies",[]),"chain_status":m.get("chain_status","unknown")}
                c.execute("INSERT OR IGNORE INTO verified VALUES(?,?,?,?)",(ident,m["blob"],m["sha256"],json.dumps(r,ensure_ascii=False)))
        return self.snapshot()
    def snapshot(self):
        with self.lock,self.connect() as c:
            hs=[{"id":i,"title":t,"criterion":k,"dependencies":json.loads(d),"holdout":h,"state":"frozen"} for i,t,k,d,h in c.execute("SELECT * FROM hypothesis ORDER BY id")]
            rs=[{"id":i,"blob":b,"sha256":s,**json.loads(v)} for i,b,s,v in c.execute("SELECT * FROM verified ORDER BY id")]
            # Revalidate evidence each read; missing/altered content invalidates without claiming deletion.
            missing=set()
            for r in rs:
                p=self.src/(r["id"]+".json")
                if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=r["sha256"]:missing.add(r["id"])
            keys={r["id"] for r in rs}|{h["id"] for h in hs}
            reasons={}
            for ident,reason in c.execute("SELECT id,reason FROM invalidation ORDER BY seq"):reasons[ident]=reason
            for ident in missing:reasons[ident]="recibo ausente ou bytes divergentes"
            for r in rs:
                if r["chain_status"]!="verified":reasons.setdefault(r["id"],"cadeia não homologada / "+r["chain_status"])
                if not r["gate"]:reasons.setdefault(r["id"],"gate rejeitado")
                for dep in r["deps"]:
                    if dep not in keys:reasons.setdefault(r["id"],"dependência ausente: "+dep)
            for h in hs:
                for dep in h["dependencies"]:
                    if dep not in keys:reasons.setdefault(h["id"],"dependência ausente: "+dep)
            deps={r["id"]:r["deps"] for r in rs}|{h["id"]:h["dependencies"] for h in hs}
            changed=True
            while changed:
                changed=False
                for ident,dd in deps.items():
                    if ident in reasons:continue
                    bad=next((x for x in dd if x in reasons),None)
                    if bad:reasons[ident]="dependente de "+bad;changed=True
            for h in hs:
                if h["id"] in reasons:h["state"]="suspended"
            for r in rs:r["state"]="rejected" if not r["gate"] else ("suspended" if r["id"] in reasons else "receipt_only");r["byte_valid"]=r["id"] not in missing
            return {"hypotheses":hs,"results":rs,"invalidations":reasons,"activation":False,"scope":"academic synthetic evidence registry; no execution"}
    def freeze(self,d):
        if set(d)!={"id","title","criterion","dependencies","holdout"}:raise ValueError("contract")
        i=valid(d["id"],64);t=valid(d["title"],160);k=valid(d["criterion"],2000);h=valid(d["holdout"],64);deps=d["dependencies"]
        if not ID.fullmatch(i) or not SHA.fullmatch(h) or type(deps) is not list or len(deps)>20 or not all(type(x) is str and ID.fullmatch(x) for x in deps) or i in deps or len(set(deps))!=len(deps):raise ValueError("invalid registration")
        with self.lock,self.connect() as c:
            state=self.snapshot();known={x["id"] for x in state["hypotheses"]+state["results"]}
            if i in known or i in {m["id"] for m in self.manifest} or any(x not in known for x in deps):raise ValueError("duplicate or unknown prerequisite")
            c.execute("INSERT INTO hypothesis VALUES(?,?,?,?,?)",(i,t,k,json.dumps(deps),h))
        return self.snapshot()
    def invalidate(self,d):
        if set(d)!={"id","reason"}:raise ValueError("contract")
        i=valid(d["id"],64);reason=valid(d["reason"],500)
        with self.lock,self.connect() as c:
            state=self.snapshot()
            if i not in {r["id"] for r in state["results"]+state["hypotheses"]}:raise ValueError("unknown record")
            c.execute("INSERT INTO invalidation(id,reason) VALUES(?,?)",(i,reason))
        return self.snapshot()
def criar_laboratorio(fab,lab):
    """Explicit alternate handler; native criar(fab) remains unchanged."""
    from .servidor import criar
    Base=criar(fab)
    web=Path(__file__).resolve().parent.parent/"web"
    class H(Base):
        def do_GET(self):
            from urllib.parse import urlparse
            path=urlparse(self.path).path
            if path=="/api/laboratorio/state":
                if not self._host_ok():return self._env({"erro":"host"},403)
                return self._env(lab.snapshot())
            files={"/laboratorio.html":"text/html","/laboratorio.css":"text/css","/laboratorio.js":"text/javascript"}
            if path in files:
                if not self._host_ok():return self._env({"erro":"host"},403)
                b=(web/path[1:]).read_bytes()
                self.send_response(200);self.send_header("Content-Type",files[path]+"; charset=utf-8");self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(b);return
            return super().do_GET()
        def do_POST(self):
            from urllib.parse import urlparse
            p=urlparse(self.path).path
            handlers={"/api/laboratorio/freeze":lab.freeze,"/api/laboratorio/verify":lambda d:lab.verify() if not d else (_ for _ in ()).throw(ValueError("empty body")),"/api/laboratorio/invalidate":lab.invalidate}
            if p not in handlers:return self._env({"erro":"laboratório: alterações do MOTRIZ proibidas"},403)
            if not self._host_ok() or self.headers.get("Origin")!=("http://"+str(self.headers.get("Host"))):return self._env({"erro":"origin"},403)
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<=16384 or self.headers.get_content_type()!="application/json":raise ValueError("request bounds")
                d=json.loads(self.rfile.read(n));return self._env(handlers[p](d))
            except (ValueError,TypeError,sqlite3.Error,json.JSONDecodeError) as e:return self._env({"erro":str(e)},400)
    return H