from pathlib import Path
import sys,json,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'medidor-de-video'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    frames=[];boxes=[]
    for i in range(10):
        im=np.full((32,32),20 if i<5 else 210,np.uint8);im[10:16,2+i:8+i]=180 if i<5 else 30;frames.append(im.tolist());boxes.append([[2+i,10,6,6]])
    r=executar({'origem':'sintetica','frames':frames,'fps':10,'boxes':boxes})
    neutral=executar({'origem':'sintetica','frames':frames[:5],'fps':10})
    seg=[q['segment'] for q in r['tracks']];ids=[q['observations'][0]['track_id'] for q in r['tracks']]
    checks={'cut_at_half_second':r['cut_times']==[.5],'no_cut_smooth':neutral['cut_times']==[],'duration_exact':r['duration_s']==1,'track_reset_on_cut':seg==[0]*5+[1]*5 and ids==[1]*10,'undeclared_rejected':bool(executar({'frames':frames,'fps':10}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('medidor-de-video',con,'0.1.0',str(P),estado='candidata')
    j=f.provar('medidor-de-video','0.1.0')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('medidor-de-video',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'VID&A exact pure _eventos excerpt and OTA geometric boxes direct, no camera/real media; native proof metrics only, optional SciPy not available in guard',
         'checks':checks,'cut_times':r['cut_times'],'duration_s':r['duration_s'],'segments':seg,'ids':ids,'gate_direct':all(checks.values()),'native_proof':pf,'gate_native_metrics_only':bool(pf.get('aprovado')),'active':active}
    (ROOT/'receipt-l2-13.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

