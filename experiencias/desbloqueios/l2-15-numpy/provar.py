from pathlib import Path
import sys,json,time,hashlib,types
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'medidor-de-3d'/'0.1.0';OLD=BASE/'L2-15-medidor-3d'
sys.path[:0]=[str(P),str(OLD),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
from motor import raster_union,executar
from union_candidate import mask_union,cube
from motriz import contrato as C
from motriz.servico import Fabrica
def iou(a,b):return float(np.count_nonzero(a&b)/np.count_nonzero(a|b))
def main():
    ref=np.zeros((96,96),np.uint8);ref[28:68,28:68]=1
    # Frozen three geometric fixtures, analytic ground truth and direct CV2 union counterpart.
    meshes=[cube(10),cube(20),cube(10)];meshes[2].f=np.concatenate([meshes[2].f,meshes[2].f])
    pred=[raster_union(m.v,m.f,ref) for m in meshes]
    old=[mask_union(m,ref).astype(bool) for m in meshes]
    lref=np.zeros((96,96),np.uint8);lref[28:68,28:48]=1;lref[48:68,48:68]=1
    v=np.array([[-5,-5,0],[5,-5,0],[5,0,0],[0,0,0],[0,5,0],[-5,5,0]],float);f=np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,5]],int)
    L=raster_union(v,f,lref);oldL=mask_union(types.SimpleNamespace(v=v,f=f),lref).astype(bool)
    checks={'cube_reference':iou(pred[0],ref.astype(bool))>.9,'wrong_aspect_detected':iou(pred[0],ref.astype(bool))-iou(pred[1],ref.astype(bool))>.3,'duplicate_faces_idempotent':bool(np.array_equal(pred[0],pred[2])),'cv2_union_compat':all(iou(a,b)>.94 for a,b in zip(pred,old)),'concave_reference':iou(L,lref.astype(bool))>.9,'notch_empty':not bool(L[36,58]),'concave_cv2_compat':iou(L,oldL)>.92,'scale_invariance':bool(np.array_equal(L,raster_union(v*3,f,lref))),'invalid_face_rejected':bool(executar({'vertices':v.tolist(),'faces':[[0,1,99]],'reference':lref.tolist()}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    fbr=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert fbr.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);fbr.registrar('medidor-de-3d',con,'0.1.0',str(P),estado='candidata');job=fbr.provar('medidor-de-3d','0.1.0')['trabalho']
    while fbr.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=fbr.trabalhos[job].get('resultado') or {};active=fbr.b.q('select versao_ativa from motores where slug=?',('medidor-de-3d',))[0]['versao_ativa'];fbr.b.con.close()
    rec={'checks':checks,'gate_direct':all(checks.values()),'native':pf,'active':active,'cube_iou':iou(pred[0],ref.astype(bool)),'wrong_iou':iou(pred[1],ref.astype(bool)),'cv2_compat':[iou(a,b) for a,b in zip(pred,old)],'concave_iou':iou(L,lref.astype(bool)),'concave_cv2_compat':iou(L,oldL),'projection_source_sha':hashlib.sha256((OLD/'render.py').read_bytes()).hexdigest(),'scope':'NumPy triangle union alternative, actual SCAN3D projection functions exact, CV2 baseline outside guard only; candidate native silhouette only, virtual Mesa3D collisions from earlier proof remain separate, not physical alignment or full image→mesh'}
    (ROOT/'receipt-l2-15-numpy.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
