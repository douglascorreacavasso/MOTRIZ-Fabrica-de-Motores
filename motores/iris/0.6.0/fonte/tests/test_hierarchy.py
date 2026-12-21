import numpy as np
import pytest
from iris.core import Region
from iris.hierarchy import containment
from iris.studio import run

def region(i, bounds):
    m=np.zeros((20,20),bool)
    x,y,X,Y=bounds;m[y:Y,x:X]=True
    return Region(m,'fixture',object_id=i)

def test_nested():
    rs=[region(1,(1,1,19,19)),region(2,(2,2,15,15)),region(3,(3,3,5,5)),region(4,(16,16,18,18))]
    n=containment(rs)
    assert [x['parent_id'] for x in n]==[None,1,2,1]
    assert n[2]['containment_ratio']==1

def test_disjoint_and_equal():
    rs=[region(1,(1,1,5,5)),region(2,(10,10,15,15)),region(3,(1,1,5,5))]
    assert all(x['parent_id'] is None for x in containment(rs))

def test_duplicate_ids():
    with pytest.raises(ValueError): containment([region(1,(1,1,5,5)),region(1,(2,2,4,4))])

def test_invalid_threshold():
    with pytest.raises(ValueError): containment([],0.2)

def test_empty():
    assert containment([])==[]

def test_mismatched():
    with pytest.raises(ValueError): containment([region(1,(1,1,5,5)),Region(np.ones((5,5),bool),'fixture',object_id=2)])

def test_api():
    d=run({'op':'hierarchy'})
    assert len(d['hierarchy'])==len(d['regions'])
    assert 'não identifica partes' in d['notes']
