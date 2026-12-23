from pathlib import Path
import sys,json,hashlib,math,random
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
HEU=BASE/'L1-05-heureka-candidato';sys.path[:0]=[str(ROOT),str(HEU),str(BASE/'deps-numpy-audit')]
from heureka.engines import execute
from auditoria_temporal import avaliar
def main():
    actual=[]
    # fixed forty attempts, independent fixture seeds. No adaptive retry or selection.
    for seed in range(500,540):
        rng=random.Random(seed);x=[rng.uniform(-2,2) for _ in range(80)]
        y=[.7+2*t+.45*t*t+(0 if seed%2==0 else .8*t**3) for t in x]
        got=execute('symbolic',{'x':x,'y':y},mode='fallback')
        base=sum(y[:60])/60;baseline=math.sqrt(sum((z-base)**2 for z in y[60:])/20)
        actual.append({'id':seed,'candidate_rmse':float(got['rmse_test']),'baseline_rmse':baseline,'candidate_pass':int(got['rmse_test']<.05),'baseline_pass':int(baseline<.05),'family':'quadratic' if seed%2==0 else 'cubic'})
    req={'operacao':'audit','nome':'synthetic fixed law attempts','candidato':[a['candidate_pass'] for a in actual],'controle':[a['baseline_pass'] for a in actual],'corte':20,'bloco':2,'hipoteses':1}
    r=avaliar(req)
    try:avaliar(dict(req,hipoteses=0))
    except ValueError:bad=True
    else:bad=False
    checks={'40_attempts':len(actual)==40 and len({a['id'] for a in actual})==40,'all_counted':r['exploracao']['n']+r['teste']['n']==40,'quadratic_pass':all(a['candidate_pass']==1 for a in actual if a['family']=='quadratic'),'cubic_failure_preserved':all(a['candidate_pass']==0 for a in actual if a['family']=='cubic'),'retrospective':r['status_cientifico']=='retrospectivo','invalid_hypotheses_rejected':bad}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'attempts':actual,'audit':r,'mrc_source_sha':hashlib.sha256((ROOT/'auditoria_temporal.py').read_bytes()).hexdigest(),'scope':'HEUREKA v1.0 real fallback only and MRC temporal audit pure functions, artificial fixed laws, no scientific promotion, retrospective only'}
    (ROOT/'receipt-l2-25.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps({'checks':checks,'pass_fixture':all(checks.values()),'audit':r}))
if __name__=='__main__':main()
