"""Known-reference experiments for the installed scientific worker (no fallback)."""
import numpy as np
from .engines import execute
from .native_runtime import bundled_info

def run():
    if bundled_info() is None:raise RuntimeError('Runtime privado não instalado')
    x=np.linspace(-2,2,80)
    t=np.linspace(0,18,1001);a=np.exp(-.04*t)*np.cos(t);b=np.exp(-.04*t)*np.sin(t)
    rng=np.random.default_rng(42);z=rng.normal(size=1500);u=z+rng.normal(size=1500)
    cases=[
        ('symbolic','pysr',{'x':x.tolist(),'y':(3*x+2).tolist(),'iterations':40},900,'rmse_test',0,.15),
        ('dynamics','pysindy',{'time':t.tolist(),'states':np.column_stack([a,b]).tolist()},180,'rmse_test',0,.03),
        ('causal','dowhy',{'t':u.tolist(),'z':z.tolist(),'y':(3*u+2*z+rng.normal(size=1500)).tolist(),'assume_dag':True},180,'effect',3,.1)]
    results={}
    for task,engine,data,timeout,metric,expected,tolerance in cases:
        r=execute(task,data,'native',timeout)
        if r['engine']!=engine or r.get('runtime')!='private-science' or r['fallback_reason'] is not None:
            raise RuntimeError(f'{engine}: motor nativo não comprovado')
        if abs(r[metric]-expected)>=tolerance:raise RuntimeError(f'{engine}: tolerância excedida')
        results[engine]={k:r[k] for k in ('engine','version','runtime',metric,'elapsed_seconds')}
    return {'status':'ok','results':results,'scope':'Referências sintéticas; não homologação científica geral.'}
