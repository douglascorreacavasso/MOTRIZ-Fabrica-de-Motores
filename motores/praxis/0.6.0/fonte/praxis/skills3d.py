"""Local route memory; imports demonstrations by replay, not by trusting labels."""
import json
from .memory import connection, fingerprint
from .planner3d import evaluate, search
from math import isfinite

class Skills3D:
    def __init__(self,path):
        self.path=path
        with connection(path) as c:
            c.execute('CREATE TABLE IF NOT EXISTS routes3d(scene TEXT PRIMARY KEY, name TEXT, route TEXT, score REAL)')
    def route(self,s):
        with connection(self.path) as c:
            row=c.execute('SELECT route FROM routes3d WHERE scene=?',(fingerprint(s),)).fetchone()
        if row:
            try: return self.validate(json.loads(row[0]))
            except (ValueError,TypeError): return None
        return None
    @staticmethod
    def validate(points):
        if not isinstance(points,(tuple,list)) or len(points)>8: raise ValueError('Demonstração deve conter até 8 pontos XYZ')
        result=[]
        for p in points:
            if not isinstance(p,(tuple,list)) or len(p)!=3 or any(type(v) not in (float,int) or not isfinite(v) for v in p): raise ValueError('Coordenadas inválidas')
            result.append(tuple(p))
        return tuple(result)
    def save(self,s,row):
        if not row['success']: return
        with connection(self.path) as c:
            c.execute('INSERT INTO routes3d VALUES(?,?,?,?) ON CONFLICT(scene) DO UPDATE SET route=excluded.route,score=excluded.score WHERE excluded.score<routes3d.score',(fingerprint(s),s.name,json.dumps(row['waypoints']),row['score']))
    def learn(self,s,budget=7):
        previous=self.route(s); r=search(s,[('Memória revalidada',previous)] if previous is not None else [],budget)
        if r['success']: self.save(s,r['best'])
        return r
    def demonstrate(self,s,points):
        points=self.validate(points); row,ep=evaluate(s,'Demonstração importada',points)
        self.save(s,row)
        return dict(success=row['success'],best=row if row['success'] else None,attempts=[row],episode=ep)
    def recall(self,s):
        points=self.route(s)
        if points is None: raise ValueError('Nenhuma habilidade 3D registrada para estes parâmetros')
        row,ep=evaluate(s,'Memória revalidada',points)
        return dict(success=row['success'],best=row if row['success'] else None,attempts=[row],episode=ep)
    def warm_plan(self,s,budget=7):
        from .warmstart import first_feasible
        return first_feasible(s,self,budget)
