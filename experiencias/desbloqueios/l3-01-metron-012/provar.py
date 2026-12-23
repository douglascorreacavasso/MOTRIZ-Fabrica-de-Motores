from pathlib import Path
import sys,time,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'metron'/'0.1.2'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar,ENGINES
from legacy_receipts import executar as old
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    a=np.zeros((32,32,3),int);b=a.copy();b[8:16,8:16]=[200,60,10]
    ref=np.zeros((32,32),int);ref[8:24,8:24]=1
    frames=[np.full((16,16),20 if i<2 else 200,int).tolist() for i in range(4)]
    d={'audio':{'origem':'sintetica','signal':(.5*np.sin(2*np.pi*440*np.arange(8000)/16000)).tolist()},
       'video':{'origem':'sintetica','frames':frames,'fps':4},
       'imagem':{'origem':'sintetica','original':a.tolist(),'reconstruida':b.tolist()},
       '3d':{'origem':'sintetica','vertices':[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],'faces':[[0,1,2],[0,2,3]],'reference':ref.tolist()}}
    e={'tipo':'multimodal_sintetico','dado':d};r=executar(e);fils=r['filhos']
    checks={'all_four_called':list(fils)==list(d),'direct_equivalence':all(fils[k]==ENGINES[k](d[k]) for k in d),'audio':abs(fils['audio']['rms']-.5/math.sqrt(2))<1e-6,'video':fils['video']['cut_times']==[.5],'image':fils['imagem']['delta_e_media']>0,'3d':fils['3d']['iou']>.8,'no_promotion':not r['homologado'] and not r['device_capture'],'missing_abstains':executar({'tipo':'multimodal_sintetico','dado':{}})['estado']=='incompleto','legacy':all(executar(x)==old(x) for x in [{'tipo':'numeros','dado':[1,2,3]},{'tipo':'texto','dado':'a b a'},{'tipo':'multimodal_recibos','dado':[]}]),'source_reject':bool(executar({'tipo':'multimodal_sintetico','dado':{'audio':{'origem':'microfone'}}}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('metron',con,'0.1.2',str(P),estado='candidata');job=f.provar('metron','0.1.2')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[job].get('resultado') or {}
    active=f.b.q('select versao_ativa from motores where slug=?',('metron',))[0]['versao_ativa'];f.b.con.close()
    # Native execution of the nontrivial four-child fixture in a single guarded process.
    native=C.rodar(str(P),[{'entrada':e,'parametros':{}}]); result=native.get('resultados',[{}])[0]; native={'ok':bool(result.get('ok') and result.get('saida')==r),'error':native.get('erro_carga') or result.get('erro')}
    rec={'checks':checks,'direct_gate':all(checks.values()),'metrics':{'rms':fils['audio']['rms'],'cut_times':fils['video']['cut_times'],'delta_e_media':fils['imagem']['delta_e_media'],'silhouette_iou':fils['3d']['iou']},'native_proof':proof,'native_positive':native,'active':active,'scope':'four child metrics on synthetic arrays only. No real media, semantic OCR, recognition, metric registration or collision.'}
    (ROOT/'receipt-metron-012.json').write_text(json.dumps(rec,indent=2,default=str),encoding='utf8')
    print(json.dumps({'checks':checks,'native_approved':proof.get('aprovado'),'active':active,'native_keys':list(native) if isinstance(native,dict) else type(native).__name__},default=str))
if __name__=='__main__':main()

