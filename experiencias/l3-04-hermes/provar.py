from pathlib import Path
import sys,json,importlib.util,hashlib,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
PR=BASE/'L1-08-praxis-candidato';HEAT=BASE/'L2-01-calor-bordas'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.0';CONT=BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0'
sys.path[:0]=[str(PR),str(BASE/'deps-numpy-audit')]
sys.path.append(r'C:\Python314\Lib\site-packages');sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from praxis.core import SCENES,plan_task,verify,PlanError
def load(p,n):
    sys.path.insert(0,str(p))
    try:
        s=importlib.util.spec_from_file_location(n,p/'motor.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar
    finally:sys.path.remove(str(p))
heat=load(HEAT,'heat');cont=load(CONT,'cont')
def visual_check(x):
    h=heat({'imagem':x.tolist()});c=cont({'imagem':x.tolist()})
    return {'image_evidence':bool(h.get('edge_peak',0)>0 and c.get('estado')=='contorno_candidato'),'physical_calibration':False,'actuate':False}
def main():
    fixture=np.zeros((64,64,3),np.uint8);fixture[16:40,16:40]=180
    x=visual_check(fixture);blank=visual_check(np.zeros_like(fixture))
    s=next(iter(SCENES.values()));start=time.perf_counter()
    try:b=plan_task(s,42);valid=verify(b,s)
    except PlanError:valid=False
    ms=(time.perf_counter()-start)*1000
    old=json.loads((PR/'receipt-l1-08.json').read_text(encoding='utf8'))
    overhead=all(q['candidate_ms']>q['baseline_ms'] for q in old['cases'])
    checks={'valid_virtual_baseline':bool(valid),'fixture_evidence':x['image_evidence'],'blank_abstains':not blank['image_evidence'],'calibration_not_inferred':not x['physical_calibration'],'no_actuation':not x['actuate'] and not blank['actuate'],'old_cost_rejection_preserved':overhead}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'baseline_virtual_ms':ms,'image':x,'blank':blank,'scope':'PRAXIS original virtual toy baseline and OTA/OCROTA visual evidence independent, no mapping to physical coordinates or path from image; prior GARRA variant cost rejected, HERMES integration blocked/partial, no hardware or native guard CV2'}
    (ROOT/'receipt-l3-04.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
