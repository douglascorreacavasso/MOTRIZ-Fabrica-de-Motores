"""L2-01 direct and native proof, isolated profile and synthetic geometry only."""
from pathlib import Path
import sys,json,hashlib,time,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'mapa-de-calor-e-bordas'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np,cv2
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    im=np.full((64,64,3),30,np.uint8);im[:,32:]=220
    blur=cv2.GaussianBlur(im,(0,0),2)
    flat=np.full_like(im,30);z=np.ones((64,64));z[:,32:]=2
    a=executar({'imagem':im.tolist(),'roi_confirmado':True,'depth':z.tolist()})
    b=executar({'imagem':blur.tolist()})
    c=executar({'imagem':flat.tolist()})
    e=np.array(a['edge']);h=np.array(a['heat']);expected=np.zeros_like(e,dtype=bool);expected[:,31:33]=True
    # The independent exact mask is two columns at the synthetic luminance step.
    pred=e>.5; iou=float((pred&expected).sum()/(pred|expected).sum())
    checks={'edge_iou_ge_099':iou>=.99,'heat_peak_near_edge':int(np.argmax(h.mean(0))) in (30,31,32,33),
       'flat_no_edge_heat':c['edge_peak']==0 and max(map(max,c['heat']))==0 and c['sharpness'] is None,
       'sharpness_declines_with_blur':a['sharpness']>b['sharpness'],
       'orientation_horizontal_gradient':abs(a['orientation']['edge_orientation_deg'])<1e-6 and a['orientation']['orientation_strength']>.99,
       'depth_edges_exact':a['depth_edge_count']==128,
       'invalid_rgb_rejected':bool(executar({'imagem':[[0]]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    contract=C.ler(str(P));assert not C.validar(contract),C.validar(contract)
    f.registrar('mapa-de-calor-e-bordas',contract,'0.1.0',str(P),estado='candidata')
    ex=contract['exemplos'][0]['entrada'];native=C.rodar(str(P),[{'entrada':ex,'parametros':{}}])
    first=(native.get('resultados') or [{}])[0]
    native_ok=first.get('ok') and first.get('saida',{}).get('edge_peak')==0
    proof=None
    if native_ok:
        job=f.provar('mapa-de-calor-e-bordas','0.1.0');jid=job['trabalho']
        while f.trabalhos[jid]['estado']=='rodando':time.sleep(.3)
        j=f.trabalhos[jid];r=j.get('resultado') or {};proof={'state':j['estado'],'approved':r.get('aprovado',False),'checks':r.get('provas',[]),'error':j.get('erro')}
    active=f.b.q('select versao_ativa from motores where slug=?',('mapa-de-calor-e-bordas',))[0]['versao_ativa'];f.b.con.close()
    # Do not publish raw native traceback or paths.
    rec={'scope':'L2-01 OTA local source + OCROTA pinned source, CPU geometric synthetic visual evidence, no semantics or personal/camera data',
         'checks':checks,'iou':iou,'sharpness_original':a['sharpness'],'sharpness_blur':b['sharpness'],'depth_edges':a['depth_edge_count'],'native_single_ok':bool(native_ok),
         'native_proof':proof,'active':active,'gate_direct':all(checks.values()),'gate_native':bool(native_ok and proof and proof['approved'] and active is None),
         'source_hashes_lf':{str(p.relative_to(P)):hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in P.rglob('*.py')}}
    (ROOT/'receipt-l2-01.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8')
    if not native_ok:(ROOT/'native-l2-01-private.json').write_text(json.dumps(native,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

