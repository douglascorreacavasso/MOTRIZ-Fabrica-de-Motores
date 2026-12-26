"""Source-only example of a typed, neutral software-QA experience ledger.
No motor imports, no arbitrary executable/payload fields, no production database access.
The fixture gate requires a freshly created temporary directory and known marker.
"""
from pathlib import Path
from contextlib import closing
import hashlib,json,math,sqlite3,re

SCHEMA="motriz-neutral-experience/1"
DOMAINS={"software_ui_qa","software_catalog_metadata"}
KINDS={"render_check","window_control_check","schema_check","dedupe_check"}
OUTCOMES={"verified","rejected","abstained"}
SOURCES={"stable_040","fusion_051"}
FIELDS={"domain","kind","contract_digest","proof_digest","case_digest","outcome","metric","source","record_id"}
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def hex64(x):return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None

def validate(rec):
    if not isinstance(rec,dict) or set(rec)!=FIELDS:raise ValueError("typed neutral record required")
    if rec["domain"] not in DOMAINS or rec["kind"] not in KINDS or rec["outcome"] not in OUTCOMES or rec["source"] not in SOURCES:raise ValueError("domain, kind, source or outcome unsupported")
    if not all(hex64(rec[k]) for k in ("contract_digest","proof_digest","case_digest","record_id")):raise ValueError("opaque digest invalid")
    if isinstance(rec["metric"],bool) or not isinstance(rec["metric"],(int,float)) or not math.isfinite(rec["metric"]):raise ValueError("finite metric required")
    logical={k:rec[k] for k in ("domain","kind","contract_digest","case_digest")}
    content={**logical,"proof_digest":rec["proof_digest"],"outcome":rec["outcome"],"metric":float(rec["metric"])}
    return digest(logical),digest(content),content

def fixture_path(path,parent):
    path=Path(path);parent=Path(parent).resolve(strict=True)
    if path.is_symlink() or (hasattr(path,"is_junction") and path.is_junction()) or not path.is_absolute() or path.resolve().parent!=parent or not path.name.startswith("neutral-fixture-"):raise ValueError("synthetic fixture only")
    root=path.resolve(strict=True)
    m=root/"schema.json"
    if m.is_symlink() or not m.is_file() or json.loads(m.read_text(encoding="utf8"))!={"schema":SCHEMA,"purpose":"synthetic-only"}:raise ValueError("fixture marker invalid")
    db=root/"ledger.sqlite"
    if db.is_symlink() or db.resolve().parent!=root:raise ValueError("invalid ledger path")
    return db

class Ledger:
    def __init__(self,root,parent):
        self.path=fixture_path(root,parent)
        if self.path.exists():
            with closing(sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True,timeout=.3)) as check:
                check.execute("PRAGMA query_only=ON")
                tables=check.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
                if tables!=[("events",),("origins",)]:raise ValueError("existing DB not a neutral fixture ledger")
        self.db=sqlite3.connect(self.path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS events(identity TEXT NOT NULL,digest TEXT PRIMARY KEY,content TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS origins(digest TEXT NOT NULL REFERENCES events(digest),source TEXT NOT NULL,record_id TEXT NOT NULL,PRIMARY KEY(digest,source,record_id));
        """)
    def add_batch(self,records):
        # Validate every record before starting any durable operation.
        typed=[(r,*validate(r)) for r in records]
        self.summary()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            for r,identity,event_digest,content in typed:
                old=self.db.execute("SELECT identity,content FROM events WHERE digest=?",(event_digest,)).fetchone()
                if old is None:self.db.execute("INSERT INTO events VALUES(?,?,?)",(identity,event_digest,canonical(content)))
                elif old!=(identity,canonical(content)):raise ValueError("digest collision or corruption")
                self.db.execute("INSERT OR IGNORE INTO origins VALUES(?,?,?)",(event_digest,r["source"],r["record_id"]))
        return self.summary()
    def summary(self):
        if self.db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("integrity error")
        if self.db.execute("PRAGMA foreign_key_check").fetchall():raise ValueError("orphan provenance")
        for identity,event_digest,raw in self.db.execute("SELECT identity,digest,content FROM events"):
            x=json.loads(raw)
            if not isinstance(x,dict):raise ValueError("stored receipt not typed")
            stored_fields=FIELDS-{"source","record_id"}
            if set(x)!=stored_fields:raise ValueError("stored receipt fields unsupported")
            i,d,_=validate({**x,"source":"stable_040","record_id":"0"*64})
            if i!=identity or d!=event_digest:raise ValueError("stored receipt not verified")
            if digest(x)!=event_digest or digest({k:x[k] for k in ("domain","kind","contract_digest","case_digest")})!=identity:raise ValueError("receipt tampered")
        events=self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        origins=self.db.execute("SELECT COUNT(*) FROM origins").fetchone()[0]
        conflicts=self.db.execute("SELECT COUNT(*) FROM (SELECT identity FROM events GROUP BY identity HAVING COUNT(*)>1)").fetchone()[0]
        source_conflicts=self.db.execute("SELECT COUNT(*) FROM (SELECT source,record_id FROM origins GROUP BY source,record_id HAVING COUNT(*)>1)").fetchone()[0]
        return {"events":events,"origins":origins,"identity_conflicts":conflicts,"source_record_conflicts":source_conflicts,"production":False}
    def backup_to_new_fixture(self,root,parent):
        self.summary()
        target=fixture_path(root,parent)
        if target.exists() or target==self.path:raise ValueError("new rollback fixture required")
        with closing(sqlite3.connect(target)) as dest:
            self.db.backup(dest)
            if dest.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("backup integrity error")
        with closing(sqlite3.connect(target.as_uri()+"?mode=ro",uri=True)) as check:
            if check.execute("SELECT COUNT(*) FROM events").fetchone()!=self.db.execute("SELECT COUNT(*) FROM events").fetchone():raise ValueError("backup event count mismatch")
            if check.execute("SELECT COUNT(*) FROM origins").fetchone()!=self.db.execute("SELECT COUNT(*) FROM origins").fetchone():raise ValueError("backup origin count mismatch")
        return target
    def close(self):self.db.close()

