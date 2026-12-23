from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
V=BASE/'L3-10-quimera-parcial';T=BASE/'L2-03-ota-rastreio'/'perfil'/'motores'/'rastreio-de-objeto'/'0.1.0';I=BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0'
sys.path[:0]=[str(T),str(V),str(I),str(BASE/'deps-numpy-audit')];sys.path.append(r'C:\Python314\Lib\site-packages');sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np,cv2
from segmentation import segment_box
from iris.core import automatic
from motor import executar
def main():
    cv2.setRNGSeed(15);y,x=np.indices((96,96));frames=[];scores=[];unchanged=[];start=time.perf_counter()
    for i,dx in enumerate([0,3,6]):
        truth=(x-40-dx)**2+(y-48)**2<=12**2
        a=np.zeros((96,96,3),np.uint8);a[truth]=230;sha=hashlib.sha256(a.tobytes()).hexdigest()
        mask,state=segment_box(a,(24+dx,32,33,33))
        reg=automatic(a,min_area=30)[0];b=reg.metadata()['bbox_xyxy']
        local=truth[32:65,24+dx:57+dx]
        scores.append(float((mask&local).sum()/(mask|local).sum()))
        frames.append({'timestamp':i*.2,'caixas':[[b[0],b[1],b[2]-b[0],b[3]-b[1]]]})
        unchanged.append(sha==hashlib.sha256(a.tobytes()).hexdigest())
    frames.append({'timestamp':.6,'caixas':[]})
    out=executar({'quadros':frames},{'gate_px':12});ids=[[r['track_id'] for r in q['observacoes']] for q in out['quadros']]
    elapsed=(time.perf_counter()-start)*1000
    checks={'iou_three':min(scores)>.9,'one_track':ids==[[1],[1],[1],[]],'no_metric':all(r['center_xyz_m'] is None and r['speed_m_s'] is None for q in out['quadros'] for r in q['observacoes']),'input_unchanged':all(unchanged),'budget_2s':elapsed<2000}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'iou':scores,'ids':ids,'latency_ms':elapsed,'scope':'three generated circle matrices, VOTRA segment, IRIS mask-derived boxes and OTA geometric associations; no camera, sonar OS unavailable/not executed, no person/semantic or metric motion, no real monitoring, native guard CV2/SciPy blocked'}
    (ROOT/'receipt-l4-02.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
