"""Source-only, synthetic QA for the 0.5.1 launcher profile boundary.
No motriz or federation_host import. No production BASE override.
Only a locally generated metadata catalog, loopback GET; no execution/mutation route.
"""
from pathlib import Path
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import hashlib, json, os, re, sqlite3, sys, tempfile, threading, urllib.request, urllib.error

SCHEMA="motriz-fusion-qa-profile/1"
DOMAIN="synthetic-metadata-only"
MARKER="profile.json"
DB="qa-catalog.sqlite"
FIXTURES=(
    ("qa-eco","1.0",hashlib.sha256(b"synthetic ECO contract 1").hexdigest(),["fixture"]),
    ("qa-metronomo","1.0",hashlib.sha256(b"synthetic metronome contract 1").hexdigest(),["fixture"]),
    ("qa-metronomo","2.0",hashlib.sha256(b"synthetic metronome contract 2").hexdigest(),["fixture"]),
)
REAL_BASE=Path.home()/"Documents"/"GitHub"/"MOTRIZ-fusao-staging-20261222"

def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def disjoint(a,b):
    return a!=b and a not in b.parents and b not in a.parents

def guarded_profile(raw, sandbox_parent, real_base=REAL_BASE):
    raw=Path(raw)
    if not raw.is_absolute():raise ValueError("absolute QA profile required")
    if raw.is_symlink() or (hasattr(raw,"is_junction") and raw.is_junction()):raise ValueError("profile link refused")
    root=raw.resolve(strict=True);parent=Path(sandbox_parent).resolve(strict=True);real=Path(real_base).resolve()
    if root.parent!=parent or not root.name.startswith("motriz-fixture-"):raise ValueError("not newly allocated fixture child")
    if not disjoint(root,real) or not disjoint(parent,real):raise ValueError("production BASE refused")
    marker=root/MARKER;db=root/DB
    for file in (marker,db):
        if file.is_symlink() or not file.is_file() or file.resolve().parent!=root:raise ValueError("fixture file invalid")
    if set(p.name for p in root.iterdir())!={MARKER,DB}:raise ValueError("unexpected fixture content")
    meta=json.loads(marker.read_text(encoding="utf8"))
    if meta!={"schema":SCHEMA,"domain":DOMAIN,"database_sha256":sha(db)}:raise ValueError("marker or fixture digest mismatch")
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True,timeout=.5)) as c:
        c.execute("PRAGMA query_only=ON")
        schema=c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
        if schema!=[("contratos",)]:raise ValueError("invalid fixture schema")
        actual=[(s,v,h,json.loads(o)) for s,v,h,o in c.execute("SELECT slug,versao,contrato_sha256,origens FROM contratos ORDER BY slug,versao,contrato_sha256")]
    if actual!=sorted(FIXTURES):raise ValueError("not authorized synthetic fixture")
    return root

def create_fixture(parent):
    parent=Path(parent).resolve(strict=True)
    if not disjoint(parent,REAL_BASE.resolve()):raise ValueError("production parent refused")
    root=Path(tempfile.mkdtemp(prefix="motriz-fixture-",dir=parent))
    with closing(sqlite3.connect(root/DB)) as c,c:
        c.execute("CREATE TABLE contratos(slug TEXT, versao TEXT, contrato_sha256 TEXT, origens TEXT)")
        c.executemany("INSERT INTO contratos VALUES(?,?,?,?)",[(s,v,h,json.dumps(o)) for s,v,h,o in FIXTURES])
    (root/MARKER).write_text(json.dumps({"schema":SCHEMA,"domain":DOMAIN,"database_sha256":sha(root/DB)}),encoding="utf8")
    return guarded_profile(root,parent)

