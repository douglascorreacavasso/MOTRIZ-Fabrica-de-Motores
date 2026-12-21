import hashlib
import cv2
import numpy as np
import pytest
from iris.advanced import alpha_matte,mask_trimap,depth_stats,exchange,similarity,associate
from iris.core import Region
from iris.studio import run,png,demo


def fixture():
    a=np.zeros((80,100,3),np.uint8); a[20:50,10:30]=(245,30,20); a[20:50,60:80]=(20,235,30)
    m=np.zeros(a.shape[:2],bool);m[20:50,10:30]=True
    n=np.zeros_like(m);n[20:50,60:80]=True
    return a,[Region(m,'fixture',object_id=1),Region(n,'fixture',object_id=2)]


def test_matte_reconstructs_linear_mixture():
    a=np.zeros((10,5,3),np.uint8);a[:]=np.array([0,64,128,192,255])[None,:,None];t=np.full((10,5),128,np.uint8);t[:,0]=0;t[:,-1]=255
    alpha=alpha_matte(a,t);assert np.max(np.abs(alpha[0]-np.array([0,64,128,192,255])/255))<1e-6

@pytest.mark.parametrize('bad',[np.zeros((10,5),np.uint8),np.full((10,5),7,np.uint8),np.zeros((2,2),np.uint8)])
def test_bad_trimap(bad):
    with pytest.raises(ValueError):alpha_matte(np.zeros((10,5,3),np.uint8),bad)

def test_trimap():
    a,rs=fixture();t=mask_trimap(rs[0].mask);assert set(np.unique(t))=={0,128,255};assert t[35,20]==255;assert t[0,0]==0

def test_degenerate_matte():
    a=np.zeros((10,5,3),np.uint8);t=np.full((10,5),128,np.uint8);t[:,0]=0;t[:,-1]=255
    assert np.all(alpha_matte(a,t)[:,1:4]==.5)

def test_depth():
    a,rs=fixture();d=np.zeros(a.shape[:2]);d[rs[0].mask]=.2;d[rs[1].mask]=.8
    rows=depth_stats(d,rs);assert rows[0]['median']==.2 and rows[1]['median']==.8 and rows[0]['samples']==600

@pytest.mark.parametrize('bad',[np.ones((5,5)),np.full((80,100),np.nan),np.full((80,100),1.1)])
def test_invalid_depth(bad):
    _,rs=fixture()
    with pytest.raises(ValueError):depth_stats(bad,rs)

@pytest.mark.parametrize('pattern',[np.zeros((2,3),bool),np.ones((2,3),bool),np.array([[1,0,1],[0,1,0]],bool)])
def test_exchange_roundtrip(pattern):
    a=np.zeros((2,3,3),np.uint8);data=exchange(a,[Region(pattern,'fixture')],'test');r=data['regions'][0];flat=np.repeat(np.arange(len(r['mask_rle']))%2,r['mask_rle']).astype(np.uint8)
    assert np.array_equal(flat.reshape(2,3),pattern);assert r['mask_sha256']==hashlib.sha256(flat.tobytes()).hexdigest()

def test_similarity_self():
    a,rs=fixture();rows=similarity(a,rs,a,rs[::-1]);assert rows[0]['matches'][0]=={'reference_id':1,'similarity':1.0};assert rows[1]['matches'][0]['reference_id']==2

def test_association_moved_and_missing():
    a,rs=fixture();b=np.zeros_like(a);m=np.roll(rs[0].mask,4,axis=1);b[m]=a[rs[0].mask][0];new=[Region(m,'fixture',object_id=99)]
    matched,rows=associate(a,b,rs,new);assert len(matched)==1 and matched[0].object_id==1;assert rows[1]['state']=='not_confirmed'

def test_association_ambiguous():
    a,rs=fixture();new=[Region(rs[0].mask,'x',object_id=9),Region(rs[0].mask,'x',object_id=10)]
    matched,rows=associate(a,a,rs,new);assert not matched and rows[0]['state']=='not_confirmed'

def test_api_matte():
    a,rs=fixture();d=run({'op':'matting','image':png(a),'trimap':png(mask_trimap(rs[0].mask))});assert d['secondary'].startswith('data:image/png');assert 'contínuo' in d['notes']

def test_api_depth():
    a=demo();dep=np.tile(np.arange(a.shape[1],dtype=np.float32)/(a.shape[1]-1),(a.shape[0],1));d=run({'op':'depth','depth':png(np.uint8(dep*255))});assert d['depth_stats'];assert all(0<=r['median']<=1 for r in d['depth_stats'])

def test_api_depth_missing():
    with pytest.raises(ValueError,match='Importe'):run({'op':'depth'})

def test_api_recognition():
    d=run({'op':'recognition','second':png(demo())});assert d['similarity'];assert d['similarity'][0]['matches'][0]['similarity']==1.

def test_api_exchange():
    d=run({'op':'exchange'});assert d['exchange']['schema']=='iris.regions/1';assert len(d['exchange']['regions'])==len(d['regions'])

def test_api_association():
    d=run({'op':'associate'});assert d['association'];assert all(r['state'] in ('matched_candidate','not_confirmed') for r in d['association'])

def test_api_depth_rejects_16bit():
    a=demo();d=np.zeros(a.shape[:2],np.uint16)
    with pytest.raises(ValueError,match='8 bits'):run({'op':'depth','depth':png(d)})

def test_api_depth_rejects_rgb():
    with pytest.raises(ValueError,match='8 bits'):run({'op':'depth','depth':png(demo())})

def test_fragmented_rle():
    a=np.zeros((600,600,3),np.uint8);m=np.indices((600,600)).sum(0)%2==0
    with pytest.raises(ValueError,match='fragmentada'):exchange(a,[Region(m,'fixture')],'test')

def test_memory_api():
    a=demo();d=run({'op':'memory'});h=d['descriptors'][0]['histogram'];data=run({'op':'memory','memory':[{'id':'x','label':'teste','histogram':h}]});assert data['recall'][0]['matches'][0]['similarity']==1.

def test_memory_invalid():
    with pytest.raises(ValueError,match='Descritor inválido'):run({'op':'memory','memory':[{'id':'x','label':'bad','histogram':[1]}]})

def test_annotation_api():
    a=demo();d=run({'op':'annotation','box':[10,20,200,250]});assert d['exchange']['regions'];assert d['exchange']['operation']=='annotation';assert 'Nenhum treinamento' in d['notes']
