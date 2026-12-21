"""Cinemática planar e planejamento por amostragem. Unidades: m, rad.
Não é simulador dinâmico nem controlador para hardware real.
"""
from dataclasses import dataclass, asdict
from math import cos, sin, acos, atan2, pi, hypot, ceil, isfinite
from random import Random
from typing import NamedTuple

class PlanError(ValueError): pass
class Circle(NamedTuple):
    x: float
    y: float
    r: float

@dataclass(frozen=True)
class Scene:
    name: str
    source: tuple[float,float]
    target: tuple[float,float]
    obstacles: tuple[Circle,...] = ()
    radius: float = .045
    initial: tuple[float,float] = (1.8,-1.1)
    lengths: tuple[float,float] = (.58,.48)

SCENES = {
    'Básico': Scene('Básico',(.52,.28),(-.42,.49)),
    'Obstáculo': Scene('Obstáculo',(.52,.28),(-.42,.49),(Circle(.4,.55,.06),)),
    'Precisão': Scene('Precisão',(.65,.19),(.42,.69),(),.025),
    'Inalcançável': Scene('Inalcançável',(.52,.28),(1.30,.20)),
}

def dist(a,b): return hypot(a[0]-b[0],a[1]-b[1])
def point_segment(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; den=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return dist(p,(a[0]+t*dx,a[1]+t*dy))
def fk(q,lengths):
    a,b=q; l1,l2=lengths
    p=(l1*cos(a),l1*sin(a))
    return ((0.,0.),p,(p[0]+l2*cos(a+b),p[1]+l2*sin(a+b)))
def ik(p,lengths):
    x,y=p; a,b=lengths; c=(x*x+y*y-a*a-b*b)/(2*a*b)
    if not -1-1e-9<=c<=1+1e-9: return []
    t=acos(max(-1,min(1,c))); out=[]
    for v in (t,-t):
        u=atan2(y,x)-atan2(b*sin(v),a+b*cos(v)); u=(u+pi)%(2*pi)-pi
        q=(u,v)
        if abs(v)<2.85 and all(dist(q,k)>1e-8 for k in out): out.append(q)
    return out

def validate_scene(s):
    vals=(*s.source,*s.target,*s.initial,*s.lengths,s.radius,*[v for o in s.obstacles for v in o])
    if not all(isfinite(v) for v in vals) or min(s.lengths)<=0 or s.radius<=0 or any(o.r<=0 for o in s.obstacles): raise PlanError('Cena inválida')
    for p in (s.source,s.target):
        if any(dist(p,o[:2])<=s.radius+o.r+.005 for o in s.obstacles): raise PlanError('Objeto ou destino obstruído')

def valid(q,s,carry=False,extra=0.):
    if not all(isfinite(v) for v in q) or abs(q[0])>pi or abs(q[1])>2.85: return False
    a,b,c=fk(q,s.lengths)
    for o in s.obstacles:
        p=o[:2]
        if min(point_segment(p,a,b),point_segment(p,b,c))<=o.r+.025+extra: return False
        if carry and dist(c,p)<=o.r+s.radius+.005+extra: return False
    return True

def edge(a,b,s,carry=False):
    # Limite conservador do deslocamento dos elos entre amostras.
    n=max(1,ceil(dist(a,b)/.025)); margin=sum(s.lengths)*.025
    path=[tuple(x+(y-x)*i/n for x,y in zip(a,b)) for i in range(n+1)]
    return path if all(valid(q,s,carry,margin) for q in path) else None

def route(a,b,s,carry,rng,budget=2200):
    direct=edge(a,b,s,carry)
    if direct is not None: return direct
    if not valid(a,s,carry) or not valid(b,s,carry): raise PlanError('Configuração em colisão')
    nodes=[a]; parents=[-1]
    for i in range(budget):
        sample=b if i%5==0 else (rng.uniform(-pi,pi),rng.uniform(-2.85,2.85))
        j=min(range(len(nodes)),key=lambda k:dist(nodes[k],sample)); near=nodes[j]; d=dist(near,sample)
        if d<1e-9: continue
        step=min(1,.23/d); q=tuple(x+(y-x)*step for x,y in zip(near,sample))
        if edge(near,q,s,carry) is None: continue
        nodes.append(q); parents.append(j)
        if edge(q,b,s,carry) is not None:
            points=[b]; k=len(nodes)-1
            while k!=-1: points.append(nodes[k]); k=parents[k]
            points.reverse(); result=[a]
            for x,y in zip(points,points[1:]): result.extend(edge(x,y,s,carry)[1:])
            return result
    raise PlanError('Busca esgotada; não foi encontrada rota validada')

@dataclass
class Plan:
    approach: list
    transfer: list
    strategy: str
    seed: int
    def length(self): return sum(dist(a,b) for path in (self.approach,self.transfer) for a,b in zip(path,path[1:]))
    def frames(self): return [(q,'APROXIMAR') for q in self.approach]+[(self.approach[-1],'SEGURAR')]+[(q,'TRANSPORTAR') for q in self.transfer]+[(self.transfer[-1],'SOLTAR')]

def verify(plan,s):
    if not plan.approach or not plan.transfer: return False
    if dist(plan.approach[0],s.initial)>1e-7 or dist(plan.approach[-1],plan.transfer[0])>1e-7: return False
    if dist(fk(plan.approach[-1],s.lengths)[-1],s.source)>1e-6 or dist(fk(plan.transfer[-1],s.lengths)[-1],s.target)>1e-6: return False
    for path,carry in [(plan.approach,False),(plan.transfer,True)]:
        if not all(valid(q,s,carry) for q in path): return False
        if not all(edge(a,b,s,carry) is not None for a,b in zip(path,path[1:])): return False
    return True

def plan_task(s,seed=42,preferred=None):
    validate_scene(s)
    starts,ends=ik(s.source,s.lengths),ik(s.target,s.lengths)
    if not starts or not ends: raise PlanError('Alvo fora do alcance ou limite articular')
    candidates=[(i,j,a,b) for i,a in enumerate(starts) for j,b in enumerate(ends)]
    if preferred: candidates.sort(key=lambda c:f'{c[0]}:{c[1]}'!=preferred)
    solutions=[]
    for i,j,a,b in candidates:
        try:
            rng=Random(seed+i*101+j*17)
            p=Plan(route(s.initial,a,s,False,rng),route(a,b,s,True,rng),f'{i}:{j}',seed)
            if verify(p,s):
                if preferred==p.strategy: return p
                solutions.append(p)
        except PlanError: continue
    if not solutions: raise PlanError('Nenhuma estratégia validada')
    return min(solutions,key=lambda p:p.length())

def scene_dict(s): return asdict(s)
