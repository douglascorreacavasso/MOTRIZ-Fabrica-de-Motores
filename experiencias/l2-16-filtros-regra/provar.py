from pathlib import Path
import sys,json,hashlib,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motriz import contrato as C
import numpy as np
def filters(img,steps):
    x=np.asarray(img,float)
    if x.ndim!=3 or x.shape[-1]!=3 or not np.isfinite(x).all() or np.min(x)<0 or np.max(x)>1:raise ValueError('image')
    for op,value in steps:
        if not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=2:raise ValueError('parameter')
        if op=='brightness':x=np.clip(x*value,0,1)
        elif op=='saturation':
            gray=x@np.array([.2126,.7152,.0722]);x=np.clip(gray[...,None]+value*(x-gray[...,None]),0,1)
        elif op=='contrast':x=np.clip((x-.5)*value+.5,0,1)
        else:raise ValueError('unknown rule')
    return x
def main():
    x=np.array([[[.2,.4,.6],[.8,.3,.1]],[[.5,.5,.5],[0,1,0]]])
    b=filters(x,[('brightness',.5)]);s=filters(x,[('saturation',0)])
    idt=filters(x,[('brightness',1),('contrast',1),('saturation',1)])
    try:filters(x,[('unknown',1)])
    except ValueError:bad=True
    else:bad=False
    p=BASE/'perfil-motriz-n0'/'motores'/'verniz'/'0.1.0'
    c=C.ler(str(p));r=C.rodar(str(p),[{'entrada':{'cor':[200,30,30],'aspereza':.2},'parametros':C.parametros_padrao(c)}])
    q=r['resultados'][0]; checks={'identity':bool(np.allclose(idt,x)),'brightness':bool(np.allclose(b,x*.5)),'saturation_zero_gray':bool(np.allclose(s[:,:,0],s[:,:,1]) and np.allclose(s[:,:,1],s[:,:,2])),'unknown_reject':bad,'verniz_n0_actual':bool(q.get('ok'))}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'imagine_gate':'blocked: exact IMAGINE source not located in searched own repos, no 37 rules contract','scope':'own array-only three-rule fixture + independent VERNIZ material contract, not IMAGINE integration or texture/brush filters','verniz_contract_sha':hashlib.sha256((p/'motor.json').read_bytes()).hexdigest()}
    (ROOT/'receipt-l2-16.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
