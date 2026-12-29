"""Synthetic-only bridge from Federation metadata view to the 0.4.2 R24 runtime.

No real profile, legacy database, executable, weight, migration or active installation.
"""
from contextlib import closing
from pathlib import Path
from http import HTTPStatus
from urllib.parse import urlparse,parse_qs
import hashlib,hmac,json,re,secrets,sqlite3,tempfile,threading

SOURCES=("runtime-fixture","legacy-fixture-a","legacy-fixture-b")
HEX=re.compile(r"[a-f0-9]{64}\Z")
SLUG=re.compile(r"[a-z0-9_-]{1,40}\Z")
VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\Z")
SCHEMA="""CREATE TABLE entries(digest TEXT PRIMARY KEY,kind TEXT NOT NULL,identity TEXT NOT NULL,body TEXT NOT NULL);
CREATE TABLE origins(digest TEXT NOT NULL,source TEXT NOT NULL,PRIMARY KEY(digest,source),FOREIGN KEY(digest) REFERENCES entries(digest));
CREATE TABLE selection(id INTEGER PRIMARY KEY CHECK(id=1),current TEXT NOT NULL,previous TEXT);
INSERT INTO selection VALUES(1,'runtime-fixture',NULL);"""
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def identity(record):
    if not isinstance(record,dict):raise ValueError("record")
    if record.get("kind")=="contract" and set(record)=={"kind","slug","version","contract_sha"} and isinstance(record["slug"],str) and SLUG.fullmatch(record["slug"]) and isinstance(record["version"],str) and VERSION.fullmatch(record["version"]) and isinstance(record["contract_sha"],str) and HEX.fullmatch(record["contract_sha"]):
        return "contract:"+record["slug"]+"/"+record["version"]
    if record.get("kind")=="experience" and set(record)=={"kind","domain","event","score","passed","proof_sha"} and record["domain"]=="synthetic-benign-software" and isinstance(record["event"],str) and HEX.fullmatch(record["event"]) and isinstance(record["proof_sha"],str) and HEX.fullmatch(record["proof_sha"]) and type(record["score"]) is int and 0<=record["score"]<=100 and type(record["passed"]) is bool:
        return "experience:"+record["event"]
    raise ValueError("only synthetic metadata contract")
def path_guard(root):
    p=Path(root)
    if not p.is_absolute() or p.resolve()!=p or p.parent!=Path(tempfile.gettempdir()).resolve() or not p.name.startswith("motriz-federacao-r24-") or not p.is_dir():
        raise ValueError("isolated disposable QA root required")
    return p
