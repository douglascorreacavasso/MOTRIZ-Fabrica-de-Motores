from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'janus'/'0.1.2'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from janus_011 import executar as old
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    a=np.zeros((32,32,3),np.uint8);a[8:24,8:24]=180
    shift=np.zeros_like(a);shift[12:28,8:24]=180
    inside=a.copy();inside[12:16,12:16]=220
    def q(x,y):return executar({'original':[],'copia':[],'visual_pair':{'original':x.tolist(),'copia':y.tolist()}})
    x=q(a,a);s=q(a,shift);z=q(a,inside);empty=q(a,np.zeros_like(a))
    leg={'original':[{'id':'a','caixa':[0,0,10,10]}],'copia':[{'id':'a','caixa':[0,0,10,10]}]}
    checks={'native_children_direct_same':x['igual'] and not x['visual_review'],'shift':not s['igual'] and s['visual_review'],'interior':z['igual'] and z['visual_review'] and z['visual_evidence']['changed_pixels']==16,'empty_abstain':empty['estado']=='abster_contorno','legacy_exact':executar(leg)==old(leg),'never_capture':not z['screen_capture'] and not z['homologado']}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('janus',con,'0.1.2',str(P),estado='candidata');job=f.provar('janus','0.1.2')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('janus',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'direct':all(checks.values()),'native':pf,'active':active,'same':x,'shift':s,'interior':z,'scope':'JANUS existing id 0.1.2 executes native CPU heat/contour/CIS pixel diff on supplied artificial aligned pairs, no screen/production; pixel comparison not semantic identity'}
    (ROOT/'receipt-l3-02-012.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
