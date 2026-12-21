"""Numerical 2-D soft-body locomotion, SI units, no analytical fitness proxy."""
import math
import time
import numpy as np

EDGES = ((0,1),(0,2),(1,3),(2,3),(0,3),(1,2))
DIM = 14

def backend(name='auto'):
    if name not in ('auto','numpy','torch','cuda'):
        raise ValueError('Backend inválido')
    if name != 'numpy':
        try:
            import torch
            if torch.cuda.is_available() and name in ('auto','cuda'):
                return torch,'cuda',''
            if name=='torch':
                return torch,'cpu',''
            return np,'cpu','CUDA indisponível; NumPy CPU'
        except (ImportError,OSError,RuntimeError):
            return np,'cpu','PyTorch indisponível; NumPy CPU'
    return np,'cpu',''

def simulate(genomes, device='auto', steps=600, dt=.005, gravity=9.81, friction=.8, trace=False):
    """Four unit point masses, evolved width/height and six driven springs, Coulomb friction."""
    selected=backend(device)
    try:
        return _simulate(genomes, selected, steps, dt, gravity, friction, trace)
    except (RuntimeError,OSError) as exc:
        if selected[1]!='cuda':raise
        return _simulate(genomes, (np,'cpu','Falha CUDA; NumPy CPU: '+str(exc)[:200]), steps, dt, gravity, friction, trace)

def _simulate(genomes, selected, steps, dt, gravity, friction, trace):
    g=np.asarray(genomes,dtype=np.float64)
    if g.ndim!=2 or g.shape[1]!=DIM or not 1<=len(g)<=4096 or not np.isfinite(g).all() or (abs(g)>1).any():
        raise ValueError('Genomas inválidos')
    if not 1<=steps<=2400 or not 0<dt<=.005 or not 0<=gravity<=20 or not 0<=friction<=2:
        raise ValueError('Parâmetros físicos inválidos')
    xp,dev,note=selected; is_torch=xp is not np
    def arr(x):return xp.as_tensor(x,dtype=xp.float64,device=dev) if is_torch else np.asarray(x,dtype=np.float64)
    def cpu(x):return x.detach().cpu().numpy() if is_torch else x
    def total(x,axis):return x.sum(dim=axis) if is_torch else x.sum(axis=axis)
    def clip(x,lo,hi):return xp.clamp(x,min=lo,max=hi) if is_torch else np.clip(x,lo,hi)
    def zeros(shape):return xp.zeros(shape,dtype=xp.float64,device=dev) if is_torch else np.zeros(shape)
    g=arr(g); n=len(g)
    p=zeros((n,4,2));width=.30+.10*g[:,12];height=.45+.15*g[:,13]
    p[:,0,0]=-width;p[:,1,0]=width;p[:,2,0]=-width;p[:,3,0]=width
    p[:,:,1]=.05;p[:,2,1]+=height;p[:,3,1]+=height
    v=zeros((n,4,2));work=zeros((n,));hits=zeros((n,));frames=[]
    rest=[xp.sqrt(total((p[:,j]-p[:,i])**2,1)) for i,j in EDGES]
    for t in range(steps):
        f=-.15*v;f[:,:,1]-=gravity
        phase=2*math.pi*1.6*t*dt
        for k,(i,j) in enumerate(EDGES):
            delta=p[:,j]-p[:,i]; length=xp.sqrt(total(delta*delta,1)+1e-12); direction=delta/length[:,None]
            target=rest[k]*(1+.22*g[:,k]*xp.sin(phase+math.pi*g[:,k+6]))
            speed=total((v[:,j]-v[:,i])*direction,1)
            force=(180*(length-target)+3*speed)[:,None]*direction
            f[:,i]+=force;f[:,j]-=force
            work+=abs(total(force*(v[:,j]-v[:,i]),1))*dt
        v=v+dt*f;p=p+dt*v
        contact=p[:,:,1]<.05
        normal=xp.where(contact,clip(-v[:,:,1],0,None),zeros((n,4)))
        tangential=xp.minimum(abs(v[:,:,0]),friction*normal)
        v[:,:,0]-=xp.sign(v[:,:,0])*tangential
        v[:,:,1]+=normal;p[:,:,1]=clip(p[:,:,1],.05,None)
        hits+=total(contact,1)
        if trace and t%10==0:frames.append(cpu(p[:1]).copy()[0].tolist())
    displacement=cpu(total(p[:,:,0],1)/4)
    return {'fitness':displacement.tolist(),'work':cpu(work).tolist(),'contacts':cpu(hits).tolist(),'positions':cpu(p).tolist(),'frames':frames,'backend':'torch-'+dev if is_torch else 'numpy-cpu','fallback':note,'seconds_simulated':steps*dt}

def evolve(method='own',seed=42,population=24,generations=12,device='auto',steps=600):
    """Equal budgets: initial population plus generations of trials. SciPy DE optional."""
    if method not in ('own','scipy','deap') or not 8<=population<=128 or not 1<=generations<=50:
        raise ValueError('Configuração fora dos limites')
    rng=np.random.default_rng(seed); initial=rng.uniform(-1,1,(population,DIM)); history=[]; best=-math.inf; champion=None; evaluations=0; begin=time.perf_counter(); actual=method; reason=''
    if method=='scipy':
        try:from scipy.optimize import differential_evolution
        except ImportError:actual='own';reason='SciPy indisponível'
    if method=='deap':
        try:from deap import tools
        except ImportError:actual='own';reason='DEAP indisponível'
    def assess(batch):
        nonlocal best,champion,evaluations
        result=simulate(batch,device,steps); scores=np.array(result['fitness']); i=int(scores.argmax());evaluations+=len(batch)
        if scores[i]>best:best=float(scores[i]);champion=np.array(batch[i]).copy()
        history.append({'generation':len(history),'evaluations':evaluations,'best_m':best,'batch_mean_m':float(scores.mean()),'backend':result['backend']})
        return scores
    if actual=='scipy':
        differential_evolution(lambda x:-assess(x.T),[(-1,1)]*DIM,init=initial,maxiter=generations,polish=False,vectorized=True,updating='deferred',rng=rng,tol=0,atol=0,strategy='best1bin')
    else:
        pop=initial.copy();scores=assess(pop)
        if actual=='deap':
            import random
            # DEAP operators use global random; preserve caller state even on failure.
            state=random.getstate();random.seed(seed)
        try:
            for _ in range(generations):
                if actual=='deap':
                    children=[]
                    for _ in range(population):
                        a,b,c,d=rng.integers(0,population,4)
                        x=pop[a if scores[a]>=scores[b] else b].tolist();y=pop[c if scores[c]>=scores[d] else d].tolist()
                        tools.cxBlend(x,y,alpha=.25);tools.mutGaussian(x,mu=0,sigma=.20,indpb=.35);children.append(x)
                    trial=np.clip(children,-1,1)
                else:
                    trial=np.clip(pop[rng.integers(0,population,population)]+rng.normal(0,.20,pop.shape),-1,1)
                new=assess(trial);replace=new>scores;pop[replace]=trial[replace];scores[replace]=new[replace]
        finally:
            if actual=='deap':random.setstate(state)
    replay=simulate(champion[None,:],device,steps,trace=True)
    return {'requested':method,'method':actual,'fallback':reason,'seed':seed,'evaluations':evaluations,'history':history,'best_m':best,'genome':champion.tolist(),'replay':replay,'wall_seconds':time.perf_counter()-begin}
