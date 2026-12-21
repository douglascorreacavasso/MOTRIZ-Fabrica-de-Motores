"""v0.6 geometry only: IK, conservative capsule CCD, morphology/controller evolution."""
import math
import random
from dataclasses import replace
from .topology import Link, Topology, scalar, vector, dump
from . import kinematics as k
import json


def chain(t, tip):
    links = {p.name:p for p in t.validate().links}
    if tip not in links: raise ValueError('Ponta desconhecida')
    path=[]
    while tip is not None:
        p=links[tip]; path.append(p); tip=p.parent
    return list(reversed(path))


def endpoint(t, tip, q, local=(0,0,0)):
    p=k.forward(t,q)[tip]
    return k.add(p.center,k.mv(p.matrix,local))


def solve3(a,b):
    rows=[list(r)+[v] for r,v in zip(a,b)]
    for i in range(3):
        j=max(range(i,3),key=lambda j:abs(rows[j][i]));rows[i],rows[j]=rows[j],rows[i]
        d=rows[i][i];rows[i]=[x/d for x in rows[i]]
        for j in range(3):
            if i!=j:
                d=rows[j][i];rows[j]=[x-d*y for x,y in zip(rows[j],rows[i])]
    return tuple(r[-1] for r in rows)


def ik(t, tip, target, initial=None, local=(0,0,0), tol=1e-5, max_iter=150, damping=.015):
    """Position-only DLS Jacobian, projected limits and backtracking. No collision constraints."""
    if not vector(target,-100,100) or not vector(local,-5,5) or not scalar(tol,1e-9,.1) or not scalar(damping,1e-6,1) or type(max_iter)!=int or not 1<=max_iter<=1000: raise ValueError('Parâmetros IK inválidos')
    path=chain(t,tip); joints=[p for p in path if p.joint!='fixed']; q=dict(initial or {});k.forward(t,q)
    if not joints: raise ValueError('Cadeia sem juntas móveis')
    for p in joints:q.setdefault(p.name,0.)
    def clamp(p,v):return max(p.lower,min(p.upper,v)) if p.joint!='continuous' else max(-1e6,min(1e6,v))
    trace=[]; status='max_iter'
    for i in range(max_iter+1):
        poses=k.forward(t,q); pp=poses[tip]; xyz=k.add(pp.center,k.mv(pp.matrix,local)); e=k.sub(target,xyz); err=math.hypot(*e);trace.append(err)
        if err<=tol:status='converged';break
        if i==max_iter:break
        cols=[]
        for p in joints:
            a=k.mv(poses[p.parent].matrix,p.axis); cols.append(a if p.joint=='prismatic' else k.cross(a,k.sub(xyz,poses[p.name].pivot)))
        mat=[[sum(c[r]*c[s] for c in cols)+(damping*damping if r==s else 0) for s in range(3)] for r in range(3)]
        v=solve3(mat,e); dq=[k.dot(c,v) for c in cols]; step=min(1.,.35/max(max(map(abs,dq)),1e-15)); dq=[d*step for d in dq]
        for n in range(16):
            candidate={**q,**{p.name:clamp(p,q[p.name]+d*2**-n) for p,d in zip(joints,dq)}}
            if math.dist(endpoint(t,tip,candidate,local),target)<err-1e-13:q=candidate;break
        else:status='stalled_or_limited';break
    return dict(status=status,converged=status=='converged',iterations=len(trace)-1,error_m=trace[-1],target_m=list(target),position_m=list(endpoint(t,tip,q,local)),joints=q,trace_m=trace)


def point_segment(p,a,b):
    u=k.sub(b,a);d=k.dot(u,u);s=max(0,min(1,k.dot(k.sub(p,a),u)/d)) if d else 0
    return math.dist(p,k.add(a,k.scale(u,s)))


def segment_distance(a,b,c,d):
    """Minimum distance of two finite 3D segments, incl. degenerate/parallel."""
    u=k.sub(b,a);v=k.sub(d,c);w=k.sub(a,c);A=k.dot(u,u);B=k.dot(u,v);C=k.dot(v,v);D=k.dot(u,w);E=k.dot(v,w)
    best=min(point_segment(a,c,d),point_segment(b,c,d),point_segment(c,a,b),point_segment(d,a,b))
    det=k.dot(k.cross(u,v),k.cross(u,v))
    if det>0:
        s=(B*E-C*D)/det;t=(A*E-B*D)/det
        if 0<=s<=1 and 0<=t<=1:best=min(best,math.hypot(*k.add(w,k.sub(k.scale(u,s),k.scale(v,t)))))
    return best


def clearance(a,b):
    return segment_distance(a[0],a[1],b[0],b[1])-a[2]-b[2]


