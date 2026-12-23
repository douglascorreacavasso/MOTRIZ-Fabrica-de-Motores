from pathlib import Path
import sys,json,hashlib,time,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
H=BASE/'L2-01-calor-bordas'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.0'
F=BASE/'L2-07-camadas'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.0'
sys.path[:0]=[str(BASE/'deps-numpy-audit')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
def load(p,n):
    sys.path.insert(0,str(p))
    try:
        s=importlib.util.spec_from_file_location(n,p/'motor.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar
    finally:sys.path.remove(str(p))
heat=load(H,'heat');layers=load(F,'layers')
def main():
    y,x=np.indices((64,64));bg=np.stack([30+.2*x+.2*y,40+.1*x+.2*y,50+.2*x+.1*y],-1).round().astype(np.uint8)
    truth=(x>=18)&(x<42)&(y>=16)&(y<40);a=bg.copy();a[truth]=[230,100,70]
    digest=hashlib.sha256(a.tobytes()).hexdigest();elapsed=[];runs=[]
    for _ in range(3):
        t=time.perf_counter();h=heat({'imagem':a.tolist()});l=layers({'imagem':a.tolist()});elapsed.append((time.perf_counter()-t)*1000);runs.append((h,l))
    h,l=runs[0];m=np.array(l['mask'],bool);out=np.array(l['composite']);pred=np.array(l['fundo_estimado'])
    iou=float(np.sum(m&truth)/np.sum(m|truth));rmse=float(np.sqrt(np.mean((pred[~truth]-bg[~truth])**2)))
    bad=layers({'imagem':[[[0,0,0]]]})
    checks={'edge_present':h['edge_peak']>0,'mask_iou':iou>.95,'foreground_exact':bool(np.array_equal(out[truth],a[truth])),'background_rmse':rmse<2,'identical_three_runs':all(z==runs[0] for z in runs[1:]),'input_hash_unchanged':hashlib.sha256(a.tobytes()).hexdigest()==digest,'invalid_rejected':bool(bad.get('erro')),'budget_2s':max(elapsed)<2000}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'iou':iou,'rmse_background':rmse,'latency_ms':elapsed,'input_sha':digest,'scope':'supplied artificial image, two actual visual L2 child modules (OTA/OCROTA/IRIS/background), no screen capture/access or hidden content inference, no mutation, native CV2 blocked; L4 recipe partial not deployed'}
    (ROOT/'receipt-l4-01.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
