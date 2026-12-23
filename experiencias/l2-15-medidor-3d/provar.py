from pathlib import Path
import sys,json,hashlib,types
ROOT=Path(__file__).resolve().parent; BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'deps-numpy-audit')]
import numpy as np
sys.path.append(str(Path(r'C:\Python314\Lib\site-packages')))
from render import silhueta,fidelidade
def cube(width):
    v=np.array([[x,y,z] for x in (-width/2,width/2) for y in (-5,5) for z in (-5,5)],float)
    f=np.array([[0,1,3],[0,3,2],[4,5,7],[4,7,6],[0,1,5],[0,5,4],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,3,7],[1,7,5]],int)
    return types.SimpleNamespace(v=v,f=f)
def main():
    ref=np.zeros((96,96),np.uint8);ref[28:68,28:68]=1
    a,_=fidelidade(cube(10),ref,buscar_angulo=0); b,_=fidelidade(cube(20),ref,buscar_angulo=0)
    try:fidelidade(cube(10),np.zeros_like(ref),buscar_angulo=0)
    except ValueError:empty=True
    else:empty=False
    j=json.loads((ROOT/'virtual-check.json').read_text())
    checks={'same_projection':a['nota_pct']>90,'wrong_aspect_worse':a['nota_pct']>b['nota_pct']+20,'empty_rejected':empty}|j['checks']
    rec={'checks':checks,'passed':sum(checks.values()),'total':len(checks),'gate_direct':all(checks.values()),'silhouette_same':a,'silhouette_wrong':b,'virtual':j,'native_motriz_gate':False,'limits':'Direct separate Python and JS tests; OpenCV PATH mutation remains inadmissible in native MOTRIZ sandbox. Virtual point-segment collisions only, not mesh-mesh or physical hardware. Fit measured by reference projection, not metrological alignment. No physical machine.' ,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('render.py','collision-core.cjs')}}
    (ROOT/'receipt-l2-15.json').write_text(json.dumps(rec,indent=2,default=lambda v:v.item()),encoding='utf8')
    print(json.dumps(rec,default=lambda v:v.item()))
if __name__=='__main__':main()

