from pathlib import Path
import sys,json,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'olho-de-camera'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    e={'sequence':[[12,16,4],[15,16,4],[18,16,4],None,[21,16,4]]};r=executar(e)
    checks={'id_continuity':r['ids']==[[1],[1],[1],[],[1]],'area_analytic':r['areas']==[49,49,49,0,49],'bounds':r['boxes']==[[8,12,17,21],[11,12,20,21],[14,12,23,21],None,[17,12,26,21]],'edges':all(p>0 for p in r['edge_peaks'][:3]) and r['edge_peaks'][3]==0,'no_metric':r['no_metric'],'no_sensor':not r['camera_used'] and r['sonar_state']=='unsupported','reject_input_matrix':bool(executar({'sequence':[None],'image':[]}).get('erro')),'reject_outside':bool(executar({'sequence':[[2,2,4]]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('olho-de-camera',con,'0.1.0',str(P),estado='candidata');job=f.provar('olho-de-camera','0.1.0')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[job].get('resultado') or {}
    active=f.b.q('select versao_ativa from motores where slug=?',('olho-de-camera',))[0]['versao_ativa'];f.b.con.close()
    n=C.rodar(str(P),[{'entrada':e,'parametros':{}}]);a=n.get('resultados',[{}])[0]
    rec={'checks':checks,'direct':all(checks.values()),'native':proof,'native_positive':bool(a.get('ok') and a.get('saida')==r),'active':active,'result':r,'scope':'only circles generated internally; no input camera, no sonar, no VOTRA GrabCut, no people, no actual monitoring'}
    (ROOT/'receipt-l4-02-cpu.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
