from pathlib import Path
import sys,json,math,ast,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
P=BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1';sys.path.insert(0,str(P))
from p_v31 import conformidade
source=ROOT/'timeline-source.py';ns={'math':math}
node=next(n for n in ast.parse(source.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name=='instante_previa')
exec(compile(ast.Module(body=[node],type_ignores=[]),'timeline_pure','exec'),ns)
def replay(events):
    moments=[ns['instante_previa'](x[0],4.0) for x in events]
    if any(y<x for x,y in zip(moments,moments[1:])):raise ValueError('time order')
    r=conformidade({'variantes':[['ver','comparar','revisar']], 'observado':[x[1] for x in events]})
    return {'distance':r['distancia'],'conforme':r['conforme'],'time':moments,'execute':False}
def main():
    good=replay([(0,'ver'),(1,'comparar'),(4,'revisar')]);bad=replay([(0,'ver'),(2,'revisar')])
    try:replay([(2,'ver'),(1,'revisar')])
    except ValueError:reject=True
    else:reject=False
    checks={'same_sequence':good['conforme'],'missing_step':bad['distance']==1 and not bad['conforme'],'end_frame_clamp':good['time'][-1]==3.75,'bad_time_rejected':reject,'no_execution':not good['execute']}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'good':good,'bad':bad,'source_sha':hashlib.sha256(source.read_bytes()).hexdigest(),'recipe_piece_sha':hashlib.sha256((P/'p_v31.py').read_bytes()).hexdigest(),'scope':'GRAVA TELA pure timestamp function and Fabrica de Receitas sequence conformidade real pieces, synthetic labels only; OTA/PRAXIS previous gates partial and rejected candidate, no recording/replay UI/physical action; full APRENDIZ blocked'}
    (ROOT/'receipt-l3-07.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
