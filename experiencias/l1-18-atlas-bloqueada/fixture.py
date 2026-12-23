"""L1-18 standalone ESCALA N0 synthetic task-scheduling oracle.
ATLAS consumer unavailable; no real equipment scheduling."""
from pathlib import Path
import sys,json,itertools,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
def exact(d,m):
    return min(max(sum(v for i,v in enumerate(d) if alloc[i]==j) for j in range(m)) for alloc in itertools.product(range(m),repeat=len(d)))
def one(d,m):
    names=[f'worker{i}' for i in range(m)];j=[{'nome':f'job{i}','minutos':v} for i,v in enumerate(d)]
    r=native('escala',{'maquinas':names,'trabalhos':j},{'voltas':500,'semente':7})
    optimal=exact(d,m)
    plan=r['plano'];ordered=sorted(x['trabalho'] for x in plan)
    valid=ordered==sorted(x['nome'] for x in j) and all(x['maquina'] in names and abs(x['termina']-x['comeca']-d[int(x['trabalho'][3:])])<.001 for x in plan)
    for n in names:
        xs=sorted((x['comeca'],x['termina']) for x in plan if x['maquina']==n)
        valid=valid and all(a[1]<=b[0] for a,b in zip(xs,xs[1:]))
    valid=valid and abs(max(x['termina'] for x in plan)-r['termina_tudo_em'])<.001
    return {'durations':d,'m':m,'exact':optimal,'actual':r['termina_tudo_em'],'certificate':r['e_o_melhor_possivel'],'lower_bound':r['impossivel_melhor_que'],
       'valid_plan':valid,'pass':valid and r['termina_tudo_em']==optimal and (not r['e_o_melhor_possivel'] or r['termina_tudo_em']==optimal)}
def main():
    cases=[one([3,7,5,8,4],2),one([11,9,7,6,5,4],3),one([1,1,8,8],2)]
    try:native('escala',{'maquinas':[],'trabalhos':[{'nome':'a','minutos':3}]},{'voltas':50})
    except RuntimeError:bad=True
    else:bad=False
    rec={'scope':'ESCALA N0 independent exhaustive schedule toy fixture; ATLAS kernel unavailable, only connector source. No real equipment or optimization dependency executed.',
         'cases':cases,'empty_workers_rejected':bad,'gate':all(x['pass'] for x in cases) and bad}
    (ROOT/'receipt-l1-18-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()

