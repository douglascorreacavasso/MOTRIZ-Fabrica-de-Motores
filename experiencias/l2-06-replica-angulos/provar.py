from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'replica-3d-por-angulos'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def view(yaw,hx,hy):
    im=np.full((64,64,3),25,np.uint8);im[32-hy:33+hy,32-hx:33+hx]=230
    a,b,c,d=32-hx,32-hy,32+hx,32+hy
    return {'imagem':im.tolist(),'polygon':[[a/63,b/63],[c/63,b/63],[c/63,d/63],[a/63,d/63]],'yaw':yaw,'pitch':0,'pixels_per_unit':1,'cx':32,'cy':32}
def main():
    Pgrid=np.array([(x,y,z) for x in range(-17,18) for y in range(-12,13) for z in range(-7,8)])
    expected=((abs(Pgrid[:,0])<=15)&(abs(Pgrid[:,1])<=10)&(abs(Pgrid[:,2])<=5))
    views=[view(0,15,10),view(90,5,10)]
    a=executar({'vistas':views,'pontos':Pgrid.tolist()});v=np.asarray(a['occupied'],bool)
    baseline=executar({'vistas':views[:1],'pontos':Pgrid.tolist()});b=np.asarray(baseline['occupied'],bool)
    iou=float((v&expected).sum()/(v|expected).sum());iou1=float((b&expected).sum()/(b|expected).sum())
    checks={'two_views_improve':iou>iou1,'cuboid_occupancy_iou':iou>=.99,'no_hidden_geometry_claim':a['scope']=='visual_hull_voxels_no_mesh_no_hidden_geometry','empty_views_rejected':bool(executar({'vistas':[],'pontos':[[0,0,0]]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('replica-3d-por-angulos',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':{}}]);q=(n.get('resultados') or [{}])[0];ok=bool(q.get('ok') and q.get('saida',{}).get('erro'))
    active=f.b.q('select versao_ativa from motores where slug=?',('replica-3d-por-angulos',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'actual SCAN3D _carvar+Vista, OCROTA observe_shape manual synthetic polygons; voxel occupancy cuboid only; skimage meshing unavailable, no full 3D reconstruction','checks':checks,'iou_one_view':iou1,'iou_two_views':iou,'occupied_count':a['count'],'expected_count':int(expected.sum()),'gate_direct':all(checks.values()),'native_single_ok':ok,'active':active,'source_hashes':{str(q.relative_to(P)):hashlib.sha256(q.read_bytes()).hexdigest() for q in P.rglob('*.py') if q.name!='__init__.py'}}
    (ROOT/'receipt-l2-06.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    if not ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

