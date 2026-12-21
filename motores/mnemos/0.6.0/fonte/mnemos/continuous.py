"""Local extensions: reversible incremental candidates, drift, and scoped recall."""
import json, math, sqlite3, uuid, statistics
from collections import deque
from pathlib import Path
from .core import Engine, SGD, learner, identifier, features, dump, digest, now

class ContinuousEngine(Engine):
    def __init__(self,path):
        super().__init__(path)
        with self.db() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS snapshots(version TEXT PRIMARY KEY, state TEXT NOT NULL, sha256 TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS grants(src TEXT,dst TEXT,task TEXT,schema_id TEXT,PRIMARY KEY(src,dst,task,schema_id));
            CREATE TABLE IF NOT EXISTS observations(seq INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT,task TEXT,schema_id TEXT,version TEXT,event_id TEXT UNIQUE,error INTEGER,created TEXT);
            CREATE INDEX IF NOT EXISTS obs_scope ON observations(project,task,schema_id,seq);''')
    def _model(self,c,version):
        if version['backend']=='sgd-reference':
            s=c.execute('SELECT * FROM snapshots WHERE version=?',(version['id'],)).fetchone()
            if s:
                state=json.loads(s['state'])
                if digest(state)!=s['sha256']: raise RuntimeError('Snapshot corrompido')
                m=SGD(); m.w=state['w']; m.b=state['b']; return m
        return super()._model(c,version)
    def train(self,project,task,schema_id,backend='sgd-reference'):
        scope=tuple(map(identifier,(project,task,schema_id)))
        if backend!='sgd-reference': return super().train(*scope,backend)
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            train,old,new=[self._rows(c,scope,s) for s in ('train','retention','recent')]
            if any(len(rows)<20 or len({r['y'] for r in rows})<2 for rows in (train,old,new)): raise ValueError('Mínimo: 20 exemplos e duas classes por partição')
            sets=[{r['x'] for r in rows} for rows in (train,old,new)]
            if any(sets[i]&sets[j] for i,j in ((0,1),(0,2),(1,2))): raise ValueError('Vazamento entre partições')
            active=self._active(c,scope); baseline=self._model(c,active) if active else SGD()
            previous=set(json.loads(active['event_ids'])) if active and active['backend']==backend else set()
            m=self._model(c,active) if previous else SGD()
            fresh=[r for r in train if r['id'] not in previous]
            for r in fresh: m.learn(json.loads(r['x']),r['y'])
            b0,b1=self.score(baseline,old),self.score(baseline,new); a0,a1=self.score(m,old),self.score(m,new)
            accepted=bool(fresh) and a0>=max(.7,b0-.05) and a1>=max(.7,b1-.02) and (a1>b1 or a0>b0)
            vid=uuid.uuid4().hex; state={'w':m.w,'b':m.b}; ids=[r['id'] for r in train]
            metrics={'retention_before':b0,'recent_before':b1,'retention_after':a0,'recent_after':a1,'n_train':len(train),'n_new_updates':len(fresh),'n_retention':len(old),'n_recent':len(new),'validation_hash':digest([[r['id'] for r in z] for z in (old,new)]),'policy':'incremental-v2','parent':active['id'] if active else None}
            c.execute('INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?)',(vid,*scope,backend,dump(ids),dump(metrics),int(accepted),now()))
            c.execute('INSERT INTO snapshots VALUES(?,?,?)',(vid,dump(state),digest(state)))
            if accepted: c.execute('INSERT OR REPLACE INTO active VALUES(?,?,?,?)',(*scope,vid))
            self.log(c,'train_incremental',{'version':vid,'accepted':accepted,**metrics})
            return {'version':vid,'accepted':accepted,**metrics}
    def grant(self,source,destination,task,schema_id,allow=True):
        scope=tuple(map(identifier,(source,destination,task,schema_id)))
        if source==destination: raise ValueError('Origem e destino iguais')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('INSERT OR IGNORE INTO grants VALUES(?,?,?,?)' if allow else 'DELETE FROM grants WHERE src=? AND dst=? AND task=? AND schema_id=?',scope)
            self.log(c,'grant' if allow else 'revoke',{'scope':scope})
    def transfer(self,source,destination,task,schema_id):
        scope=tuple(map(identifier,(source,destination,task,schema_id)))
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM grants WHERE src=? AND dst=? AND task=? AND schema_id=?',scope).fetchone(): raise PermissionError('Transferência sem autorização explícita')
            rows=self._rows(c,(source,task,schema_id),'train'); n=0
            for r in rows:
                if not r['share']: continue
                i=digest([r['id'],destination])[:32]
                n+=c.execute('INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?,?,?,?,?)',(i,destination,task,schema_id,'train',r['x'],r['y'],source+':'+r['id'],0,now())).rowcount
            self.log(c,'transfer_authorized',{'scope':scope,'count':n}); return n
    def recall(self,project,task,schema_id,x,limit=5):
        scope=tuple(map(identifier,(project,task,schema_id))); x=features(x)
        if not 1<=limit<=100: raise ValueError('Limite inválido')
        with self.db() as c:
            results=[]
            for r in self._rows(c,scope,'train'):
                y=json.loads(r['x']); keys=x.keys()|y.keys(); dist=math.sqrt(sum((x.get(k,0)-y.get(k,0))**2 for k in keys))
                results.append({'id':r['id'],'distance':dist,'x':y,'y':r['y']})
            return sorted(results,key=lambda r:(r['distance'],r['id']))[:limit]
    def observe(self,project,task,schema_id,x,y,event_id):
        """Score active model before recording the labeled training observation; no auto promotion."""
        scope=tuple(map(identifier,(project,task,schema_id))); x=features(x); identifier(event_id)
        if type(y) is not int or y not in (0,1): raise ValueError('Rótulo inválido')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            old=c.execute('SELECT * FROM events WHERE id=?',(event_id,)).fetchone()
            if old:
                if tuple(old[k] for k in ('project','task','schema_id','split','x','y'))!=(*scope,'train',dump(x),y): raise ValueError('ID conflitante')
                return {'duplicate':True}
            v=self._active(c,scope)
            error=None if v is None else int((self._model(c,v).probability(x)>=.5)!=bool(y))
            c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?)',(event_id,*scope,'train',dump(x),y,'observation',0,now()))
            c.execute('INSERT INTO observations(project,task,schema_id,version,event_id,error,created) VALUES(?,?,?,?,?,?,?)',(*scope,v['id'] if v else None,event_id,error,now()))
            return {'duplicate':False,'error':error,'version':v['id'] if v else None}
    def drift(self,project,task,schema_id,window=50,threshold=.25):
        scope=tuple(map(identifier,(project,task,schema_id)))
        if not 10<=window<=10000 or not 0<threshold<=1: raise ValueError('Parâmetros inválidos')
        with self.db() as c:
            active=self._active(c,scope)
            errors=[] if not active else [r[0] for r in c.execute('SELECT error FROM observations WHERE project=? AND task=? AND schema_id=? AND version=? AND error IS NOT NULL ORDER BY seq DESC LIMIT ?',(*scope,active['id'],2*window))][::-1]
        if len(errors)<2*window: return {'status':'insufficient','n':len(errors),'method':'two-window-heuristic'}
        a=statistics.mean(errors[:window]); b=statistics.mean(errors[window:]); return {'status':'alert' if b-a>=threshold else 'stable','n':len(errors),'old_error':a,'recent_error':b,'method':'two-window-heuristic'}
    def backup(self,destination):
        p=Path(destination)
        if p.exists(): raise FileExistsError(p)
        p.parent.mkdir(parents=True,exist_ok=True)
        with self.db() as c, sqlite3.connect(p) as out: c.backup(out)
        return str(p)
