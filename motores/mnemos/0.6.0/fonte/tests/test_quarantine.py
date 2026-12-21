import pytest
from mnemos import Engine
S=('P','task','v1')
C={'fields':{'mass':{'unit':'g','min':0,'max':1000},'ratio':{'unit':'1','min':0,'max':1}},'label_meaning':{'0':'neg','1':'pos'},'license':'internal'}

def test_review_isolation(tmp_path):
    e=Engine(tmp_path/'db'); e.register_passport(*S,C)
    x={'mass':1,'ratio':.2}
    assert e.stage(*S,x,1,'a','suspect')['state']=='pending'
    assert e.stage(*S,x,1,'a','suspect')['duplicate']
    assert e.recall(*S,x)==[]
    with pytest.raises(ValueError): e.review('Q',*S[1:],'a',True,'ok')
    assert e.review(*S,'a',True,'checked')['eligible_for_training']
    assert e.recall(*S,x)[0]['id']=='a'
    with pytest.raises(ValueError): e.review(*S,'a',True,'again')
    e.stage(*S,x,0,'b','bad'); e.review(*S,'b',False,'incorrect')
    assert [r['id'] for r in e.recall(*S,x)]==['a']
    assert e.quarantine_list(*S,'rejected')[0]['id']=='b'
    assert Engine(tmp_path/'db').quarantine_list(*S,'approved')[0]['id']=='a'

def test_normalized_recall(tmp_path):
    e=Engine(tmp_path/'db'); q={'mass':0,'ratio':0}
    with pytest.raises(ValueError): e.recall_normalized(*S,q)
    e.register_passport(*S,C)
    e.add(*S,{'mass':100,'ratio':0},1,event_id='a')
    e.add(*S,{'mass':0,'ratio':.5},0,event_id='b')
    assert e.recall(*S,q)[0]['id']=='b'
    assert e.recall_normalized(*S,q)[0]['id']=='a'
    with pytest.raises(ValueError): e.recall_normalized(*S,{'mass':0})

def test_reserved_id(tmp_path):
    e=Engine(tmp_path/'db'); x={'v':1}
    e.stage(*S,x,1,'a','check')
    with pytest.raises(ValueError): e.add(*S,x,0,event_id='a')
    assert e.quarantine_list(*S)[0]['state']=='pending'
    assert e.review(*S,'a',True,'checked')['state']=='approved'

def test_demo(tmp_path):
    from mnemos.demo import seed
    e=Engine(tmp_path/'db')
    r=seed(e)
    assert r['accepted'] and r['retention_after']>.90 and r['recent_after']>.90
    assert e.stats()['events']==700
