from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
MERC=BASE/'L1-14-mercurio-candidato';VIS=BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0'
sys.path[:0]=[str(VIS),str(MERC),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(r'C:\Python314\Lib\site-packages');sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
from adapter_mercurio import offer,assess,M
from motor import executar
import numpy as np
def image(w,h):
    x=np.full((64,64,3),5,np.uint8);x[12:12+h,12:12+w]=230;return x
def review(a,b,x,y):
    r=assess(a,b,M)
    u=executar({'imagem':x.tolist()});v=executar({'imagem':y.tolist()})
    if u.get('estado')!='contorno_candidato' or v.get('estado')!='contorno_candidato':return {'decision':'abstain','reason':'missing contour','automatic_merge':False}
    ar=min(u['area'],v['area'])/max(u['area'],v['area'])
    return {'decision':'candidate_review' if r['decision']=='candidate_review' and ar>=.9 else 'abstain','color_identity_proven':False,'area_ratio':ar,'metadata_decision':r['decision'],'automatic_merge':False}
def main():
    a=offer(0,'Decorative cube blue 10 cm','C1')
    same=review(a,offer(1,'Decorative cube blue 10 cm','C1'),image(24,24),image(24,24))
    different=review(a,offer(2,'Decorative cube blue 10 cm','C2'),image(24,24),image(24,24))
    shape=review(a,offer(3,'Decorative cube blue 10 cm','C1'),image(24,24),image(12,24))
    try:review(a,offer(4,'Decorative cube blue 10 cm','C1',demo=False),image(24,24),image(24,24))
    except ValueError:reject=True
    else:reject=False
    checks={'matching_candidate_advisory':same['decision']=='candidate_review','same_shape_conflicting_metadata_abstains':different['decision']=='abstain','shape_mismatch_abstains':shape['decision']=='abstain','real_offer_rejected':reject,'never_merge_or_color_identity':all(not x['automatic_merge'] and not x['color_identity_proven'] for x in (same,different,shape))}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'same':same,'metadata_conflict':different,'shape_conflict':shape,'scope':'synthetic toy offers only; real MERCURIO partial identity fixture and OCROTA/IRIS/SCAN3D direct contour, area veto not semantic identity. Untrained model, no prices, no merge, no product data; native gate blocked CV2 PATH'}
    (ROOT/'receipt-l2-23.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