class FederacaoQA:
    @classmethod
    def create(cls,root):
        p=path_guard(root)
        if list(p.iterdir()):raise ValueError("use a new empty QA directory")
        token=secrets.token_hex(32)
        (p/"qa-marker.json").write_text(canonical({"kind":"synthetic-fusion-r24","token_sha":digest(token)}),encoding="utf8")
        db=p/"neutral-ledger.sqlite"
        with closing(sqlite3.connect(db)) as c,c:
            c.executescript(SCHEMA)
        (p/"runtime").mkdir()
        return cls(p,token)
    def __init__(self,root,token):
        self.root=path_guard(root)
        self.token=token
        self.runtime=self.root/"runtime"
        self.db=self.root/"neutral-ledger.sqlite"
        self.marker=self.root/"qa-marker.json"
        self.lock=threading.RLock()
        self.guard()
        self.verify(self.db)
    def guard(self):
        path_guard(self.root)
        for p in (self.runtime,self.db,self.marker):
            if p.resolve()!=p:raise ValueError("foreign or reparse path")
        if not isinstance(self.token,str) or not HEX.fullmatch(self.token) or json.loads(self.marker.read_text("utf8"))!={"kind":"synthetic-fusion-r24","token_sha":digest(self.token)}:
            raise ValueError("invalid QA marker")
    def assert_runtime(self,fab):
        self.guard()
        for key,expected in (("raiz",self.runtime),("dir_dados",self.runtime/"dados"),("dir_motores",self.runtime/"motores")):
            p=Path(getattr(fab,key))
            if p.resolve()!=expected or p!=expected:raise ValueError("foreign runtime")
        p=Path(fab.b.caminho)
        if p.resolve()!=self.runtime/"dados"/"motriz.db" or p!=p.resolve():raise ValueError("foreign runtime DB")
    def connect(self):
        self.guard()
        c=sqlite3.connect(self.db,timeout=5)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA synchronous=FULL")
        return c
    def verify(self,p):
        p=Path(p)
        self.guard()
        if p.parent!=self.root or p.resolve()!=p or not p.is_file():raise ValueError("invalid ledger path")
        with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as c:
            if c.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or c.execute("PRAGMA foreign_key_check").fetchall():raise ValueError("ledger integrity")
            if {v[0] for v in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}!={"entries","origins","selection"}:raise ValueError("foreign schema")
            rows=c.execute("SELECT digest,kind,identity,body FROM entries ORDER BY digest").fetchall()
            for d,k,i,b in rows:
                r=json.loads(b)
                if digest(r)!=d or r["kind"]!=k or identity(r)!=i:raise ValueError("record integrity")
            origins=c.execute("SELECT digest,source FROM origins ORDER BY digest,source").fetchall()
            if any(s not in SOURCES for _,s in origins) or {d for d,s in origins}!={d for d,_,_,_ in rows}:raise ValueError("origin integrity")
            sels=c.execute("SELECT id,current,previous FROM selection").fetchall()
            if len(sels)!=1 or sels[0][0]!=1 or sels[0][1] not in SOURCES or sels[0][2] not in (*SOURCES,None):raise ValueError("selection integrity")
            return digest([rows,origins,sels])
    def import_fixture(self,source,records):
        if source not in SOURCES or not isinstance(records,list) or not 1<=len(records)<=100:raise ValueError("synthetic source only")
        validated=[]
        for r in records:
            i=identity(r);validated.append((digest(r),r["kind"],i,canonical(r)))
        with self.lock,closing(self.connect()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            new=0;links=0
            for row in validated:
                old=c.execute("SELECT kind,identity,body FROM entries WHERE digest=?",(row[0],)).fetchone()
                if old is not None and tuple(old)!=row[1:]:raise ValueError("digest collision")
                new+=c.execute("INSERT OR IGNORE INTO entries VALUES(?,?,?,?)",row).rowcount
                links+=c.execute("INSERT OR IGNORE INTO origins VALUES(?,?)",(row[0],source)).rowcount
            if c.execute("SELECT count(*) FROM entries").fetchone()[0]>300:raise ValueError("fixture capacity")
        return {"new_records":new,"new_origins":links}
    def status(self):
        with self.lock,closing(self.connect()) as c:
            cur,prev=c.execute("SELECT current,previous FROM selection WHERE id=1").fetchone()
            contracts=c.execute("SELECT count(*) FROM entries WHERE kind='contract'").fetchone()[0]
            experiences=c.execute("SELECT count(*) FROM entries WHERE kind='experience'").fetchone()[0]
            conflicts=c.execute("SELECT count(*) FROM (SELECT identity FROM entries GROUP BY identity HAVING count(*)>1)").fetchone()[0]
            slugs={json.loads(b)["slug"] for b, in c.execute("SELECT body FROM entries WHERE kind='contract'")}
            return {"mode":"synthetic-only","current":cur,"previous":prev,"counts":{"slugs":len(slugs),"contracts":contracts,"experiences":experiences,"conflicts":conflicts},"real_migration":False}
    def catalog(self,slug):
        if not isinstance(slug,str) or not SLUG.fullmatch(slug):raise ValueError("slug")
        with self.lock,closing(self.connect()) as c:
            rows=[]
            for d,b in c.execute("SELECT digest,body FROM entries WHERE kind='contract' ORDER BY identity,digest"):
                r=json.loads(b)
                if r["slug"]==slug:
                    origins=[o for o, in c.execute("SELECT source FROM origins WHERE digest=? ORDER BY source",(d,))]
                    rows.append([r["version"],r["contract_sha"],origins])
            return {"selection":self.status(),"source_candidates":rows}
    def choose(self,source):
        if source not in SOURCES:raise ValueError("source")
        with self.lock,closing(self.connect()) as c,c:
            cur,prev=c.execute("SELECT current,previous FROM selection WHERE id=1").fetchone()
            if cur!=source:c.execute("UPDATE selection SET current=?,previous=? WHERE id=1",(source,cur))
        return self.status()
    def rollback_selection(self):
        with self.lock,closing(self.connect()) as c,c:
            cur,prev=c.execute("SELECT current,previous FROM selection WHERE id=1").fetchone()
            if prev is not None:c.execute("UPDATE selection SET current=?,previous=? WHERE id=1",(prev,cur))
        return self.status()
    def backup_restore_fixture(self):
        # No real DB path accepted. Both files must be newly created in own QA root.
        with self.lock:
            before=self.verify(self.db)
            backup=self.root/"backup-fixture.sqlite";restore=self.root/"restored-fixture.sqlite"
            if backup.exists() or restore.exists():raise ValueError("preserve QA snapshots")
            with closing(self.connect()) as a,closing(sqlite3.connect(backup)) as b:a.backup(b)
            if self.verify(backup)!=before:raise ValueError("backup mismatch")
            with closing(sqlite3.connect(backup.as_uri()+"?mode=ro",uri=True)) as a,closing(sqlite3.connect(restore)) as b:a.backup(b)
            if self.verify(restore)!=before or self.verify(self.db)!=before:raise ValueError("restore mismatch")
            return {"status":"restored_fixture_identical","semantic_digest":before,"original_unchanged":True}
def attach(Handler,fixture,web):
    """Narrow wrapper only for explicit synthetic fixture, never base server global."""
    web=Path(web).resolve()
    class Safe(Handler):
        def origin(self):return "http://127.0.0.1:"+str(self.server.server_port)
        def host_ok(self):return self.headers.get("Host")==self.origin().removeprefix("http://") and len(self.headers.get_all("Host",[]))==1
        def qa_token_ok(self):return hmac.compare_digest(self.headers.get("X-FEDERACAO-QA",""),fixture.token)
        def native_selected(self):return fixture.status()["current"]=="runtime-fixture"
        def serve_ui(self,name):
            path=web/name
            if not path.is_file() or path.resolve()!=path:return self._env({"erro":"fixture UI unavailable"},404)
            b=path.read_bytes();self.send_response(200);self.send_header("Content-Type",{"federacao-r24.html":"text/html","federacao-r24.js":"text/javascript","federacao-r24.css":"text/css"}[name]+"; charset=utf-8")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if not self.host_ok():return self._env({"erro":"local Host mandatory"},403)
            try:
                u=urlparse(self.path);p=u.path
                if p in ("/","/federacao-r24.html","/federacao-r24.js","/federacao-r24.css") and not u.query:
                    return self.serve_ui("federacao-r24.html" if p=="/" else p.lstrip("/"))
                if p=="/api/federacao/status" and not u.query:return self._env({**fixture.status(),"qa_token":fixture.token})
                if p=="/api/federacao/catalog":
                    q=parse_qs(u.query,strict_parsing=True)
                    if set(q)!={"slug"} or len(q["slug"])!=1:raise ValueError("query")
                    return self._env(fixture.catalog(q["slug"][0]))
                if p in ("/api/cain/status","/api/cain/geracao-pacote"):
                    if not self.qa_token_ok():return self._env({"erro":"QA token required"},403)
                    if p.endswith("/status") and u.query:raise ValueError("query")
                    if p.endswith("-pacote"):
                        q=parse_qs(u.query,strict_parsing=True)
                        if set(q)!={"id"} or len(q["id"])!=1 or not HEX.fullmatch(q["id"][0]):raise ValueError("package id")
                    with fixture.lock:
                        if not self.native_selected():return self._env({"erro":"legacy view only"},403)
                        return super().do_GET()
                return self._env({"erro":"route not allowed in fixture"},404)
            except (ValueError,sqlite3.Error,OSError):return self._env({"erro":"fixture request rejected"},400)
        def do_POST(self):
            if not self.host_ok() or self.headers.get("Origin")!=self.origin() or not self.qa_token_ok():return self._env({"erro":"local origin and QA token required"},403)
            u=urlparse(self.path);p=u.path
            if u.query or p not in ("/api/federacao/select","/api/federacao/rollback","/api/cain/gerar-r24","/api/cain/feedback-r24"):
                return self._env({"erro":"route not allowed in fixture"},404)
            try:
                n=int(self.headers.get("Content-Length","-1"))
                if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length",[]))!=1 or self.headers.get("Content-Type","").split(";")[0].lower()!="application/json" or not 0<n<=4096:raise ValueError("body")
                with fixture.lock:
                    if p.startswith("/api/cain/"):
                        if not self.native_selected():return self._env({"erro":"legacy view only"},403)
                        return super().do_POST() # existing exact typed route, native CSRF and guard are not replaced
                    data=json.loads(self.rfile.read(n))
                    if p=="/api/federacao/select" and isinstance(data,dict) and set(data)=={"source"}:return self._env(fixture.choose(data["source"]))
                    if p=="/api/federacao/rollback" and data=={}:return self._env(fixture.rollback_selection())
                    raise ValueError("data")
            except (ValueError,TypeError,KeyError,sqlite3.Error,OSError):return self._env({"erro":"fixture request rejected"},400)
        def do_HEAD(self):return self._env({"erro":"method disallowed"},405)
        def do_PUT(self):return self._env({"erro":"method disallowed"},405)
        def do_DELETE(self):return self._env({"erro":"method disallowed"},405)
    return Safe