def handler_for(root):
    root=Path(root)
    class H(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def env(self,body,status=200):
            data=json.dumps(body,ensure_ascii=True,separators=(",",":")).encode()
            self.send_response(status);self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(data)))
            self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.headers.get("Host")!="127.0.0.1:"+str(self.server.server_port):
                return self.env({"erro":"host local obrigatorio"},403)
            u=urlparse(self.path);selection={"current":"fixture","previous":None}
            if u.path=="/api/federacao/status" and not u.query:
                with closing(sqlite3.connect((root/DB).as_uri()+"?mode=ro",uri=True)) as c:
                    sl,co=c.execute("select count(distinct slug),count(*) from contratos").fetchone()
                return self.env(dict(selection,version="0.5.1-fusao-candidato",mode="read-only-origins",counts={"slugs":sl,"contracts":co},qa_fixture=True))
            if u.path=="/api/federacao/catalog":
                q=parse_qs(u.query,keep_blank_values=True);values=q.get("slug",[])
                if set(q)!={"slug"} or len(values)!=1 or not re.fullmatch(r"[a-z0-9_-]{1,80}",values[0]):
                    return self.env({"erro":"slug invalido"},422)
                with closing(sqlite3.connect((root/DB).as_uri()+"?mode=ro",uri=True)) as c:
                    rows=c.execute("select versao,contrato_sha256,origens from contratos where slug=? order by versao,contrato_sha256",(values[0],)).fetchall()
                return self.env({"selection":selection,"source_candidates":[[v,h,json.loads(s)] for v,h,s in rows],"qa_fixture":True})
            return self.env({"erro":"route absent in QA"},404)
        def do_POST(self):return self.env({"erro":"QA read-only"},405)
    return H

def verify_http(root):
    before=sha(root/DB);mark=sha(root/MARKER)
    with ThreadingHTTPServer(("127.0.0.1",0),handler_for(root)) as srv:
        t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        origin=f"http://127.0.0.1:{srv.server_port}"
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        requests_checked=0
        def call(path,method="GET",headers=None):
            nonlocal requests_checked
            requests_checked+=1
            req=urllib.request.Request(origin+path,method=method,headers=headers or {},data=b"{}" if method=="POST" else None)
            try:
                with op.open(req,timeout=4) as res:return res.status,json.loads(res.read())
            except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
        try:
            s,x=call("/api/federacao/status")
            expected={"current":"fixture","previous":None,"version":"0.5.1-fusao-candidato","mode":"read-only-origins","counts":{"slugs":2,"contracts":3},"qa_fixture":True}
            assert s==200 and x==expected
            s,x=call("/api/federacao/catalog?slug=qa-metronomo")
            assert s==200 and x=={"selection":{"current":"fixture","previous":None},"source_candidates":[[v,h,o] for s,v,h,o in FIXTURES if s=="qa-metronomo"],"qa_fixture":True}
            assert call("/api/federacao/catalog?slug=unknown")[1]["source_candidates"]==[]
            for bad in ("","?slug=","?slug=../../real","?slug=x&slug=y","?slug=x&other=y"):
                assert call("/api/federacao/catalog"+bad)[0]==422
            assert call("/api/federacao/status",headers={"Host":"example.invalid"})[0]==403
            assert call("/api/federacao/catalog?slug=qa-eco","POST")[0]==405
            assert call("/api/federacao/unknown")[0]==404
        finally:srv.shutdown();t.join(4)
    assert sha(root/DB)==before and sha(root/MARKER)==mark
    assert "federation_host" not in sys.modules and not any(m=="motriz" or m.startswith("motriz.") for m in sys.modules)
    return {"scope":DOMAIN,"status_catalog_parity":"schema and exact synthetic response","http_checks":requests_checked,"immutable":True,"broad_imports":False,"slugs":2,"contracts":3,"production_homologation":False}

def main():
    if sys.argv[1:]!=["--qa-profile"]:return 2
    with tempfile.TemporaryDirectory(prefix="motriz-profile-boundary-") as parent:
        root=create_fixture(parent)
        print(json.dumps(verify_http(root),sort_keys=True))
    return 0

