"""Side-by-side reconciliation pilot. Never imports into a production database."""
import json,sqlite3,tempfile,os
from contextlib import closing
from pathlib import Path
from reconcile import SOURCES,rows,build,validate_index_policy
def stage(base):
 report=build(base)
 joint={}
 for source in SOURCES:
  for (slug,v),h in rows(base/(source+'.snapshot.sqlite')).items():
   joint.setdefault((slug,v),{}).setdefault(h,[]).append(source)
 target=base/'federacao-candidata.sqlite'
 if target.exists():
  with closing(sqlite3.connect(target.as_uri()+'?mode=ro',uri=True)) as c:
   validate_index_policy(c)
   if c.execute('select count(*) from contratos').fetchone()[0]!=report['distinct_contracts']:raise RuntimeError('índice existente diverge; não sobrescrever')
   actual=c.execute('select slug,versao,contrato_sha256,origens from contratos order by slug,versao,contrato_sha256').fetchall()
   expected=sorted((s,v,h,json.dumps(names)) for (s,v),variants in joint.items() for h,names in variants.items())
   if actual!=expected:raise RuntimeError('divergência nos contratos')
   return 'replay'
 fd,tmp=tempfile.mkstemp(prefix='federacao-',suffix='.tmp',dir=base);os.close(fd)
 try:
  with closing(sqlite3.connect(tmp)) as c, c:
   c.execute('create table contratos(slug text,versao text,contrato_sha256 text,origens text,primary key(slug,versao,contrato_sha256))')
   c.execute('create table politica(estado text, ativa int)')
   c.execute("insert into politica values('candidata-somente-leitura',0)")
   c.executemany('insert into contratos values(?,?,?,?)',[(s,v,h,json.dumps(names)) for (s,v),variants in joint.items() for h,names in variants.items()])
  if target.exists():raise RuntimeError('staging concorrente')
  os.rename(tmp,target)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 return 'staged'
if __name__=='__main__':
 p=Path(__file__).resolve().parent
 print(stage(p),stage(p))
 with closing(sqlite3.connect((p/'federacao-candidata.sqlite').as_uri()+'?mode=ro',uri=True)) as c:
  print(c.execute('select count(*) from contratos').fetchone(),c.execute('select estado,ativa from politica').fetchone())
