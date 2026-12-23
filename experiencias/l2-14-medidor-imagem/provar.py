from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'medidor-de-imagem'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from cis_cor_texto import ciede2000
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    a=np.full((32,32,3),60,np.uint8);a[8:24,8:24]=[200,30,50];b=a.copy();b[10:18,10:18]=[30,200,50]
    x=executar({'original':a.tolist(),'reconstruida':a.tolist(),'text_original':'DEMO AAA','text_candidate':'DEMO AAA'})
    y=executar({'original':a.tolist(),'reconstruida':b.tolist(),'text_original':'DEMO AAA','text_candidate':'DEMO BBB'})
    z=executar({'original':b.tolist(),'reconstruida':a.tolist()})
    # Standard numerical CIEDE2000 test pair; exact formula expected approximately 2.0425.
    dep=float(ciede2000(np.array([50,2.6772,-79.7751]),np.array([50,0,-82.7485])))
    checks={'identical_zero_dice_one':x['mae']==0 and x['delta_e_media']==0 and x['dice_texto']==1,
       'changed_region':sum(r['pixels_desvio_maior_que_20'] for r in y['regioes'])==64,'color_nonzero':y['delta_e_media']>0,
       'symmetry':abs(y['delta_e_media']-z['delta_e_media'])<1e-5,'known_delta_e_pair':abs(dep-2.0425)<.0001,
       'supplied_text_difference':0<=y['dice_texto']<1 and z['dice_texto'] is None,
       'dimensions_rejected':bool(executar({'original':a.tolist(),'reconstruida':b[:8].tolist()}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('medidor-de-imagem',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':{}}]);q=(n.get('resultados') or [{}])[0];ok=bool(q.get('ok') and q.get('saida',{}).get('mae')==0)
    active=f.b.q('select versao_ativa from motores where slug=?',('medidor-de-imagem',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'CIS actual pure region/CIEDE2000/Dice supplied synthetic text and OCROTA sharpness, no OCR or private image','checks':checks,'delta_e_reference_pair':dep,'changed_delta_e_mean':y['delta_e_media'],'text_dice_changed':y['dice_texto'],'gate_direct':all(checks.values()),'native_single_ok':ok,'active':active,'source_hashes':{q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in P.glob('*.py')}}
    (ROOT/'receipt-l2-14.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    if not ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

