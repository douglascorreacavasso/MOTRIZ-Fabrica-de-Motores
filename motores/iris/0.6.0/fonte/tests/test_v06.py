import numpy as np, cv2, pytest, base64
from iris.recovery import RecoveryTracker,recover_clip
from iris.studio import run
from iris.runtime import checkpoint_path

def fixture():
    rng=np.random.default_rng(6); a=np.zeros((100,160,3),np.uint8)
    patch=rng.integers(45,255,(28,24,3),dtype=np.uint8); a[25:53,30:54]=patch
    return a,patch,[26,21,58,57]

def test_recover_gap():
    a,p,b=fixture(); t=RecoveryTracker(a,b);r,d=t.update(a);assert d['state']=='tracked_candidate' and r.mask.any()
    for _ in range(3):
        r,d=t.update(np.zeros_like(a));assert d['state']=='lost' and not r.mask.any()
    other=np.zeros_like(a);other[30:58,80:104]=p
    r,d=t.update(other);assert d['state']=='recovered_candidate' and r.metadata()['bbox_xyxy'][0]>=75

def test_duplicate_rejected():
    a,p,b=fixture();t=RecoveryTracker(a,b); a[25:53,100:124]=p
    r,d=t.update(a);assert d['state']=='lost' and not r.mask.any()

def test_expiry():
    a,p,b=fixture();t=RecoveryTracker(a,b,max_gap=2)
    t.update(np.zeros_like(a));r,d=t.update(np.zeros_like(a));assert d['state']=='expired'
    r,d=t.update(a);assert not r.mask.any() and d['state']=='expired'

def test_uniform_rejected():
    with pytest.raises(ValueError,match='texturizada'): RecoveryTracker(np.zeros((40,40,3),np.uint8),[2,2,20,20])

def test_bad_size():
    a,p,b=fixture();t=RecoveryTracker(a,b)
    with pytest.raises(ValueError):t.update(a[:50])

def test_checkpoint_default(monkeypatch):
    monkeypatch.delenv('IRIS_SAM_CHECKPOINT',raising=False);monkeypatch.setenv('IRIS_SAM_VARIANT','tiny')
    assert checkpoint_path().name=='sam2.1_hiera_tiny.pt' and checkpoint_path().parent.name=='models'

def test_bad_variant(monkeypatch):
    monkeypatch.setenv('IRIS_SAM_VARIANT','unknown')
    with pytest.raises(ValueError):checkpoint_path()

def test_video_recovery_api(tmp_path):
    a,p,b=fixture();path=tmp_path/'r.avi';w=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(160,100));assert w.isOpened()
    for frame in [a,np.zeros_like(a),a]:w.write(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))
    w.release();payload={'op':'video','video':base64.b64encode(path.read_bytes()).decode(),'suffix':'.avi','tracking':'recovery','box':b}
    d=run(payload);assert [f['recovery']['state'] for f in d['frames']]==['tracked_candidate','lost','recovered_candidate'];assert d['frames'][1]['regions'][0]['area']==0;assert d['frames'][0]['mask'].startswith('data:image/png;base64,')
    payload.pop('box')
    with pytest.raises(ValueError,match='caixa'):run(payload)
