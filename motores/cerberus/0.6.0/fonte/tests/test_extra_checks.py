import hashlib
import json
import pytest
from cerberus.validators import validate


def write(tmp,name,data):
    p=tmp/name;p.write_text(json.dumps(data),encoding='utf-8');return str(p)

@pytest.mark.parametrize('duplicate',[False,True])
def test_sbom(tmp_path,duplicate):
    a={'name':'A','version':'1','type':'library','bom-ref':'a'}
    b={**a,'bom-ref':'a' if duplicate else 'b'}
    r=validate('sbom',[write(tmp_path,'bom.json',{'bomFormat':'CycloneDX','components':[a,b]})]);assert r['status']==('REPROVADO' if duplicate else 'INCONCLUSIVO')
    assert r['results'][-1]['status']=='NOT_RUN'

def test_sbom_incomplete(tmp_path):
    r=validate('sbom',[write(tmp_path,'bom.json',{'bomFormat':'CycloneDX','components':[{'name':'a'}]})]);assert r['status']=='REPROVADO'

@pytest.mark.parametrize('limit,status',[('0','REPROVADO'),('50','INCONCLUSIVO')])
def test_ai_regression(tmp_path,limit,status):
    cases=[{'id':'a','expected':'x','baseline':'x','candidate':'y'},{'id':'b','expected':'z','baseline':'z','candidate':'z'}]
    r=validate('ai_eval',[write(tmp_path,'ai.json',{'cases':cases}),'50',limit]);assert r['status']==status;assert r['details']['ids_regressoes']==['a']

def test_ai_duplicate(tmp_path):
    a={'id':'a','expected':'x','baseline':'x','candidate':'x'}
    with pytest.raises(ValueError):validate('ai_eval',[write(tmp_path,'ai.json',{'cases':[a,a]}),'100','0'])

def test_stable(tmp_path):
    p=tmp_path/'a';p.write_text('x');r=validate('stability',[str(p),'3','.05']);assert r['status']=='INCONCLUSIVO';assert len(r['details']['samples'])==3;assert r['details']['elapsed_s']>=.1

def test_changed(tmp_path,monkeypatch):
    p=tmp_path/'a';p.write_text('x');monkeypatch.setattr('cerberus.extra_checks.time.sleep',lambda _:p.write_text('y'))
    r=validate('stability',[str(p),'2','.05']);assert r['status']=='REPROVADO';assert r['details']['samples'][1]['matches_initial'] is False

def test_duration_limit(tmp_path):
    with pytest.raises(ValueError):validate('stability',[str(tmp_path/'x'),'20','1'])

def test_ptsa_ui_adapter(tmp_path):
    p=tmp_path/'log';p.write_text('evidence');h=hashlib.sha256(p.read_bytes()).hexdigest();m={'protocol':'PTSA 1.0','gates':{f'G{i}':{'status':'PASS','reviewer':'declared','evidence':{'path':'log','sha256':h}} for i in range(7)}}
    r=validate('ptsa_check',[str(tmp_path),write(tmp_path,'gates.json',m)]);assert r['status']=='INCONCLUSIVO';assert r['details']['integridade_documental'];assert not r['details']['release_authorized'];assert len(r['results'])==8
    m['gates']['G3']['status']='FAIL';r=validate('ptsa_check',[str(tmp_path),write(tmp_path,'gates.json',m)]);assert r['status']=='REPROVADO'
