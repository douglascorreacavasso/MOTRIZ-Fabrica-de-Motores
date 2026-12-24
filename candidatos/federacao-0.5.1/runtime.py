"""Prototype: local federation selection + allowlisted source-pinned ECO execution."""
import argparse,hashlib,json,os,re,sqlite3,sys,tempfile
from pathlib import Path
from contextlib import closing
from reconcile import validate_index_policy
BASE=(Path.home()/'Documents'/'GitHub'/'MOTRIZ-fusao-staging-20261222') if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
PINS={'lab-checkout':'1e6472f392426431f388c0f0b1fdb1ce8bbfdbe93d09870c5796054801f13281','teste-2':'0b010667df0fe4e2b41e6fc8fec7315f7af16af1206eb94fb4a2237ba37cc2de'}
def read_selection(p):
 selection=json.loads(p.read_text()) if p.exists() else {'current':'lab-checkout','previous':None}
 if not isinstance(selection,dict) or set(selection)!={'current','previous'}:
  raise ValueError('selecao invalida')
 current,previous=selection['current'],selection['previous']
 if not isinstance(current,str) or current not in PINS or (previous is not None and (not isinstance(previous,str) or previous not in PINS or previous==current)):
  raise ValueError('origem de selecao invalida')
 return selection

def atomic(p,v):
 fd,fn=tempfile.mkstemp(dir=p.parent)
 try:
  with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(v,f);f.flush();os.fsync(f.fileno())
  os.replace(fn,p)
 finally:
  if os.path.exists(fn):os.unlink(fn)
def main():
 p=argparse.ArgumentParser()
 p.add_argument('verb',choices=['catalog','select','run-eco','rollback'])
 p.add_argument('value',nargs='?')
 p.add_argument('--version',action='version',version='MOTRIZ Federacao 0.5.1-candidato')
 a=p.parse_args();state=BASE/'runtime-selection.json'
 selection=read_selection(state)
 if a.verb=='select':
  if a.value not in PINS:raise ValueError('origem fora da lista')
  if selection['current']!=a.value:
   selection={'current':a.value,'previous':selection['current']};atomic(state,selection)
 elif a.verb=='rollback':
  if selection['previous'] not in PINS:raise ValueError('nenhuma origem anterior')
  selection={'current':selection['previous'],'previous':selection['current']};atomic(state,selection)
 elif a.verb=='catalog':
  if not a.value or not re.fullmatch('[a-z0-9_-]{1,80}',a.value):raise ValueError('slug')
  with closing(sqlite3.connect((BASE/'federacao-candidata.sqlite').as_uri()+'?mode=ro',uri=True)) as c:
   validate_index_policy(c)
   result=c.execute('SELECT versao,contrato_sha256,origens FROM contratos WHERE slug=? ORDER BY versao,contrato_sha256',(a.value,)).fetchall()
  print(json.dumps({'selection':selection,'source_candidates':result}));return
 else:
  selected=selection['current']
  dest=BASE/'preservados'/selected/'motores'/'eco'/'0.1.0'
  assert selected in PINS and hashlib.sha256((dest/'motor.py').read_bytes()).hexdigest()==PINS[selected]
  if getattr(sys,'frozen',False):
   import runpy,random,statistics,math
   mod=runpy.run_path(str(dest/'motor.py'))
   result=mod['executar']({'valores':[1,3,2,5,4,7,6,8]}, {})
   print(json.dumps({'origin':selected,'motor':'eco','version':'0.1.0','result_sha256':hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()}));return
  checkout=Path.home()/'Documents'/'GitHub'/'MOTRIZ-Fabrica-de-Motores'
  sys.path.insert(0,str(checkout))
  from motriz.contrato import rodar
  x=rodar(str(dest),[{'entrada':{'valores':[1,3,2,5,4,7,6,8]},'parametros':{}}])
  assert len(x.get('resultados',[]))==1 and x['resultados'][0]['ok']
  print(json.dumps({'origin':selected,'motor':'eco','version':'0.1.0','result_sha256':hashlib.sha256(json.dumps(x['resultados'][0]['saida'],sort_keys=True).encode()).hexdigest()}));return
 print(json.dumps(selection))
if __name__=='__main__':main()
