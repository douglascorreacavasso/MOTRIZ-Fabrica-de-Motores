import pytest
from mnemos import Engine

S=('SRC','task','v1')
D=('DST','task','v1')
C={'fields':{'x':{'unit':'1','min':-1000,'max':1000}},'label_meaning':{'0':'negative','1':'positive'},'license':'internal'}

def populate(tmp_path):
    e=Engine(tmp_path/'db.sqlite')
    for scope in (S,D): e.register_passport(*scope,C)
    for split,offset in [('train',1),('retention',101),('recent',201)]:
        for i in range(20):
            y=i%2
            e.add(*D,{'x':(offset+i)*(1 if y else -1)},y,split=split,event_id=split+str(i))
    e.grant('SRC','DST','task','v1')
    return e

def test_transfer_conflict_and_no_mutation(tmp_path):
    e=populate(tmp_path)
    e.add(*S,{'x':-1},1,share=True,event_id='conflict')
    e.add(*S,{'x':-101},0,share=True,event_id='leak')
    e.add(*S,{'x':-301},0,share=True,event_id='fresh')
    n=e.stats()['events']
    r=e.validate_transfer('SRC','DST','task','v1',commit=True)
    assert r['conflicts']==1 and r['leakage']==1 and not r['accepted']
    assert r['imported']==0 and e.stats()['events']==n
    assert e.predict(*D,{'x':1})['version'] is None

def test_validation_preview_and_permissions(tmp_path):
    e=populate(tmp_path)
    e.add(*S,{'x':-301},0,share=True,event_id='fresh')
    n=e.stats()['events']
    r=e.validate_transfer('SRC','DST','task','v1')
    assert r['candidates']==1 and r['imported']==0 and not r['promoted']
    assert e.stats()['events']==n
    e.grant('SRC','DST','task','v1',False)
    with pytest.raises(PermissionError): e.validate_transfer('SRC','DST','task','v1',commit=True)

def test_prediction_contract(tmp_path):
    e=populate(tmp_path)
    with pytest.raises(ValueError): e.predict(*D,{'unexpected':1})
    with pytest.raises(ValueError): e.predict(*D,{'x':2000})

def test_river_and_adwin(tmp_path):
    pytest.importorskip('river')
    from mnemos.core import learner
    m=learner('river')
    for i in range(300):
        m.learn({'x':float(1 if i%2 else -1)},i%2)
    assert m.probability({'x':1})>m.probability({'x':-1})
    from mnemos.demo import seed
    e=Engine(tmp_path/'river.sqlite')
    seed(e)
    scope=('DEMO','binary','numeric-v1')
    result=e.train(*scope,'river')
    assert result['n_train']==500
    for i in range(120):
        x={'x':.8,'z':.4}
        prediction=e.predict(*scope,x)['prediction']
        assert prediction is not None
        e.observe(*scope,x,prediction if i<60 else 1-prediction,'river-obs-'+str(i))
    report=e.adwin_report(*scope)
    assert report['method']=='ADWIN' and report['n']==120 and report['status']=='alert'

def test_sklearn_backend():
    pytest.importorskip('sklearn')
    from mnemos.core import learner
    m=learner('sklearn-online')
    for i in range(80):
        m.learn({'x':1. if i%2 else -1.},i%2)
    assert m.probability({'x':1.})>m.probability({'x':-1.})

def test_positive_transfer_atomic_and_idempotent(tmp_path):
    e=Engine(tmp_path/'positive.sqlite')
    for scope in (S,D): e.register_passport(*scope,C)
    # Recipient training labels deliberately conflict with the validation concept.
    for i in range(20):
        y=i%2
        e.add(*D,{'x':(1+i/100)*(1 if y else -1)},1-y,event_id='base-'+str(i))
        for split,offset in [('retention',2),('recent',3)]:
            e.add(*D,{'x':(offset+i/100)*(1 if y else -1)},y,split=split,event_id=split+str(i))
    for i in range(200):
        y=i%2
        e.add(*S,{'x':(1.3+i/1000)*(1 if y else -1)},y,share=True,event_id='src-'+str(i))
    e.grant('SRC','DST','task','v1')
    n=e.stats()['events']
    p=e.validate_transfer('SRC','DST','task','v1')
    assert p['accepted'] and p['imported']==0 and e.stats()['events']==n
    r=e.validate_transfer('SRC','DST','task','v1',commit=True)
    assert r['accepted'] and r['imported']==200 and not r['promoted']
    assert e.stats()['events']==n+200
    assert e.validate_transfer('SRC','DST','task','v1',commit=True)['imported']==0
    assert e.predict(*D,{'x':1})['version'] is None
