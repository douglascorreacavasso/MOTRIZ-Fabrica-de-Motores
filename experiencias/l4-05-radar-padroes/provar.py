from pathlib import Path
import sys,json,hashlib,time,math,ast
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
HEU=BASE/'L1-05-heureka-candidato';MET=BASE/'L3-01-metron-candidato'/'perfil'/'motores'/'metron'/'0.1.1';MIC=BASE/'L3-13-kairos'/'micro-source.py'
sys.path[:0]=[str(MET),str(HEU),str(BASE/'L2-25-contador-tentativas'),str(BASE/'deps-numpy-audit')]
from heureka.engines import execute
from motor import executar
from auditoria_temporal import placar
import numpy as np
ns={'np':np,'math':math}
for n in ast.parse(MIC.read_text(encoding='utf-8-sig')).body:
    if isinstance(n,ast.FunctionDef) and n.name in ('_number','geometry'):exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_micro','exec'),ns)
def main():
    t=time.perf_counter();x=[i/20-2 for i in range(80)];y=[1+2*a+.5*a*a for a in x];z=[a**3 for a in x];sha=hashlib.sha256(json.dumps([x,y,z]).encode()).hexdigest()
    a=execute('symbolic',{'x':x,'y':y},mode='fallback');b=execute('symbolic',{'x':x,'y':z},mode='fallback')
    geom=ns['geometry'](x,y);m=executar({'tipo':'numeros','dado':y})
    verdict=json.loads((BASE/'L3-23-veredito'/'receipt-l3-23.json').read_text(encoding='utf8'))
    score=placar([int(a['rmse_test']<.05),int(b['rmse_test']<.05)],[1,0])
    checks={'quadratic_fit':a['rmse_test']<.05,'cubic_not_supported':b['rmse_test']>.05,'metron_mean':abs(m['medidas']['media']-sum(y)/len(y))<1e-5,'curvature_constant':all(abs(p['d2']-1)<1e-7 for p in geom['points']),'veredito_checks':verdict['pass_fixture'] is True,'input_invariance':hashlib.sha256(json.dumps([x,y,z]).encode()).hexdigest()==sha}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'rmse_quadratic':float(a['rmse_test']),'rmse_cubic':float(b['rmse_test']),'mrc_score':score,'latency_ms':(time.perf_counter()-t)*1000,'scope':'actual HEUREKA fallback/MRCF geometry/METRON legacy/MRC descriptive on artificial formulas, prior VEREDITO math receipt, no new scientific inference or extrapolation, no native media/production'}
    (ROOT/'receipt-l4-05.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
