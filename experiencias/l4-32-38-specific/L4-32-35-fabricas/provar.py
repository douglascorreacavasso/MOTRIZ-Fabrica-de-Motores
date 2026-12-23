from pathlib import Path
import sys,json,math,re,ast,hashlib,unicodedata,importlib.util,time
from collections import Counter
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'L2-25-contador-tentativas'),str(BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1')]
import numpy as np
from auditoria_temporal import placar
from p_v31 import conformidade
def funcs(path,names,ns):
 for n in ast.parse(path.read_text(encoding='utf-8-sig')).body:
  if isinstance(n,ast.FunctionDef) and n.name in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'selected','exec'),ns)
 return ns
def save(i,c,scope,extra={}):
 r={'id':f'L4-{i}','checks':c,'pass_fixture':all(c.values()),'scope':scope,**extra};(ROOT/f'receipt-l4-{i}.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
def do32():
 ns=funcs(BASE/'L3-03-babel-parcial'/'evidencia-source.py',{'identidade','grafo_validado'},{'Counter':Counter,'json':json})
 a,_=ns['grafo_validado']([{'id':1},{'id':'1'}],[{'source':1,'target':'1','type':'demo'}]);b,_=ns['grafo_validado']([{'id':1}],[{'source':1,'target':'1'}])
 c={'typed_ids_distinct':a['ids_unicos']==2,'valid_edge':a['arestas_invalidas']==0,'invalid_missing_typed_edge':b['arestas_invalidas']==1}
 save('32',c,'actual Fabrica de Regras typed graph and MRC descriptive score; MRCF not integrated; no rule activation',{'mrc':placar([1,1],[1,1])})
def do33():
 p=BASE/'L4-16-19-specific'/'formula-source.py';s=importlib.util.spec_from_file_location('formula',p);f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
 x=np.arange(20,dtype=float);y=x*x;pred=f.evaluate('x*x',['x'],x.reshape(-1,1));wrong=f.evaluate('x',['x'],x.reshape(-1,1))
 ns=funcs(BASE/'L3-13-kairos'/'micro-source.py',{'_number','geometry'},{'np':np,'math':math});pts=ns['geometry'](x.tolist(),y.tolist())['points']
 c={'formula_exact':f.metrics(pred,y)['acerto']==1,'linear_wrong':f.metrics(wrong,y)['acerto']<.2,'second_derivative':all(abs(p['d2']-2)<1e-7 for p in pts)}
 save('33',c,'Fabrica formula restricted evaluation, MRCF derivatives, MRC descriptive score on known synthetic quadratic only',{'mrc':placar([1,0],[1,0]),'derivative_points':len(pts)})
def do34():
 a=conformidade({'variantes':[['a','b','c'],['a','d','c']],'observado':['a','d','c']});b=conformidade({'variantes':[['a','b','c']],'observado':['a','d','c']})
 c={'variant_match':a['distancia']==0,'wrong_variant_detected':b['distancia']==1,'mrc_equal_expected':placar([1,1],[1,1])['saldo']==0}
 save('34',c,'actual recipe finite sequence matching and MRC descriptive; MRCF not integrated; no automation')
def do35():
 p=ROOT/'meta-source.py';ns=funcs(p,{'tokens'},{'re':re,'unicodedata':unicodedata})
 t=ns['tokens']('Demo demo Forma forma 3');s=ns['tokens']('Demo outro')
 c={'dedup_tokens':t==['3','demo','forma'],'different_fixture':s==['demo','outro'],'shared_tokens':set(t)&set(s)=={'demo'}}
 save('35',c,'actual Metacognicao pure token profile, no memory access or inference; MRCF not integrated',{'source_sha':hashlib.sha256(p.read_bytes()).hexdigest(),'tokens':t})
for f in (do32,do33,do34,do35):f()
