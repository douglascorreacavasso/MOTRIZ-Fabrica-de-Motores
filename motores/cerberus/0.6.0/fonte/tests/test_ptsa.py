import hashlib
import pytest
from cerberus.ptsa import evaluate, GATES

def manifest(gates): return {'protocol':'PTSA 1.0','gates':gates}

def test_empty(tmp_path):
    r=evaluate(tmp_path,manifest({})); assert r['status']=='INCONCLUSIVO' and len(r['results'])==7 and not r['release_authorized']

def test_failure(tmp_path):
    assert evaluate(tmp_path,manifest({'G0':{'status':'FAIL'}}))['status']=='REPROVADO'

def test_na_unreviewed(tmp_path):
    assert evaluate(tmp_path,manifest({'G0':{'status':'NA'}}))['results'][0]['status']=='NOT_RUN'

def test_hashes_not_approval(tmp_path):
    p=tmp_path/'log.txt'; p.write_bytes(b'fixture'); item={'status':'PASS','reviewer':'fixture','evidence':{'path':p.name,'sha256':hashlib.sha256(b'fixture').hexdigest()}}
    r=evaluate(tmp_path,manifest({g:item for g in GATES})); assert r['integridade_documental'] and r['status']=='INCONCLUSIVO' and not r['release_authorized']
    p.write_bytes(b'changed'); assert not evaluate(tmp_path,manifest({'G0':item}))['integridade_documental']

def test_escape(tmp_path):
    r=evaluate(tmp_path,manifest({'G0':{'status':'PASS','reviewer':'x','evidence':{'path':'../secret','sha256':'x'}}})); assert r['results'][0]['status']=='NOT_RUN'

def test_unknown_gate(tmp_path):
    with pytest.raises(ValueError): evaluate(tmp_path,manifest({'G99':{}}))

def test_missing_reviewer(tmp_path):
    p=tmp_path/'log'; p.write_bytes(b'x'); r=evaluate(tmp_path,manifest({'G0':{'status':'PASS','evidence':{'path':'log','sha256':hashlib.sha256(b'x').hexdigest()}}})); assert r['results'][0]['status']=='NOT_RUN'
