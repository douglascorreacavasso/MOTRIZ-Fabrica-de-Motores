from pathlib import Path
import sys,time,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'medidor-de-video'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    frames=[];boxes=[]
    for i in range(10):
        im=np.full((32,32),20 if i<5 else 210,np.uint8);im[10:16,2+i:8+i]=180 if i<5 else 30
        frames.append(im.tolist());boxes.append([[2+i,10,6,6]])
    e={'origem':'sintetica','frames':frames,'fps':10,'boxes':boxes};r=executar(e)
    seg=[q['segment'] for q in r['tracks']];ids=[q['observations'][0]['track_id'] for q in r['tracks']]
    neutral=executar({'origem':'sintetica','frames':frames[:5],'fps':10})
    checks={'cut':r['cut_times']==[.5],'duration':r['duration_s']==1,'track_reset_on_cut':seg==[0]*5+[1]*5 and ids==[1]*10,'no_metric':all(z['center_xyz_m'] is None and z['speed_m_s'] is None for q in r['tracks'] for z in q['observations']),'no_cut_smooth':neutral['cut_times']==[],'no_boxes_legacy':neutral['tracks'] is None,'source_reject':bool(executar({'frames':frames,'fps':10}).get('erro')),'boxes_mismatch':bool(executar(dict(e,boxes=[])).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('medidor-de-video',con,'0.1.1',str(P),estado='candidata');j=f.provar('medidor-de-video','0.1.1')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('medidor-de-video',))[0]['versao_ativa'];f.b.con.close()
    native=C.rodar(str(P),[{'entrada':e,'parametros':{}}]);n=native.get('resultados',[{}])[0]
    rec={'checks':checks,'direct':all(checks.values()),'native':proof,'native_positive':bool(n.get('ok') and n.get('saida')==r),'active':active,'segments':seg,'ids':ids,'cut_times':r['cut_times'],'scope':'CPU exact previous synthetic grayscale cut metrics and geometric boxes; no camera, no real media, no person recognition, no metric tracking'}
    (ROOT/'receipt-l2-13-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()

