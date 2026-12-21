import pytest
from cerberus.geometry import transverse_crossings
from cerberus.validators import validate

V=[[0,0,0],[2,0,0],[0,2,0],[.5,.5,-1],[.5,.5,1],[.5,1.5,1]]
F=[[0,1,2],[3,4,5]]

def test_crossing():
    pytest.importorskip('numpy');r=transverse_crossings(V,F);assert r['crossings']==[[0,1]] and not r['truncated']

def test_disjoint():
    pytest.importorskip('numpy');v=V[:3]+[[x+10,y,z] for x,y,z in V[3:]];r=transverse_crossings(v,F);assert not r['crossings'] and r['pairs_tested']==0

def test_coplanar_no_false_definite_crossing():
    pytest.importorskip('numpy');r=transverse_crossings([[x,y,0] for x,y,z in V],F);assert not r['crossings'];assert 'coplanar' in r['scope']

def test_budget():
    pytest.importorskip('numpy');r=transverse_crossings(V,F,max_faces=1);assert r['truncated'];r=transverse_crossings(V,F,max_candidates=0);assert r['truncated']

def test_mesh_integrated(tmp_path):
    pytest.importorskip('trimesh');p=tmp_path/'cross.obj';p.write_text('\n'.join(['v '+' '.join(map(str,v)) for v in V]+['f '+' '.join(str(i+1) for i in f) for f in F]));r=validate('mesh',[str(p),'2','não']);assert r['status']=='REPROVADO';assert next(x for x in r['results'] if x['id']=='cruzamentos-transversais')['status']=='FAIL'
