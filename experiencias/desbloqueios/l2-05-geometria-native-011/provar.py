from pathlib import Path
import sys,json,math,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'rastreio-geometrico'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar,segments
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    v=[[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]
    f=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]];labels=[i//2 for i in range(12)]
    im=np.zeros((32,32),int);im[8,8:24]=im[23,8:24]=255;im[8:24,8]=im[8:24,23]=255
    e={'vertices':v,'faces':f,'labels':labels,'imagem':im.tolist()};r=executar(e)
    length=sum(math.dist(a,b) for a,b in r['quinas'])
    # Independent analytic four axis-aligned segments; no general line detector.
    expected=[[8,8,23,8],[8,23,23,23],[8,8,8,23],[23,8,23,23]]
    checks={'12_edges':r['count']==12 and abs(length-12)<1e-8,'12_boundaries':len(r['label_boundaries'])==12 and abs(r['boundary_length']-12)<1e-8,'closed':r['open_edges']==0,'orthogonal_lines':r['segmentos_2d']==expected,'degenerate':bool(executar(dict(e,faces=[[0,0,1]],labels=[0])).get('erro')),'noninteger_face':bool(executar(dict(e,faces=[[0,1,2.5]],labels=[0])).get('erro')),'nonmanifold_abstain':executar(dict(e,faces=f+[f[0]],labels=labels+[0])).get('estado')=='abster','grayscale_not_claimed':bool(executar(dict(e,imagem=np.full((32,32),12).tolist())).get('erro')),'blank':segments(np.zeros((32,32),int))==[]}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    fct=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert fct.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);fct.registrar('rastreio-geometrico',con,'0.1.1',str(P),estado='candidata');j=fct.provar('rastreio-geometrico','0.1.1')['trabalho']
    while fct.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    proof=fct.trabalhos[j].get('resultado') or {};active=fct.b.q('select versao_ativa from motores where slug=?',('rastreio-geometrico',))[0]['versao_ativa'];fct.b.con.close()
    native=C.rodar(str(P),[{'entrada':e,'parametros':{}}]);n=native.get('resultados',[{}])[0]
    rec={'checks':checks,'direct':all(checks.values()),'native':proof,'native_positive':bool(n.get('ok') and n.get('saida')==r),'active':active,'edge_length':length,'boundary_length':r['boundary_length'],'segments':r['segmentos_2d'],'scope':'exact static mesh edge and label boundaries, synthetic orthogonal raster runs (not LSD general), no real acquisition, no temporal tracking'}
    (ROOT/'receipt-l2-05-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
