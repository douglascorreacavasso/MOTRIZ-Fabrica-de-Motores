import numpy as np, pytest, cv2,json
from iris.core import Region,grabcut,automatic,attention,propagate,overlay,metrics
from iris.io import export,load_image
from iris.sam import SAM2
from PIL import Image

def scene(dx=0):
    a=np.full((120,160,3),25,np.uint8); m=np.zeros(a.shape[:2],np.uint8); cv2.circle(m,(65+dx,60),24,1,-1); a[m>0]=(230,180,80); return a,m.astype(bool)
@pytest.mark.parametrize('dx',[0,3,8,-5])
def test_grabcut(dx):
    a,m=scene(dx); r=grabcut(a,(30+dx,25,100+dx,95),[(65+dx,60)],[(35+dx,30)]); assert metrics(r.mask,m)['iou']>.98
@pytest.mark.parametrize('dx',[0,4,-6])
def test_auto(dx):
    a,m=scene(dx); rs=automatic(a); assert rs and metrics(rs[0].mask,m)['iou']>.98
@pytest.mark.parametrize('box',[(0,0,160,120),(-1,0,10,10),(5,5,5,20),(0,0,161,10)])
def test_bad_box(box):
    with pytest.raises(ValueError):grabcut(scene()[0],box)
def test_attention():
    a,m=scene(); h=attention(a); assert h.shape==m.shape and h.max()==1 and h.min()>=0
    assert not attention(np.zeros_like(a)).any()
def test_flow():
    a,m=scene(); b,n=scene(3); r=propagate(a,b,Region(m,'test',object_id=7)); assert r.object_id==7 and metrics(r.mask,n)['iou']>.8

def test_overlay():
    a,m=scene(); old=a.copy(); out=overlay(a,[Region(m,'test')]); assert np.array_equal(a,old) and not np.array_equal(a,out)
def test_export(tmp_path):
    a,m=scene(); dest=tmp_path/'result'; out=export(a,[Region(m,'test')],dest); assert out['regions'][0]['area']==int(m.sum()); assert np.array_equal(np.array(Image.open(dest/'mask_001.png'))>0,m); assert np.array_equal(np.array(Image.open(dest/'cut_001.png'))[:,:,3]>0,m); assert json.loads((dest/'regions.json').read_text())['schema']=='iris.region-set/1'
    with pytest.raises(FileExistsError):export(a,[],dest)
def test_load(tmp_path):
    a,_=scene(); p=tmp_path/'a.png'; Image.fromarray(a).save(p); assert np.array_equal(load_image(p),a)
def test_missing_model(tmp_path):
    with pytest.raises(FileNotFoundError):SAM2(tmp_path/'missing.pt')
def test_uniform(): assert automatic(np.zeros((20,20,3),np.uint8))==[]
def test_metrics():
    a=np.zeros((5,5),bool); assert metrics(a,a)=={'iou':1.,'dice':1.}; a[0,0]=1; assert metrics(a,~a)['iou']==0
