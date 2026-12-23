from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'contorno-de-objeto'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np,cv2
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    im=np.full((64,64,3),25,np.uint8);truth=np.zeros((64,64),bool);truth[20:40,16:48]=True;im[truth]=230;z=np.ones((64,64));z[:,32:]=2
    r=executar({'imagem':im.tolist(),'depth':z.tolist()});polygon=np.zeros((64,64),np.uint8);cv2.fillPoly(polygon,[np.asarray(r['nos'],np.int32)],1)
    iou=float((polygon.astype(bool)&truth).sum()/(polygon.astype(bool)|truth).sum())
    checks={'contour_iou':iou>=.99,'bbox_exact':r['bbox']==[16,20,48,40],'area_exact':r['area']==640,'depth_split':len(r['shares'])==2,
      'blank_no_object':executar({'imagem':np.full_like(im,25).tolist()})['estado']=='sem_objeto',
      'invalid_depth_rejected':bool(executar({'imagem':im.tolist(),'depth':[[1]]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('contorno-de-objeto',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':{}}]);rr=(n.get('resultados') or [{}])[0];ok=bool(rr.get('ok') and rr.get('saida',{}).get('estado')=='sem_objeto')
    active=f.b.q('select versao_ativa from motores where slug=?',('contorno-de-objeto',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'actual ÍRIS CPU auto segmentation, SCAN3D contour pure function, OCROTA regions synthetic provided depth; no material semantics or camera; L1-20 CPU dependency limited','checks':checks,'iou':iou,'exact_nodes':r['nos'],'shares_count':len(r['shares']),'gate_direct':all(checks.values()),'native_single_ok':ok,'active':active,'source_hashes':{str(q.relative_to(P)):hashlib.sha256(q.read_bytes()).hexdigest() for q in P.rglob('*.py')}}
    (ROOT/'receipt-l2-04.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8')
    if not ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

