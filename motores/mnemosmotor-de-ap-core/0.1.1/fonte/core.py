"""Local binary-classification continual-learning prototype. No untrusted deserialization."""
import json, math, sqlite3, uuid, re, hashlib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

def now(): return datetime.now(timezone.utc).isoformat()
def dump(x): return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False)
def digest(x): return hashlib.sha256(dump(x).encode()).hexdigest()
def identifier(x):
    if not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}',x): raise ValueError('Identificador inválido')
    return x

def features(x):
    if not isinstance(x,dict) or not 1 <= len(x) <= 128: raise ValueError('Características inválidas')
    for k,v in x.items():
        identifier(k)
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e6: raise ValueError('Valor numérico inválido')
    return {k:float(v) for k,v in x.items()}

class SGD:
    def __init__(self): self.w={}; self.b=0.
    def probability(self,x):
        z=max(-35,min(35,self.b+sum(self.w.get(k,0)*v for k,v in x.items())))
        return 1/(1+math.exp(-z))
    def learn(self,x,y):
        e=(y-self.probability(x))*0.12/max(1.,sum(v*v for v in x.values()))
        for k,v in x.items(): self.w[k]=self.w.get(k,0)+e*v
        self.b+=e

class River:
    def __init__(self):
        from river import linear_model, preprocessing
        self.model=preprocessing.StandardScaler() | linear_model.LogisticRegression()
    def probability(self,x): return float(self.model.predict_proba_one(x).get(True,0.5))
    def learn(self,x,y): self.model.learn_one(x,bool(y))

class SklearnOnline:
    """Optional fixed hashing space; reconstruct from ordered training manifest."""
    def __init__(self):
        from sklearn.feature_extraction import FeatureHasher
        from sklearn.linear_model import SGDClassifier
        self.hasher=FeatureHasher(n_features=4096,input_type='dict')
        self.model=SGDClassifier(loss='log_loss',random_state=42,shuffle=False)
        self.ready=False
    def probability(self,x):
        return float(self.model.predict_proba(self.hasher.transform([x]))[0,1]) if self.ready else .5
    def learn(self,x,y):
        self.model.partial_fit(self.hasher.transform([x]),[y],classes=[0,1]); self.ready=True

def learner(name):
    if name=='sgd-reference': return SGD()
    if name=='river': return River()
    if name=='sklearn-online': return SklearnOnline()
    raise ValueError('Motor desconhecido')

