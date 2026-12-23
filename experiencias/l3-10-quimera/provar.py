from pathlib import Path
import sys,json,hashlib,math,statistics,ast
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;MICRO=ROOT/'micro_series.py'
sys.path[:0]=[str(ROOT),str(BASE/'deps-numpy-audit')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np,cv2
from segmentation import segment_box,contours_for_mask
ns={'np':np,'math':math}
src=MICRO.read_text(encoding='utf-8-sig');tree=ast.parse(src)
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in ('_number','geometry','parametric_curvature'):exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_micro','exec'),ns)
def main():
    cv2.setRNGSeed(15)
    y,x=np.indices((96,96));truth=(x-48)**2+(y-48)**2<=16**2
    a=np.zeros((96,96,3),np.uint8);a[truth]=230
    mask,state=segment_box(a,(26,26,45,45));local=truth[26:71,26:71]
    iou=float(np.sum(mask&local)/np.sum(mask|local)) if mask is not None else 0.
    polys=contours_for_mask(mask,26,26) if mask is not None else []
    bad,badstate=segment_box(np.zeros_like(a),(26,26,45,45))
    t=np.linspace(0,2*math.pi,81).tolist();cx=[16*math.cos(v) for v in t];cy=[16*math.sin(v) for v in t]
    k=ns['parametric_curvature'](t,cx,cy);med=statistics.median(v['k'] for v in k)
    checks={'visual_circle_iou':iou>.9,'contour_present':bool(polys),'flat_abstains':bad is None,'analytic_radius':abs(med-1/16)<.001}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'iou':iou,'mask_state':state,'blank_state':badstate,'analytic_curvature':med,'expected':1/16,'source_sha':{'segmentation':hashlib.sha256((ROOT/'segmentation.py').read_bytes()).hexdigest(),'micro_series':hashlib.sha256(MICRO.read_bytes()).hexdigest()},'scope':'VOTRA circle appearance segmentation and MRCF analytic planar circle curvature in pixel units independent; CINETICA source missing, no physical trajectory/metric/calibration or hardware, no native CV2'}
    (ROOT/'receipt-l3-10.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()

