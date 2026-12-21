import json, sqlite3, zipfile, sys, platform
from pathlib import Path
import pytest
from cerberus.validators import validate
from cerberus.core import snapshot, dump, Store

def j(tmp,name,obj):
    p=tmp/name; dump(p,obj); return str(p)
def states(r): return {x['id']:x['status'] for x in r['results']}
@pytest.mark.parametrize('valid',[True,False])
def test_contract(tmp_path,valid):
    pytest.importorskip('jsonschema')
    r=validate('contract',[j(tmp_path,'schema.json',{'type':'object','required':['x'],'properties':{'x':{'type':'integer'}}}),j(tmp_path,'data.json',{'x':1 if valid else 'a'})]); assert r['status']==('INCONCLUSIVO' if valid else 'REPROVADO')
    assert states(r)['contrato-json-schema']==('PASS' if valid else 'FAIL')
def test_no_remote_ref(tmp_path):
    pytest.importorskip('jsonschema')
    with pytest.raises(ValueError,match='externa'): validate('contract',[j(tmp_path,'schema.json',{'$ref':'https://example.invalid/schema'}),j(tmp_path,'data.json',{})])
@pytest.mark.parametrize('valid',[True,False])
def test_api(tmp_path,valid):
    op={'operationId':'getX','responses':{'200':{'description':'ok'}}} if valid else {'operationId':'getX'}
    r=validate('openapi',[j(tmp_path,'api.json',{'openapi':'3.1.0','info':{'title':'API','version':'1'},'paths':{'/x':{'get':op}}})]); assert r['status']==('INCONCLUSIVO' if valid else 'REPROVADO')
def test_duplicate_operation(tmp_path):
    op={'operationId':'x','responses':{'200':{}}}; r=validate('openapi',[j(tmp_path,'api.json',{'openapi':'3.0.0','info':{'title':'x','version':'1'},'paths':{'/x':{'get':op,'post':op}}})]); assert r['status']=='REPROVADO'
@pytest.mark.parametrize('limit,expected',[('95','INCONCLUSIVO'),('94','REPROVADO')])
def test_metrics(tmp_path,limit,expected):
    p=j(tmp_path,'samples.json',{'samples':[{'latency_ms':i,'ok':i!=100} for i in range(1,101)]}); r=validate('metrics',[p,limit,'1']); assert r['status']==expected; assert r['results'][0]['detail']['p95_ms']==95
@pytest.mark.parametrize('valid',[True,False])
def test_sqlite(tmp_path,valid):
    if not hasattr(sqlite3.Connection,'deserialize'): pytest.skip('requires Python 3.11+')
    p=tmp_path/'test.db'
    with sqlite3.connect(p) as c:
        c.executescript('CREATE TABLE a(id INTEGER PRIMARY KEY); CREATE TABLE b(id INTEGER REFERENCES a(id)); INSERT INTO a VALUES(1);'); c.execute('INSERT INTO b VALUES (?)',(1 if valid else 2,))
    old=p.read_bytes(); r=validate('persistence',[str(p)]); assert r['status']==('INCONCLUSIVO' if valid else 'REPROVADO'); assert p.read_bytes()==old
@pytest.mark.parametrize('valid',[True,False])
def test_mesh(tmp_path,valid):
    pytest.importorskip('trimesh'); p=tmp_path/'mesh.obj'; p.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 3 2\nf 1 2 4\nf 2 3 4\n'+('f 3 1 4\n' if valid else 'f 1 1 1\n')); r=validate('mesh',[str(p),'1','sim']); assert r['status']==('INCONCLUSIVO' if valid else 'REPROVADO'); assert states(r)['autointersecoes-e-colisoes']=='NOT_RUN'
@pytest.mark.parametrize('valid',[True,False])
def test_package(tmp_path,valid):
    p=tmp_path/'test.zip';
    with zipfile.ZipFile(p,'w') as z: z.writestr('folder/test.txt' if valid else '../escape.txt','test')
    r=validate('package',[str(p)]); assert r['status']==('INCONCLUSIVO' if valid else 'REPROVADO'); assert not (tmp_path.parent/'escape.txt').exists()
def test_compatibility(tmp_path):
    p=j(tmp_path,'env.json',{'platform':platform.system(),'python_min':'3.10','modules':['json']}); assert validate('compatibility',[p])['status']=='INCONCLUSIVO'
    p=j(tmp_path,'env.json',{'platform':'impossible','python_min':'99.0','modules':['no_such_cerberus_module_123']}); assert validate('compatibility',[p])['status']=='REPROVADO'
def test_backup(tmp_path):
    p=tmp_path/'backup'; p.mkdir(); f=p/'a'; f.write_text('x'); manifest=j(tmp_path,'baseline.json',snapshot(p)); assert validate('backup',[str(p),manifest])['status']=='INCONCLUSIVO'; f.write_text('y'); assert validate('backup',[str(p),manifest])['status']=='REPROVADO'
def test_store(tmp_path):
    p=j(tmp_path,'api.json',{}); r=validate('openapi',[p]); s=Store(tmp_path/'data'); out=s.save(r); assert out.exists() and out.with_suffix('.html').exists() and len(s.history())==1
