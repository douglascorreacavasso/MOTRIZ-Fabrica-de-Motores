"""Memória local de demonstrações e preferência por estratégia, não rede neural."""
import json, sqlite3, hashlib, time
from contextlib import contextmanager

@contextmanager
def connection(path):
    c=sqlite3.connect(path)
    try:
        with c: yield c
    finally: c.close()
from pathlib import Path
from dataclasses import asdict
from .core import Plan, verify

def fingerprint(scene):
    return hashlib.sha256(json.dumps(asdict(scene),sort_keys=True).encode()).hexdigest()

class Memory:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with connection(self.path) as c:
            c.execute('CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY, scene TEXT, name TEXT, strategy TEXT, success INTEGER, length REAL, plan TEXT, created REAL)')
    def record(self,scene,plan):
        if not verify(plan,scene): raise ValueError('Demonstração inválida')
        with connection(self.path) as c:
            c.execute('INSERT INTO episodes(scene,name,strategy,success,length,plan,created) VALUES(?,?,?,?,?,?,?)',(fingerprint(scene),scene.name,plan.strategy,1,plan.length(),json.dumps(asdict(plan)),time.time()))
    def best(self,scene):
        with connection(self.path) as c:
            rows=c.execute('SELECT plan FROM episodes WHERE scene=? AND success=1 ORDER BY length,id',(fingerprint(scene),)).fetchall()
        for (raw,) in rows:
            try:
                p=Plan(**json.loads(raw))
                if verify(p,scene): return p
            except (TypeError,ValueError,IndexError): continue
        return None
    def summary(self):
        with connection(self.path) as c:
            return [{'scene':n,'episodes':k,'best_length_rad':v} for n,k,v in c.execute('SELECT name,COUNT(*),MIN(length) FROM episodes GROUP BY name')]
    def export(self,path):
        with connection(self.path) as c:
            c.row_factory=sqlite3.Row; data=[dict(r) for r in c.execute('SELECT * FROM episodes ORDER BY id')]
        for r in data: r['plan']=json.loads(r['plan'])
        Path(path).write_text(json.dumps({'schema':'praxis.episodes.v1','episodes':data},ensure_ascii=False,indent=2),encoding='utf-8')
