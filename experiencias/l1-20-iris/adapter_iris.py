"""ÍRIS core actual CPU plus native SEGUIDOR N0; geometric synthetic shapes only."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from iris.core import automatic,propagate,metrics,Region,rgb
import numpy as np,cv2
def scene(x=None):
    im=np.zeros((64,64,3),np.uint8)+15; truth=np.zeros((64,64),bool)
    if x is not None:
        truth[20:36,x:x+16]=True;im[truth]=[230,230,230]
        im[23:26,x+3:x+6]=[145,145,145];im[29:32,x+9:x+12]=[175,175,175]
    return im,truth
def main():
    pairs=[scene(x) for x in [10,12,14,16,18,None]]
    ims=[x[0] for x in pairs];truths=[x[1] for x in pairs]
    reg=automatic(ims[0],min_area=50)[0];seg=metrics(reg.mask,truths[0])
    r=native('seguidor',{'quadros':[a[:,:,0].tolist() for a in ims],'mascara':reg.mask.astype(int).tolist()},
       {'passo_maximo':8,'certeza_minima':.35})
    rows=[];flow=reg
    for i in range(len(ims)):
        if i:flow=propagate(ims[i-1],ims[i],flow)
        item=r['quadros'][i];nm=np.zeros((64,64),bool)
        if item['visto']:
            for y,a,b in item['faixas']:nm[y,a:b]=True
        agree=metrics(nm,flow.mask)['iou'] if item['visto'] else 0
        # Candidate conservative: no re-identification assertion or person tracking.
        cm=flow.mask if item['visto'] and agree>=.5 else np.zeros((64,64),bool)
        rows.append({'frame':i,'present':bool(truths[i].any()),'flow_iou':metrics(flow.mask,truths[i])['iou'],
                     'native_iou':metrics(nm,truths[i])['iou'],'candidate_iou':metrics(cm,truths[i])['iou'],
                     'native_seen':item['visto'],'agreement':agree,'baseline_area':int(flow.mask.sum()),'candidate_area':int(cm.sum())})
    bad=False
    try:rgb(np.zeros((8,8),dtype=np.uint8))
    except ValueError:bad=True
    gate=seg['iou']>=.95 and all(x['candidate_iou']>=.8 for x in rows[:-1]) and rows[-1]['candidate_area']==0 and bad
    rec={'scope':'ÍRIS official CPU module actual, OpenCV local 4.13.0 and NumPy verified E; SEGUIDOR N0 advisory only synthetic geometric object; no SAM2/weights/private images',
         'initial_segmentation':seg,'rows':rows,'invalid_image_rejected':bad,'gate':gate,'opencv':cv2.__version__,'numpy':np.__version__,
         'source_hashes_lf':{p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in (ROOT/'iris').glob('*.py')}}
    (ROOT/'receipt-l1-20.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()

