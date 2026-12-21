"""V4: atomic ingestion, immutable schema passports and isolated replay experiments."""
import json, math, random
from .core import identifier, features, dump, digest, now, learner
from .continuous import ContinuousEngine

class GovernedEngine(ContinuousEngine):
    def __init__(self,path):
        super().__init__(path)
        with self.db() as c:
            c.execute('CREATE TABLE IF NOT EXISTS passports(project TEXT, task TEXT, schema_id TEXT, contract TEXT NOT NULL, sha256 TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(project,task,schema_id))')
    def _contract(self,c,scope):
        row=c.execute('SELECT * FROM passports WHERE project=? AND task=? AND schema_id=?',scope).fetchone()
        if not row: return None
        contract=json.loads(row['contract'])
        if digest(contract)!=row['sha256']: raise ValueError('Passaporte corrompido')
        return contract
    @staticmethod
    def _check(contract,x):
        if contract is None: return
        if set(x)!=set(contract['fields']): raise ValueError('Características incompatíveis com o passaporte')
        for k,v in x.items():
            f=contract['fields'][k]
            if not f['min']<=v<=f['max']: raise ValueError('Valor fora do intervalo: '+k)
    def register_passport(self,project,task,schema_id,contract):
        scope=tuple(map(identifier,(project,task,schema_id)))
        if not isinstance(contract,dict) or set(contract)!={'fields','label_meaning','license'}: raise ValueError('Contrato exige fields, label_meaning e license')
        fs=contract['fields']; labels=contract['label_meaning']; license=contract['license']
        if not isinstance(fs,dict) or not 1<=len(fs)<=128 or not isinstance(labels,dict) or set(labels)!={'0','1'} or not isinstance(license,str) or not 1<=len(license.strip())<=200: raise ValueError('Contrato inválido')
        if any(not isinstance(v,str) or not 1<=len(v.strip())<=200 for v in labels.values()) or labels['0']==labels['1']: raise ValueError('Significados inválidos')
        clean={}
        for k,f in fs.items():
            identifier(k)
            if not isinstance(f,dict) or set(f)!={'unit','min','max'} or not isinstance(f['unit'],str) or not 1<=len(f['unit'].strip())<=80: raise ValueError('Campo inválido')
            a,b=f['min'],f['max']; features({'min':a,'max':b})
            if a>=b: raise ValueError('Intervalo inválido')
            clean[k]={'unit':f['unit'],'min':float(a),'max':float(b)}
        contract={'fields':clean,'label_meaning':labels,'license':license}; h=digest(contract)
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); old=self._contract(c,scope)
            if old is not None and old!=contract: raise ValueError('Contrato imutável: crie outro schema_id')
            for row in c.execute('SELECT x FROM events WHERE project=? AND task=? AND schema_id=?',scope): self._check(contract,json.loads(row['x']))
            c.execute('INSERT OR IGNORE INTO passports VALUES(?,?,?,?,?,?)',(*scope,dump(contract),h,now()))
            self.log(c,'passport',{'scope':scope,'sha256':h})
        return {'contract':contract,'sha256':h}
    def passport(self,*scope):
        scope=tuple(map(identifier,scope))
        with self.db() as c:
            contract=self._contract(c,scope)
            return None if contract is None else {'contract':contract,'sha256':digest(contract)}
    def _insert(self,c,scope,row,source='local'):
        import uuid
        x=features(row['x']); y=row['y']; split=row.get('split','train'); share=row.get('share',False); i=identifier(row.get('id') or uuid.uuid4().hex)
        if type(y) is not int or y not in (0,1) or split not in ('train','retention','recent') or type(share) is not bool: raise ValueError('Rótulo/partição inválido')
        self._check(self._contract(c,scope),x)
        values=(*scope,split,dump(x),y,source,int(share)); existing=c.execute('SELECT * FROM events WHERE id=?',(i,)).fetchone()
        if existing:
            if tuple(existing[k] for k in ('project','task','schema_id','split','x','y','source','share'))!=values: raise ValueError('ID duplicado com conteúdo diferente')
            return i,False
        c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?)',(i,*values,now())); return i,True
    def add(self,project,task,schema_id,x,y,split='train',share=False,event_id=None,source='local'):
        scope=tuple(map(identifier,(project,task,schema_id)))
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); i,new=self._insert(c,scope,dict(id=event_id,x=x,y=y,split=split,share=share),source)
            if new: self.log(c,'ingest',{'id':i,'scope':scope,'split':split})
            return i
    def import_batch(self,project,task,schema_id,rows):
        scope=tuple(map(identifier,(project,task,schema_id)))
        if not isinstance(rows,list) or not 1<=len(rows)<=5000: raise ValueError('Importe de 1 a 5000 registros')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); n=0
            for row in rows:
                identifier(row['id']); _,new=self._insert(c,scope,row); n+=new
            self.log(c,'import_atomic',{'scope':scope,'inserted':n,'duplicates':len(rows)-n})
        return {'processados':len(rows),'inseridos':n,'duplicados':len(rows)-n}
    def observe(self,project,task,schema_id,x,y,event_id):
        scope=tuple(map(identifier,(project,task,schema_id))); x=features(x); identifier(event_id)
        if type(y) is not int or y not in (0,1): raise ValueError('Rótulo inválido')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); self._check(self._contract(c,scope),x)
            old=c.execute('SELECT * FROM events WHERE id=?',(event_id,)).fetchone()
            if old:
                if tuple(old[k] for k in ('project','task','schema_id','split','x','y'))!=(*scope,'train',dump(x),y): raise ValueError('ID conflitante')
                return {'duplicate':True}
            v=self._active(c,scope); error=None if v is None else int((self._model(c,v).probability(x)>=.5)!=bool(y))
            self._insert(c,scope,dict(id=event_id,x=x,y=y),'observation')
            c.execute('INSERT INTO observations(project,task,schema_id,version,event_id,error,created) VALUES(?,?,?,?,?,?,?)',(*scope,v['id'] if v else None,event_id,error,now()))
            return {'duplicate':False,'error':error,'version':v['id'] if v else None}
    def transfer(self,source,destination,task,schema_id):
        scope=tuple(map(identifier,(source,destination,task,schema_id))); src,dst=scope[:2]; a=(src,*scope[2:]); b=(dst,*scope[2:])
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM grants WHERE src=? AND dst=? AND task=? AND schema_id=?',scope).fetchone(): raise PermissionError('Transferência sem autorização explícita')
            ca,cb=self._contract(c,a),self._contract(c,b)
            if ca is None or cb is None or ca!=cb: raise ValueError('Transferência exige passaportes idênticos na origem e no destino')
            n=0
            for r in self._rows(c,a,'train'):
                if not r['share']: continue
                i=digest([r['id'],destination])[:32]
                _,new=self._insert(c,b,dict(id=i,x=json.loads(r['x']),y=r['y']),source+':'+r['id']); n+=new
            self.log(c,'transfer_passport',{'scope':scope,'count':n,'contract_hash':digest(ca)}); return n
    def replay_lab(self,project,task,schema_id,backend='sgd-reference',size=50):
        scope=tuple(map(identifier,(project,task,schema_id)))
        if type(size) is not int or not 1<=size<=1000: raise ValueError('Replay: 1 a 1000 experiências')
        with self.db() as c:
            c.execute('BEGIN'); rows,old,new=[self._rows(c,scope,s) for s in ('train','retention','recent')]
            if any(len(r)<20 or len({x['y'] for x in r})<2 for r in (rows,old,new)): raise ValueError('Partições insuficientes')
            sets=[{r['x'] for r in z} for z in (rows,old,new)]
            if any(sets[i]&sets[j] for i,j in ((0,1),(0,2),(1,2))): raise ValueError('Vazamento entre partições')
            midpoint=len(rows)//2; history,recent=rows[:midpoint],rows[midpoint:]; replay=random.Random(42).sample(history,min(size,len(history)))
            def fit(seq):
                m=learner(backend)
                for r in seq: m.learn(json.loads(r['x']),r['y'])
                return {'retention':self.score(m,old),'recent':self.score(m,new),'updates':len(seq)}
            return {'backend':backend,'seed':42,'history':len(history),'new':len(recent),'replay':len(replay),'recent_only':fit(recent),'all_history':fit(rows),'sampled_replay':fit(recent+replay),'promoted':False,'note':'Experimento isolado; divisão por ordem de chegada, não por timestamp de ocorrência.'}
    def adwin_report(self,project,task,schema_id):
        scope=tuple(map(identifier,(project,task,schema_id)))
        try: from river.drift import ADWIN
        except ImportError: return {'method':'ADWIN','status':'unavailable','reason':'River não instalado'}
        with self.db() as c:
            v=self._active(c,scope)
            errors=[] if not v else list(c.execute('SELECT seq,error FROM observations WHERE project=? AND task=? AND schema_id=? AND version=? AND error IS NOT NULL ORDER BY seq',(*scope,v['id'])))
        detector=ADWIN(); alerts=[]
        for seq,error in errors:
            detector.update(error)
            if detector.drift_detected: alerts.append(seq)
        return {'method':'ADWIN','status':'alert' if alerts else 'stable' if len(errors)>=100 else 'insufficient','n':len(errors),'alerts':alerts}
