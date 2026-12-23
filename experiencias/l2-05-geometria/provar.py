from pathlib import Path
import sys,json,hashlib,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'rastreio-geometrico'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np,cv2
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    v=[[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]
    f=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]];labels=[i//2 for i in range(12)]
    im=np.zeros((100,100),np.uint8);cv2.rectangle(im,(20,20),(80,80),255,2)
    r=executar({'vertices':v,'faces':f,'labels':labels,'imagem':im.tolist()})
    length=sum(math.dist(a,b) for a,b in r['quinas'])
    checks={'cube_12_sharp_edges':r['count']==12 and abs(length-12)<1e-8,'label_boundary_12':len(r['label_boundaries'])==12 and abs(r['boundary_length']-12)<1e-8,
       'closed_manifold':r['open_edges']==0 and r['nonmanifold_edges']==0,'raster_detects_segments':len(r['segmentos_2d'])>=4,
       'degenerate_rejected':bool(executar({'vertices':v,'faces':[[0,0,1]],'labels':[0]}).get('erro')),
       'bad_index_rejected':bool(executar({'vertices':v,'faces':[[0,1,20]],'labels':[0]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    fct=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert fct.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);fct.registrar('rastreio-geometrico',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':{}}]);q=(n.get('resultados') or [{}])[0];ok=bool(q.get('ok') and q.get('saida',{}).get('count')==0)
    active=fct.b.q('select versao_ativa from motores where slug=?',('rastreio-geometrico',))[0]['versao_ativa'];fct.b.con.close()
    rec={'scope':'actual OTA and SCAN3D geometric supplied cube/shape; line/mesh feature only, not full curvature/tracking or reconstruction','checks':checks,'edge_length':length,'boundary_length':r['boundary_length'],'segments_2d':len(r['segmentos_2d']),'gate_direct':all(checks.values()),'native_single_ok':ok,'active':active,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.glob('*.py')}}
    (ROOT/'receipt-l2-05.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    if not ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

