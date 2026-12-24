"""Read-only local reconciliation / restore validation. Does not activate motors."""
import sqlite3,json,hashlib,shutil,tempfile
from contextlib import closing
from pathlib import Path
BASE=Path(__file__).resolve().parent
SOURCES=('lab-checkout','lab-instalado','teste-2')
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
 with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as db:
  return { (s,v):hashlib.sha256(json.dumps(json.loads(c),sort_keys=True,separators=(',',':')).encode()).hexdigest() for s,v,c in db.execute('select slug,versao,contrato from versoes')}
def validate_index_policy(db):
 if db.execute('pragma user_version').fetchone() != (0,):
  raise ValueError('schema de indice nao reconhecido')
 if db.execute('pragma quick_check').fetchone() != ('ok',):
  raise ValueError('indice corrompido')
 if db.execute('select estado,ativa from politica').fetchall() != [('candidata-somente-leitura',0)]:
  raise ValueError('politica de indice nao permite leitura candidata')

def build(base):
 manifest=json.loads((base/'snapshot-manifest.json').read_text())
 versions={};preserved={}
 for src in SOURCES:
  db=base/(src+'.snapshot.sqlite')
  if digest(db)!=manifest[src]['sha256']:raise ValueError('snapshot hash inconsistente')
  preserved[src]=manifest[src]['tables']
  for key,h in rows(db).items():
   versions.setdefault(key,{}).setdefault(h,[]).append(src)
 return dict(schema='motriz.reconciliacao.v1',indexable_slugs=len({s for s,_ in versions}),keys=len(versions),
  distinct_contracts=sum(map(len,versions.values())),conflicts=sum(len(v)>1 for v in versions.values()),
  preserved=preserved,activation=None)
def test_restore(base):
 manifest=json.loads((base/'snapshot-manifest.json').read_text())
 with tempfile.TemporaryDirectory(dir=base) as t:
  temp=Path(t)
  for src in SOURCES:
   db=base/(src+'.snapshot.sqlite');p=temp/db.name;shutil.copyfile(db,p)
   assert digest(p)==manifest[src]['sha256']
   with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as c:
    assert c.execute('pragma integrity_check').fetchone()==('ok',)
    for table in ('motores','versoes','nos','arestas','treinos'):
     assert c.execute('select count(*) from '+table).fetchone()[0]==manifest[src]['tables'][table]
 return len(SOURCES)
if __name__=='__main__':
 report=build(BASE);report['restored_and_verified']=test_restore(BASE)
 report['replay_identical']=report['keys']==build(BASE)['keys']
 (BASE/'reconciliation-report.json').write_text(json.dumps(report,indent=2))
 print(json.dumps({k:v for k,v in report.items() if k!='preserved'}))
