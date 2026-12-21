"""Execução nativa isolada, com fallback identificado e contratos limitados."""
import importlib.metadata
import json
import multiprocessing as mp
import tempfile
import time
from pathlib import Path

import numpy as np
from . import adapters, fallbacks, native_runtime

NATIVE={'symbolic':'pysr','dynamics':'pysindy','causal':'dowhy'}
GRAPH='digraph { Z -> T; Z -> Y; T -> Y; }'


class EngineUnavailable(RuntimeError):
    """Falha operacional, não falha de identificação científica."""


def vector(v,name,nmin=8):
    a=np.asarray(v,float)
    if a.ndim!=1 or not nmin<=len(a)<=100000 or not np.isfinite(a).all():
        raise ValueError(f'{name}: vetor finito, {nmin}–100000 valores')
    return a


def prepare(task,data):
    if task=='symbolic':
        x,y=vector(data['x'],'x',16),vector(data['y'],'y',16)
        n=len(x)*3//4
        if len(x)!=len(y) or len(np.unique(x[:n]))<3:
            raise ValueError('Pares e três valores distintos no treino obrigatórios')
        it=data.get('iterations',40)
        if not isinstance(it,int) or not 1<=it<=100: raise ValueError('Iterações: 1–100')
        return {'x':x.tolist(),'y':y.tolist(),'iterations':it}
    if task=='dynamics':
        t=vector(data['time'],'tempo',12); x=np.asarray(data['states'],float)
        if x.shape!=(len(t),2) or not np.isfinite(x).all() or np.any(np.diff(t)<=0):
            raise ValueError('Dois estados finitos e tempo estritamente crescente')
        window=data.get('smooth_window',1)
        if type(window) is not int or (window!=1 and (window<5 or window>51 or window%2==0 or window>len(t)-len(t)*3//4)):
            raise ValueError('Janela de suavização: 1 ou ímpar 5–51, menor que a partição de teste')
        return {'time':t.tolist(),'states':x.tolist(),'smooth_window':window}
    if task=='causal':
        t,z,y=(vector(data[k],k,20) for k in ('t','z','y'))
        if len(t)!=len(z) or len(t)!=len(y): raise ValueError('Vetores pareados')
        if data.get('assume_dag') is not True:
            raise ValueError('Confirme Z→T, Z→Y, T→Y, linearidade e ausência de confundimento não medido')
        a=np.column_stack([np.ones(len(t)),t,z])
        if np.linalg.matrix_rank(a)<3 or np.linalg.cond(a)>1e10:
            raise ValueError('Desenho causal singular ou mal condicionado')
        return {'t':t.tolist(),'z':z.tolist(),'y':y.tolist(),'assume_dag':True}
    raise ValueError(f'Tarefa desconhecida: {task}')


def rmse(y,p):
    return float(np.sqrt(np.mean((np.asarray(y)-np.asarray(p))**2)))


def derivative(x,t,window):
    if window==1:return np.gradient(x,t,axis=0,edge_order=2)
    # Ajuste polinomial local quadrático centrado, apenas dentro de cada partição.
    out=np.empty_like(x);half=window//2
    for i in range(len(t)):
        start=max(0,min(i-half,len(t)-window))
        dt=t[start:start+window]-t[i]
        scale=max(abs(dt))
        u=dt/scale
        a=np.column_stack([u**0,u,u*u])
        out[i]=np.linalg.lstsq(a,x[start:start+window],rcond=None)[0][1]/scale
    return out


def dynamics_split(data):
    x,t=np.asarray(data['states']),np.asarray(data['time']);n=len(t)*3//4
    w=data.get('smooth_window',1)
    return x[:n],t[:n],derivative(x[:n],t[:n],w),x[n:],derivative(x[n:],t[n:],w)


def _native(task,d):
    if task=='symbolic':
        x,y=np.asarray(d['x']),np.asarray(d['y']);n=len(x)*3//4
        model=adapters.symbolic(x[:n,None],y[:n],d['iterations'])
        pred=model.predict(x[n:,None])
        return {'engine':'pysr','equation':str(model.sympy()),'rmse_test':rmse(y[n:],pred),
                'test_n':len(pred),'test_predictions':pred.tolist(),'limitation':'Busca limitada aos operadores configurados; teste reservado.'}
    if task=='dynamics':
        import pysindy as ps
        x,t,dx,xt,dxt=dynamics_split(d)
        model=ps.SINDy(feature_library=ps.PolynomialLibrary(degree=2),optimizer=ps.STLSQ(threshold=.02))
        model.fit(x,t=t,x_dot=dx)
        return {'engine':'pysindy','terms':model.get_feature_names(),'coefficients':model.coefficients().T.tolist(),
                'equations':model.equations(),'rmse_test':rmse(dxt,model.predict(xt)),'test_n':len(xt),
                'limitation':'Derivadas estimadas em treino e teste independentes; não valida previsão autônoma de trajetória.'}
    if task=='causal':
        import pandas as pd
        r=adapters.causal(pd.DataFrame({'T':d['t'],'Z':d['z'],'Y':d['y']}),'T','Y',GRAPH)
        r.update(engine='dowhy',effect=r['estimate'],dag=GRAPH)
        return r
    raise ValueError(task)


def _fallback(task,d):
    if task=='symbolic':
        x,y=np.asarray(d['x']),np.asarray(d['y']);n=len(x)*3//4
        r=fallbacks.polynomial(x[:n],y[:n]);p=np.polynomial.polynomial.polyval(x[n:],r['coefficients'])
        r.update(rmse_test=rmse(y[n:],p),test_n=len(p),test_predictions=p.tolist(),limitation='Família quadrática fixa; não regressão simbólica irrestrita.')
        return r
    if task=='dynamics':
        x,t,dx,xt,dxt=dynamics_split(d);a,b=xt.T
        r=fallbacks.dynamic(x,dx); p=np.column_stack([a**0,a,b,a*a,a*b,b*b])@np.asarray(r['coefficients'])
        r.update(rmse_test=rmse(dxt,p),test_n=len(p),limitation='Biblioteca quadrática fixa; derivadas por diferenças finitas.')
        return r
    if task=='causal':
        r=fallbacks.adjusted(d['t'],d['z'],d['y']);r.update(dag=GRAPH)
        return r
    raise ValueError(task)


def _worker(task,d,path):
    try:
        r=_native(task,d);r['version']=importlib.metadata.version(NATIVE[task])
        envelope={'result':r};json.dumps(envelope,allow_nan=False)
    except (ImportError,OSError) as e:
        envelope={'unavailable':f'{type(e).__name__}: {str(e)[:1000]}'}
    except Exception as e:
        # Do not silently substitute OLS for failure of identification.
        key='unavailable' if task!='causal' and isinstance(e,RuntimeError) else 'error'
        envelope={key:f'{type(e).__name__}: {str(e)[:1000]}'}
    Path(path).write_text(json.dumps(envelope,allow_nan=False),encoding='utf-8')


def _isolated(task,d,timeout):
    if native_runtime.bundled_info() is not None:
        try:return native_runtime.invoke({'action':'execute','task':task,'data':d},timeout)
        except native_runtime.RuntimeUnavailable as exc:raise EngineUnavailable(str(exc)) from exc
    with tempfile.TemporaryDirectory(prefix='heureka-') as directory:
        path=Path(directory)/'result.json'
        p=mp.get_context('spawn').Process(target=_worker,args=(task,d,str(path)))
        p.start()
        try:
            p.join(timeout)
            if p.is_alive():
                p.terminate();p.join(3)
                if p.is_alive():p.kill();p.join()
                raise EngineUnavailable(f'Limite de {timeout}s excedido')
            if not path.is_file(): raise EngineUnavailable(f'Worker terminou sem resultado ({p.exitcode})')
            reply=json.loads(path.read_text(encoding='utf-8'))
            if 'unavailable' in reply:raise EngineUnavailable(reply['unavailable'])
            if 'error' in reply:raise ValueError(reply['error'])
            return reply['result']
        finally:
            if p.is_alive():p.terminate();p.join()
            p.close()


def execute(task,data,mode='auto',timeout=60):
    """auto: nativo→fallback operacional; native: estrito; fallback: offline."""
    if mode not in ('auto','native','fallback') or not 0<timeout<=1800:raise ValueError('Modo/timeout inválido')
    d=prepare(task,data);start=time.monotonic();reason=None
    if mode=='fallback':r=_fallback(task,d)
    else:
        try:
            if not adapters.availability()[NATIVE[task]]:raise EngineUnavailable(f'{NATIVE[task]} não instalado')
            r=_isolated(task,d,timeout)
        except EngineUnavailable as e:
            if mode=='native':raise
            reason=str(e);r=_fallback(task,d)
    if task=='dynamics':r['smooth_window']=d['smooth_window']
    r.update(requested_mode=mode,fallback_reason=reason,elapsed_seconds=round(time.monotonic()-start,6))
    if mode=='fallback' or reason:r['version']=np.__version__
    json.dumps(r,allow_nan=False)
    return r
