from pathlib import Path
import sys,time,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'replica-3d-por-angulos'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar,shell
from motriz import contrato as C
from motriz.servico import Fabrica
def view(yaw,hx,hy):
    m=np.zeros((32,32),int);m[16-hy:17+hy,16-hx:17+hx]=1
    return {'mascara':m.tolist(),'yaw':yaw,'pixels_per_unit':1,'cx':16,'cy':16}
def main():
    e={'origem':'sintetica','vistas':[view(0,3,2),view(90,2,2)],'grid_min':[-6,-6,-6],'grid_shape':[13,13,13]};r=executar(e)
    V=np.array(r['vertices']);T=np.array(r['faces']);volume=sum(np.dot(V[a],np.cross(V[b],V[c]))/6 for a,b,c in T)
    expected=7*5*5;surface=2*(7*5+7*5+5*5)
    # Independent L-shaped three unit voxel fixture has two internal interfaces.
    lv,lt,lclosed=shell([(0,0,0),(1,0,0),(0,1,0)])
    checks={'analytic_count':r['count']==expected,'analytic_area':r['surface_area_unit2']==surface,'signed_volume':abs(volume-expected)<1e-9,'closed_edges':r['watertight'],'bounds':np.allclose(V.min(0),[-3.5,-2.5,-2.5]) and np.allclose(V.max(0),[3.5,2.5,2.5]),'L_shell':lclosed and len(lt)==28,'nonmanifold_corner_rejected':not shell([(0,0,0),(1,1,1)])[2],'nonmanifold_edge_rejected':not shell([(0,0,0),(1,1,0)])[2],'duplicate_views_abstain':executar(dict(e,vistas=[e['vistas'][0]]*2)).get('estado')=='abster','clipped_abstain':executar(dict(e,grid_min=[-3,-6,-6])).get('estado')=='abster','reject_real':bool(executar(dict(e,origem='real')).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('replica-3d-por-angulos',con,'0.1.1',str(P),estado='candidata');j=f.provar('replica-3d-por-angulos','0.1.1')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('replica-3d-por-angulos',))[0]['versao_ativa'];f.b.con.close()
    native=C.rodar(str(P),[{'entrada':e,'parametros':{}}]);n=native.get('resultados',[{}])[0]
    rec={'checks':checks,'direct':all(checks.values()),'native':proof,'native_positive':bool(n.get('ok') and n.get('saida')==r),'active':active,'count':r['count'],'surface':r['surface_area_unit2'],'signed_volume':float(volume),'vertices':len(V),'triangles':len(T),'scope':'synthetic supplied binary masks and calibrated orthographic visual hull; exact pure SCAN3D projection/cut with zero margin, own voxel mesh for synthetic geometry. Not smooth marching cubes, real reconstruction, hidden geometry or metric certification'}
    (ROOT/'receipt-l2-06-011.json').write_text(json.dumps(rec,indent=2,default=bool));print(json.dumps(rec,default=bool))
if __name__=='__main__':main()

