import pytest
from iris.studio import run,png,demo
@pytest.mark.parametrize('op',['auto','box','compare','attention','contours','mask','alpha','validate','refine','light','motion','track','original'])
def test_operation(op):
    r=run({'op':op,'demo_truth':True}); assert r['result'].startswith('data:image/png;base64,'); assert r['width']==640; assert r['ms']>=0
    if op=='validate': assert 0<=r['metrics']['iou']<=1

def test_no_reference():
    assert 'metrics' not in run({'op':'validate','image':png(demo()),'demo_truth':True})
def test_invalid():
    with pytest.raises(ValueError): run({'op':'not-supported'})
def test_second_required():
    with pytest.raises(ValueError): run({'op':'motion','image':png(demo())})