def interval_ccd(distance, speed_bound, tol=1e-5, max_nodes=20000):
    """Lipschitz branch and bound on [0,1]. Clear intervals certified up to FP margin.
    Unresolved intervals never reported as clear. Hit witness is an evaluated time.
    """
    if not math.isfinite(speed_bound) or speed_bound<0 or not 0<tol<=.1 or max_nodes<1:raise ValueError('Parâmetros CCD inválidos')
    cache={};nodes=0;unresolved=[];witness=None;stack=[(0.,1.)]
    def value(x):
        if x not in cache:cache[x]=distance(x)
        return cache[x]
    while stack and nodes<max_nodes:
        lo,hi=stack.pop();nodes+=1;m=(lo+hi)/2
        vals=[(value(x),x) for x in (lo,m,hi)]
        if not all(math.isfinite(v) for v,_ in vals):raise ValueError('Distância não finita')
        if min(v for v,_ in vals)<=0:
            hit=min(x for v,x in vals if v<=0);witness=hit if witness is None else min(witness,hit)
        if witness is not None and lo>=witness:continue
        # nearest sample at most interval/4 away; numerical guard
        if min(v for v,_ in vals)>speed_bound*(hi-lo)/4+1e-10:continue
        if hi-lo<=tol:unresolved.append((lo,hi));continue
        stack.extend(((m,hi),(lo,m)))
    unresolved.extend(stack)
    relevant=[x for x in unresolved if witness is None or x[0]<witness]
    return dict(status='hit' if witness is not None else 'possible' if relevant else 'clear',witness_fraction=witness,earliest_possible_fraction=min([x[0] for x in relevant]+([witness] if witness is not None else []),default=None),evaluations=len(cache),intervals=nodes,unresolved_intervals=len(relevant),tolerance_fraction=tol)


def linear_ccd(a0,a1,b0,b1,**kw):
    """Capsule endpoints interpolate linearly; radii fixed. Each capsule=(a,b,r)."""
    for c in (a0,a1,b0,b1):
        if not vector(c[0],-1000,1000) or not vector(c[1],-1000,1000) or not scalar(c[2],0,100):raise ValueError('Cápsula inválida')
    if a0[2]!=a1[2] or b0[2]!=b1[2]:raise ValueError('Raio deve ser fixo')
    def interp(a,b,s):return tuple(k.add(k.scale(x,1-s),k.scale(y,s)) for x,y in zip(a[:2],b[:2]))+(a[2],)
    bound=max(math.dist(x,y) for x,y in zip(a0[:2],a1[:2]))+max(math.dist(x,y) for x,y in zip(b0[:2],b1[:2]))
    return interval_ccd(lambda s:clearance(interp(a0,a1,s),interp(b0,b1,s)),bound,**kw)


def capsule(p):
    i=max(range(3),key=lambda i:p.half[i]);u=k.scale(p.axes[i],p.half[i]);r=math.hypot(*(p.half[j] for j in range(3) if j!=i))
    return k.sub(p.center,u),k.add(p.center,u),r


def articulated_ccd(t,start,end,a,b,**kw):
    """Conservative bounding capsules on actual interpolated joint trajectory."""
    k.forward(t,start);k.forward(t,end)
    if a==b:raise ValueError('Selecione dois links distintos')
    keys=set(start)|set(end);delta={n:end.get(n,0)-start.get(n,0) for n in keys}
    def bound(name):
        path=chain(t,name); reach=math.hypot(*path[-1].pivot)+max(path[-1].size)/2; speed=0.
        for p in reversed(path[1:]):
            if p.joint=='prismatic':
                speed+=abs(delta.get(p.name,0));reach+=max(abs(start.get(p.name,0)),abs(end.get(p.name,0)))
            elif p.joint in ('revolute','continuous'):speed+=abs(delta.get(p.name,0))*reach
            reach+=math.hypot(*k.add(p.offset,p.pivot))+math.hypot(*path[path.index(p)-1].pivot)
        return speed
    def f(s):
        poses=k.forward(t,{n:start.get(n,0)+s*delta[n] for n in keys});return clearance(capsule(poses[a]),capsule(poses[b]))
    return dict(pair=[a,b],**interval_ccd(f,bound(a)+bound(b),**kw))