class Engine:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.db() as c:
            c.executescript('''PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL, schema_id TEXT NOT NULL, split TEXT NOT NULL, x TEXT NOT NULL, y INTEGER NOT NULL, source TEXT NOT NULL, share INTEGER NOT NULL, created TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS scope_idx ON events(project,task,schema_id,split);
            CREATE TABLE IF NOT EXISTS versions(id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL, schema_id TEXT NOT NULL, backend TEXT NOT NULL, event_ids TEXT NOT NULL, metrics TEXT NOT NULL, accepted INTEGER NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS active(project TEXT,task TEXT,schema_id TEXT,version TEXT,PRIMARY KEY(project,task,schema_id));
            CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT, detail TEXT, created TEXT);
            ''')
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=15); c.row_factory=sqlite3.Row
        try:
            with c: yield c
        finally: c.close()
    def log(self,c,action,detail): c.execute('INSERT INTO audit(action,detail,created) VALUES(?,?,?)',(action,dump(detail),now()))
    def add(self,project,task,schema_id,x,y,split='train',share=False,event_id=None,source='local'):
        scope=tuple(map(identifier,(project,task,schema_id))); x=features(x)
        if type(y) is not int or y not in (0,1) or split not in ('train','retention','recent') or type(share) is not bool: raise ValueError('Rótulo/partição inválido')
        event_id=identifier(event_id or uuid.uuid4().hex)
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            existing=c.execute('SELECT * FROM events WHERE id=?',(event_id,)).fetchone()
            values=(*scope,split,dump(x),y,source,int(share))
            if existing:
                old=tuple(existing[k] for k in ('project','task','schema_id','split','x','y','source','share'))
                if old!=values: raise ValueError('ID duplicado com conteúdo diferente')
                return event_id
            c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?)',(event_id,*values,now()))
            self.log(c,'ingest',{'id':event_id,'scope':scope,'split':split})
        return event_id
    def _rows(self,c,scope,split):
        return list(c.execute('SELECT * FROM events WHERE project=? AND task=? AND schema_id=? AND split=? ORDER BY rowid',(*scope,split)))
    def _model(self,c,version):
        m=learner(version['backend'])
        for i in json.loads(version['event_ids']):
            r=c.execute('SELECT * FROM events WHERE id=?',(i,)).fetchone()
            if r is None or r['split']!='train': raise RuntimeError('Manifesto inconsistente')
            m.learn(json.loads(r['x']),r['y'])
        return m
    def _active(self,c,scope):
        return c.execute('SELECT v.* FROM active a JOIN versions v ON a.version=v.id WHERE a.project=? AND a.task=? AND a.schema_id=?',scope).fetchone()
    @staticmethod
    def score(m,rows):
        return sum((m.probability(json.loads(r['x']))>=.5)==bool(r['y']) for r in rows)/len(rows)
    def train(self,project,task,schema_id,backend='sgd-reference'):
        scope=tuple(map(identifier,(project,task,schema_id)))
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            train,old,new=[self._rows(c,scope,s) for s in ('train','retention','recent')]
            if len(train)<20 or min(len(old),len(new))<20 or any(len({r['y'] for r in rows})<2 for rows in (train,old,new)): raise ValueError('Mínimo: 20 exemplos e duas classes por partição')
            sets=[{r['x'] for r in rows} for rows in (train,old,new)]
            if sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2]: raise ValueError('Vazamento: características idênticas entre partições')
            current=self._active(c,scope); baseline=self._model(c,current) if current else SGD()
            m=learner(backend)
            for r in train: m.learn(json.loads(r['x']),r['y'])
            b0,b1=self.score(baseline,old),self.score(baseline,new)
            a0,a1=self.score(m,old),self.score(m,new)
            accepted=a0>=max(.70,b0-.05) and a1>=max(.70,b1-.02) and (a1>b1 or a0>b0)
            metrics={'retention_before':b0,'recent_before':b1,'retention_after':a0,'recent_after':a1,'n_train':len(train),'n_retention':len(old),'n_recent':len(new),'validation_hash':digest([[r['id'] for r in z] for z in (old,new)]),'policy':'prototype-v1'}
            vid=uuid.uuid4().hex; ids=[r['id'] for r in train]
            c.execute('INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?)',(vid,*scope,backend,dump(ids),dump(metrics),int(accepted),now()))
            if accepted: c.execute('INSERT OR REPLACE INTO active VALUES(?,?,?,?)',(*scope,vid))
            self.log(c,'train',{'version':vid,'accepted':accepted,**metrics})
            return {'version':vid,'accepted':accepted,**metrics}
    def predict(self,project,task,schema_id,x):
        scope=tuple(map(identifier,(project,task,schema_id))); x=features(x)
        with self.db() as c:
            v=self._active(c,scope)
            if not v: return {'version':None,'prediction':None,'probability':None}
            p=self._model(c,v).probability(x)
            return {'version':v['id'],'prediction':int(p>=.5),'probability':p}
    def rollback(self,project,task,schema_id,version):
        scope=tuple(map(identifier,(project,task,schema_id)))
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            v=c.execute('SELECT * FROM versions WHERE id=? AND project=? AND task=? AND schema_id=? AND accepted=1',(version,*scope)).fetchone()
            if not v: raise ValueError('Versão não aprovada ou incompatível')
            self._model(c,v)
            c.execute('INSERT OR REPLACE INTO active VALUES(?,?,?,?)',(*scope,version)); self.log(c,'rollback',{'scope':scope,'version':version})
    def transfer(self,source,destination,task,schema_id):
        source,destination,task,schema_id=map(identifier,(source,destination,task,schema_id))
        if source==destination: raise ValueError('Origem e destino iguais')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            rows=self._rows(c,(source,task,schema_id),'train'); n=0
            for r in rows:
                if not r['share']: continue
                i=digest([r['id'],destination])[:32]
                n+=c.execute('INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?,?,?,?)',(i,destination,task,schema_id,'train',r['x'],r['y'],source+':'+r['id'],0,now())).rowcount
            self.log(c,'transfer',{'source':source,'destination':destination,'task':task,'schema_id':schema_id,'count':n})
        return n
    def stats(self):
        with self.db() as c:
            return {'events':c.execute('SELECT count(*) FROM events').fetchone()[0],'versions':c.execute('SELECT count(*) FROM versions').fetchone()[0],'active':c.execute('SELECT count(*) FROM active').fetchone()[0],'scopes':[dict(r) for r in c.execute('SELECT project,task,schema_id,split,count(*) AS count FROM events GROUP BY project,task,schema_id,split')],'history':[dict(r) for r in c.execute('SELECT id,project,task,schema_id,backend,accepted,metrics,created FROM versions ORDER BY rowid DESC LIMIT 50')],'audit':[dict(r) for r in c.execute('SELECT * FROM audit ORDER BY seq DESC LIMIT 50')]}
