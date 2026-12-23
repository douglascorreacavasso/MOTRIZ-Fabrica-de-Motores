from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'filtros-em-camadas'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    y,x=np.indices((64,64));truth=np.stack([30+.2*x+.1*y,40+.15*x+.12*y,45+.1*x+.15*y],-1).round().astype(np.uint8)
    im=truth.copy();m=np.zeros((64,64),bool);m[18:46,20:44]=True;im[m]=[240,225,220]
    r=executar({'imagem':im.tolist()});pred=np.asarray(r['fundo_estimado']);mask=np.asarray(r['mask'],bool);out=np.asarray(r['composite'])
    rmse=float(np.sqrt(np.mean((pred.astype(float)-truth)**2)));flat=float(np.sqrt(np.mean((np.mean(truth[~m],axis=0)-truth)**2)))
    checks={'mask_iou':float((mask&m).sum()/(mask|m).sum())>=.99,'background_rmse':rmse<1.0,'beats_flat_baseline':rmse<flat,'foreground_preserved':bool(np.array_equal(im[m],out[m])),'uniform_abstains':executar({'imagem':np.full_like(im,100).tolist()})['estado']=='abster','invalid_rgb_rejected':bool(executar({'imagem':[[0]]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('filtros-em-camadas',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':{}}]);q=(n.get('resultados') or [{}])[0];ok=bool(q.get('ok') and q.get('saida',{}).get('estado')=='abster')
    active=f.b.q('select versao_ativa from motores where slug=?',('filtros-em-camadas',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'OTA background quadratic real + IRIS CPU actual mask, synthetic image; L1-20 limited scope, no hidden-object reconstruction','checks':checks,'rmse_background':rmse,'rmse_flat':flat,'mask_iou':float((mask&m).sum()/(mask|m).sum()),'gate_direct':all(checks.values()),'native_single_ok':ok,'active':active,'source_hashes':{str(q.relative_to(P)):hashlib.sha256(q.read_bytes()).hexdigest() for q in P.rglob('*.py')}}
    (ROOT/'receipt-l2-07.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    if not ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

