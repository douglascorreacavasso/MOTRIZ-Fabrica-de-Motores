from pathlib import Path
import sys,json,hashlib,math,ast
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'L2-25-contador-tentativas')]
import numpy as np
from auditoria_temporal import placar
ns={'np':np,'math':math}
for file,names in [('astral-source.py',{'juliano','jd_de'}),('micro-source.py',{'_number','geometry'})]:
    for node in ast.parse((ROOT/file).read_text(encoding='utf-8-sig')).body:
        if isinstance(node,ast.FunctionDef) and node.name in names:exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_pure','exec'),ns)
def historical_date(y,m,d,h=0):
    if (y,m)==(1582,10) and 5<=d<=14:raise ValueError('gap in adopted 1582 convention')
    return ns['jd_de'](y,m,d,h)
def main():
    j=historical_date(2000,1,1,12);jump=historical_date(1582,10,15)-historical_date(1582,10,4)
    try:historical_date(1582,10,10)
    except ValueError:gap=True
    else:gap=False
    x=[historical_date(2000,1,i)-historical_date(2000,1,1) for i in range(1,8)]
    g=ns['geometry'](x,[2*t+1 for t in x]);pts=g['points']
    checks={'j2000':abs(j-2451545)<1e-9,'calendar_transition':jump==1,'gap_rejected':gap,'linear_slope':len(pts)>=3 and all(abs(p['d1']-2)<1e-8 for p in pts)}
    score=placar([int(x) for x in checks.values()],[1]*len(checks))
    rec={'checks':checks,'pass_fixture':all(checks.values()),'j2000':j,'transition_days':jump,'derivative_points':len(pts),'mrc_score':score,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('astral-source.py','micro-source.py')},'scope':'ASTRAL pure calendar/Julian day arithmetic under adopted 1582 convention, MRCF analytic linear geometry, MRC descriptive placar; no astrology prediction, personal data, astronomy model, statistical inference or live integrations'}
    (ROOT/'receipt-l3-13.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
