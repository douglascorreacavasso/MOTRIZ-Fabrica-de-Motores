"""Candidate virtual silhouette: union coverage, no mesh/hardware operations."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from provar import cube
from render import projetar,_encaixar,_dist_contornos
import numpy as np
import cv2
def mask_union(mesh,ref):
    ys,xs=np.nonzero(ref)
    if len(xs)<20:raise ValueError('empty')
    h,w=ref.shape
    pts,_,_,_=_encaixar(projetar(mesh.v),h,caixa=[xs.min(),ys.min(),xs.max()-xs.min()+1,ys.max()-ys.min()+1])
    out=np.zeros_like(ref)
    for tri in np.round(pts[mesh.f]*4).astype(np.int32):
        cv2.fillPoly(out,[tri],1,lineType=cv2.LINE_8,shift=2)
    return out
def iou(a,b):return float(np.count_nonzero(a&b)/np.count_nonzero(a|b))
def main():
    ref=np.zeros((96,96),np.uint8);ref[28:68,28:68]=1
    a=mask_union(cube(10),ref);b=mask_union(cube(20),ref)
    doubled=cube(10);doubled.f=np.concatenate([doubled.f,doubled.f])
    du=mask_union(doubled,ref)
    checks={'same_iou':iou(a,ref)>.9,'wrong_aspect':iou(a,ref)-iou(b,ref)>.3,'duplicate_faces_idempotent':bool(np.array_equal(a,du))}
    rec={'same_iou':iou(a,ref),'different_iou':iou(b,ref),'same_contour_distance_px':_dist_contornos(a,ref),'checks':checks,'pass':all(checks.values()),'source_baseline_sha':hashlib.sha256((ROOT/'receipt-l2-15.json').read_bytes()).hexdigest(),'native_gate':False,'scope':'fixed virtual synthetic silhouette only; exact baseline preserved; not integrated'}
    (ROOT/'receipt-union.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()
