import base64
import cv2
import numpy as np
import pytest
from iris.studio import run, png, demo
from iris.core import automatic
from iris.video import track_clip
from iris import runtime

@pytest.fixture
def clip(tmp_path):
    path=tmp_path/'test.avi'; writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(160,120))
    assert writer.isOpened()
    for i in range(8):
        a=np.zeros((120,160,3),np.uint8); cv2.rectangle(a,(20+i*2,30),(60+i*2,80),(255,255,255),-1); writer.write(a)
    writer.release(); return path

def test_clip(clip):
    frames=list(track_clip(clip,max_frames=5)); assert len(frames)==5
    assert [x['index'] for x in frames]==list(range(5)); assert frames[0]['regions']
    assert frames[0]['regions'][0]['object_id']==frames[-1]['regions'][0]['object_id']
    assert frames[-1]['regions'][0]['bbox_xyxy'][0]>frames[0]['regions'][0]['bbox_xyxy'][0]

def test_video_api(clip):
    d=run({'op':'video','video':base64.b64encode(clip.read_bytes()).decode(),'suffix':'.avi','max_frames':8}); assert len(d['frames'])==8
    assert d['frames'][0]['original'].startswith('data:image/png;base64,')

def test_invalid_video(tmp_path):
    with pytest.raises(ValueError): list(track_clip(tmp_path/'none.mp4'))

def test_video_limit(clip):
    with pytest.raises(ValueError): list(track_clip(clip,max_frames=49))

def test_truth():
    a=demo(); truth=np.uint8(np.any(a!=a[0,0],axis=2))*255
    d=run({'op':'validate','image':png(a),'truth':png(truth)}); assert 'metrics' in d; assert 0<=d['metrics']['iou']<=1

def test_wrong_truth():
    with pytest.raises(ValueError): run({'op':'validate','truth':png(np.zeros((4,4),np.uint8))})

def test_runtime_missing(monkeypatch):
    monkeypatch.delenv('IRIS_SAM_CHECKPOINT',raising=False)
    assert not run({'op':'runtime'})['checkpoint']
    with pytest.raises(RuntimeError,match='Nenhum fallback'): run({'op':'auto','engine':'sam2.1'})

def test_unknown_engine():
    with pytest.raises(ValueError): run({'op':'auto','engine':'fake'})

def test_runtime_adapter_contract(monkeypatch,tmp_path):
    from iris.core import Region
    class Stub:
        def __init__(self,*args): pass
        def segment(self,image,box,positive,negative): return Region(np.ones(image.shape[:2],bool),'test-double')
        def automatic(self,image): return [self.segment(image,None,(),())]
    p=tmp_path/'placeholder.pt';p.touch()
    monkeypatch.setenv('IRIS_SAM_CHECKPOINT',str(p));monkeypatch.setattr(runtime,'SAM2',Stub);monkeypatch.setattr(runtime,'_model',None);monkeypatch.setattr(runtime,'_key',None)
    assert run({'op':'auto','engine':'sam2.1'})['regions'][0]['engine']=='test-double'
    assert run({'op':'box','engine':'sam2.1'})['regions'][0]['engine']=='test-double'

def test_many_components():
    a=np.zeros((256,256,3),np.uint8);a[::4,::4]=255
    r=automatic(a,1,32);assert len(r)==32;assert all(x.mask.sum()==1 for x in r)
