"""V5: staged observations with explicit, audited review; normalized recall."""
import json, math
from .core import identifier, features, dump, now
from .governance import GovernedEngine

class ReviewedEngine(GovernedEngine):
    def __init__(self,path):
        super().__init__(path)
        with self.db() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS quarantine(
                id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL,
                schema_id TEXT NOT NULL, x TEXT NOT NULL, y INTEGER NOT NULL,
                reason TEXT NOT NULL, state TEXT NOT NULL,
                created TEXT NOT NULL, reviewed TEXT, decision_note TEXT)''')
            c.execute('CREATE INDEX IF NOT EXISTS quarantine_scope ON quarantine(project,task,schema_id,state)')

    def _insert(self,c,scope,row,source='local'):
        event_id=row.get('id')
        if event_id and source!='quarantine-review' and c.execute('SELECT 1 FROM quarantine WHERE id=?',(event_id,)).fetchone():
            raise ValueError('ID reservado pela quarentena')
        return super()._insert(c,scope,row,source)

    def stage(self,project,task,schema_id,x,y,event_id,reason):
        scope=tuple(map(identifier,(project,task,schema_id)))
        event_id=identifier(event_id); x=features(x)
        if type(y) is not int or y not in (0,1): raise ValueError('Rótulo inválido')
        if not isinstance(reason,str) or not 1<=len(reason.strip())<=500: raise ValueError('Motivo obrigatório (até 500 caracteres)')
        reason=reason.strip(); values=(*scope,dump(x),y,reason)
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE'); self._check(self._contract(c,scope),x)
            old=c.execute('SELECT * FROM quarantine WHERE id=?',(event_id,)).fetchone()
            if old:
                if tuple(old[k] for k in ('project','task','schema_id','x','y','reason'))!=values: raise ValueError('ID de quarentena conflitante')
                return {'id':event_id,'state':old['state'],'duplicate':True}
            if c.execute('SELECT 1 FROM events WHERE id=?',(event_id,)).fetchone(): raise ValueError('ID já registrado')
            c.execute('INSERT INTO quarantine VALUES(?,?,?,?,?,?,?,?,?,?,?)',(event_id,*values,'pending',now(),None,None))
            self.log(c,'quarantine_stage',{'scope':scope,'id':event_id,'reason':reason})
        return {'id':event_id,'state':'pending','duplicate':False}

    def review(self,project,task,schema_id,event_id,approve,note):
        scope=tuple(map(identifier,(project,task,schema_id))); event_id=identifier(event_id)
        if type(approve) is not bool or not isinstance(note,str) or not 1<=len(note.strip())<=500: raise ValueError('Decisão e justificativa obrigatórias')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            r=c.execute('SELECT * FROM quarantine WHERE id=? AND project=? AND task=? AND schema_id=?',(event_id,*scope)).fetchone()
            if not r: raise ValueError('Registro de quarentena inexistente neste escopo')
            if r['state']!='pending': raise ValueError('Decisão já registrada')
            state='approved' if approve else 'rejected'
            if approve:
                self._insert(c,scope,{'id':event_id,'x':json.loads(r['x']),'y':r['y'],'share':False},'quarantine-review')
            c.execute('UPDATE quarantine SET state=?,reviewed=?,decision_note=? WHERE id=?',(state,now(),note.strip(),event_id))
            self.log(c,'quarantine_review',{'scope':scope,'id':event_id,'state':state,'note':note.strip()})
            return {'id':event_id,'state':state,'eligible_for_training':approve,'shared':False}

    def quarantine_list(self,project,task,schema_id,state='pending',limit=100):
        scope=tuple(map(identifier,(project,task,schema_id)))
        if state not in ('pending','approved','rejected') or type(limit) is not int or not 1<=limit<=1000: raise ValueError('Filtro inválido')
        with self.db() as c:
            return [dict(r) for r in c.execute('SELECT * FROM quarantine WHERE project=? AND task=? AND schema_id=? AND state=? ORDER BY rowid DESC LIMIT ?',(*scope,state,limit))]

    def recall_normalized(self,project,task,schema_id,x,limit=5):
        """Exact range-normalized distance; requires an explicit passport."""
        scope=tuple(map(identifier,(project,task,schema_id))); x=features(x)
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Limite inválido')
        with self.db() as c:
            contract=self._contract(c,scope)
            if contract is None: raise ValueError('Passaporte obrigatório para normalização')
            self._check(contract,x); fields=contract['fields']; results=[]
            for r in self._rows(c,scope,'train'):
                z=json.loads(r['x']); self._check(contract,z)
                d=math.sqrt(sum(((x[k]-z[k])/(f['max']-f['min']))**2 for k,f in fields.items())/len(fields))
                results.append({'id':r['id'],'distance':d,'x':z,'y':r['y']})
            return sorted(results,key=lambda r:(r['distance'],r['id']))[:limit]
