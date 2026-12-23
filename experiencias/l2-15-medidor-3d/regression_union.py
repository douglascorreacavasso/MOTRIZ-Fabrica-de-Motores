from pathlib import Path
import sys,json,types
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from union_candidate import mask_union,iou,cube,np
ref=np.zeros((96,96),np.uint8);ref[28:68,28:48]=1;ref[48:68,48:68]=1
# two rectangles with a concave notch; bounds and reference independent.
v=np.array([[-5,-5,0],[5,-5,0],[5,0,0],[0,0,0],[0,5,0],[-5,5,0]],float)
f=np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,5]],int)
m=types.SimpleNamespace(v=v,f=f);a=mask_union(m,ref)
scale=types.SimpleNamespace(v=v*3,f=f);b=mask_union(scale,ref)
checks={'concave_iou':iou(a,ref)>.9,'notch_remains_background':int(a[36,58])==0,'outside_background':int(a[10,10])==0,'uniform_scale_invariance':bool(np.array_equal(a,b))}
r={'checks':checks,'pass':all(checks.values()),'concave_iou':iou(a,ref),'scope':'synthetic projected L shape, not physical or full mesh validation'}
(ROOT/'receipt-regression-union.json').write_text(json.dumps(r,indent=2),encoding='utf8')
print(json.dumps(r))
