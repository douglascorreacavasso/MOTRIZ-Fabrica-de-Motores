from pathlib import Path
import sys,json,time,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'contorno-de-objeto'/'0.1.1';OLD=BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0'
sys.path[:0]=[str(P),str(OLD),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')];sys.path.append(r'C:\Python314\Lib\site-packages');sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from motor import executar
s=importlib.util.spec_from_file_location('baseline',OLD/'motor.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    y,x=np.indices((64,64));shapes=[(x>=16)&(x<40)&(y>=16)&(y<32),((x>=16)&(x<28)&(y>=16)&(y<40))|((x>=28)&(x<40)&(y>=28)&(y<40)),(x-32)**2+(y-32)**2<=12**2,((x-32)**2+(y-32)**2<=12**2)&((x-32)**2+(y-32)**2>=6**2)]
    cases=[]
    for i,shape in enumerate(shapes):
        a=np.zeros((64,64,3),np.uint8);a[shape]=230
        r=executar({'imagem':a.tolist()});b=base.executar({'imagem':a.tolist()})
        cases.append({'i':i,'same_area':r['area']==b['area']==int(shape.sum()),'same_bbox':r['bbox']==b['bbox'],'nodes_count':len(r['nos']),'state':r['estado'],'holes_count':r['holes_count']})
    u=np.zeros((64,64,3),np.uint8);u[16:26,16:26]=230;u[26:36,26:36]=230
    diagonal=executar({'imagem':u.tolist()})
    sample=np.zeros((64,64,3),np.uint8);sample[shapes[0]]=230
    d=executar({'imagem':sample.tolist(),'depth':np.ones((64,64)).tolist()});blank=executar({'imagem':np.zeros_like(sample).tolist()})
    checks={'four_shape_area_bbox':all(c['same_area'] and c['same_bbox'] for c in cases),'rect_four_nodes':cases[0]['nodes_count']==4,'concave_nodes':cases[1]['nodes_count']==6,'hole_detected':cases[3]['holes_count']==1,'ambiguous_diagonal_abstain':diagonal['estado']=='abster_topologia','empty_abstain':blank['estado']=='sem_objeto','depth_explicit_abstain':d['depth_state']=='unsupported_depth_abstain' and d['shares'] is None}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('contorno-de-objeto',con,'0.1.1',str(P),estado='candidata');job=f.provar('contorno-de-objeto','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('contorno-de-objeto',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'gate_direct':all(checks.values()),'native':pf,'active':active,'cases':cases,'scope':'independent NumPy/stdlib Otsu and components with edge polygon, exact shape area and bbox against old CV2 in 4 synthetic fixtures, ambiguous topology and depth abstain; pixel corners not old pixel centers; no identity or physical geometry; guard intact'}
    (ROOT/'receipt-l2-04-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