def preset(kind, scale=1., width=1., mass=1.):
    """Parameterized templates in native topology format. Units SI; conceptual shapes."""
    if not all(scalar(x,.5,2) for x in (scale,width,mass)):raise ValueError('Escalas: 0,5 a 2')
    root=Link('base',None,(.16,.16,.12),1.)
    def link(n,p,l,offset,pivot,axis=(0,1,0),joint='revolute',w=.06):return Link(n,p,(w,w,l),l*2,offset,joint,axis,-1.5,1.5,pivot=pivot)
    if kind in ('braco','perna'):
        sign=1 if kind=='braco' else -1; lengths=(.32,.26,.12) if kind=='braco' else (.36,.34,.16);names=('superior','inferior','ponta');parts=[root];prev=.12
        for i,(n,l) in enumerate(zip(names,lengths)):
            parts.append(link(n,parts[-1].name,l,(0,0,sign*(prev+l)/2),(0,0,-sign*l/2),joint='fixed' if i==2 else 'revolute'));prev=l
    elif kind in ('mao','garra'):
        parts=[root]; count=5 if kind=='mao' else 2; l=.10 if kind=='mao' else .16
        for i in range(count):
            n=f'dedo{i+1}';x=(i-(count-1)/2)*(.035 if kind=='mao' else .10)
            parts.extend([link(n,'base',l,(x,0,.06+l/2),(0,0,-l/2),w=.024),link(n+'_ponta',n,l*.65,(0,0,l*.825),(0,0,-l*.325),w=.022)])
    else:raise ValueError('Modelo desconhecido')
    return Topology(tuple(replace(p,size=(p.size[0]*width*scale,p.size[1]*width*scale,p.size[2]*scale),mass=p.mass*mass*scale**3,offset=k.scale(p.offset,scale),pivot=k.scale(p.pivot,scale)) for p in parts)).validate()


def coevolve(t,tip,targets,seed=42,population=24,generations=30):
    """Jointly optimize isotropic link scales and a per-target joint-setpoint policy.
    Geometry/task fitness only; no dynamics, training of neural controller or hardware.
    """
    path=chain(t,tip);names=[p.name for p in path[1:]];joints=[p for p in path if p.joint!='fixed']
    if not names or not joints or len(t.links)>32 or any(p.joint=='continuous' for p in joints) or not 1<=len(targets)<=8 or not all(vector(v,-10,10) for v in targets) or type(population)!=int or not 4<=population<=100 or type(generations)!=int or not 1<=generations<=100:raise ValueError('Experimento inválido')
    rng=random.Random(seed);bounds=[(.7,1.3)]*len(names)+[(p.lower,p.upper) for _ in targets for p in joints];m=len(names)
    # isotropic scale on chain links; update child offsets by preserving joint anchors, including branches
    def morph(g):
        factors=dict(zip(names,g));parts=[];by={p.name:p for p in t.links}
        for p in t.links:
            s=factors.get(p.name,1.);ps=factors.get(p.parent,1.);pivot=k.scale(p.pivot,s);offset=k.sub(k.scale(k.add(p.offset,p.pivot),ps),pivot)
            parts.append(replace(p,size=k.scale(p.size,s),mass=p.mass*s**3,pivot=pivot,offset=offset))
        return Topology(tuple(parts)).validate()
    def evaluate(g):
        try:robot=morph(g)
        except ValueError:return -1e9,None
        errors=[];pen=0;eff=0;policy=[];prev=[0.]*len(joints);adj={frozenset((p.name,p.parent)) for p in robot.links}
        for i,target in enumerate(targets):
            vals=g[m+i*len(joints):m+(i+1)*len(joints)];q=dict(zip((p.name for p in joints),vals));policy.append(q);r=k.analyze(robot,q)
            errors.append(math.dist(r['centers_m'][tip],target));pen+=sum(frozenset(pair) not in adj for pair in r['collisions']);eff+=sum(abs(x-y) for x,y in zip(vals,prev));prev=vals
        mass=sum(p.mass for p in robot.links);loss=sum(errors)/len(errors)+.025*mass+.01*eff+.2*pen
        return -loss,dict(topology=json.loads(dump(robot)),controller=policy,errors_m=errors,mass_kg=mass,motion_proxy=eff,nonadjacent_overlaps=pen,genes=list(g))
    base=[1.]*m+[0.]*(len(bounds)-m);pop=[base]+[[rng.uniform(*b) for b in bounds] for _ in range(population-1)];history=[];evaluations=0
    for gen in range(generations):
        scored=sorted(((evaluate(g)[0],g) for g in pop),key=lambda x:x[0],reverse=True);evaluations+=population
        history.append(dict(generation=gen+1,best=scored[0][0],mean=sum(s for s,g in scored)/population))
        elites=[g for s,g in scored[:max(2,population//4)]];pop=[elites[0]]
        while len(pop)<population:
            a,b=rng.choice(elites),rng.choice(elites);pop.append([max(lo,min(hi,rng.choice((x,y))+rng.gauss(0,.10*(hi-lo)))) for x,y,(lo,hi) in zip(a,b,bounds)])
    score,detail=evaluate(scored[0][1]);return dict(backend='geometric_coevolution',seed=seed,evaluations=evaluations,history=history,best_fitness=score,best=detail,targets_m=targets,tip=tip)
