import pathlib,subprocess,hashlib,ast,json
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--github-root',required=True);parser.add_argument('--native',required=True);args=parser.parse_args();base=pathlib.Path(args.github_root);out=pathlib.Path(args.native);out.mkdir(parents=True,exist_ok=True)
dirs={x.name:x for x in base.iterdir() if x.is_dir()}
def pick(s):return next(p for n,p in dirs.items() if s.casefold() in n.casefold())
repo={'motriz':pick('MOTRIZ-Fabrica-de-Motores'),'rules':pick('brica de Regras'),'formula':pick('FABRICA_DE_FORMULAS'),'meta':pick('Fabrica_Metacognicao'),'recipes':pick('brica de Receitas'),'api':pick('New API')}
pins=[]
def fetch(key,commit,path):
 raw=subprocess.check_output(['git','-C',str(repo[key]),'show',commit+':'+path]);sha=hashlib.sha256(raw).hexdigest();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();actual=subprocess.check_output(['git','-C',str(repo[key]),'rev-parse',commit+':'+path],text=True).strip();assert blob==actual
 pins.append({'repo':key,'commit':commit,'file':path,'blob':blob,'sha256':sha})
 return raw
for n in ('motor.py','p_base.py','p_ver.py','p_plano.py'):
 raw=fetch('motriz','b7d5206a0f1d61c960220101b72b2efe4ba90fc2','motores/aprendiz/0.1.0/'+n)
 (out/('aprendiz_native.py' if n=='motor.py' else n)).write_bytes(raw)
def excerpt(raw,name,funcs,header,assign=()):
 src=raw.decode('utf8-sig' if False else 'utf-8-sig');t=ast.parse(src);rows=[]
 for n in t.body:
  if isinstance(n,ast.FunctionDef) and n.name in funcs:rows.append(ast.get_source_segment(src,n))
  elif isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in assign:rows.append(ast.get_source_segment(src,n))
 assert len(rows)==len(funcs)+len(assign)
 (out/name).write_text(header+'\n\n'+'\n\n'.join(rows)+'\n',encoding='utf8')
excerpt(fetch('rules','b9b7306b2802f5c8760441afac84e99c59fd7222','PROGRAMA/evidencia.py'),'rules_pure.py',{'identidade','grafo_validado'},'from collections import Counter\nimport json')
excerpt(fetch('formula','7d87b83fe8417f2082770b63c8e1db1666167169','fabrica/engine.py'),'formula_pure.py',{'names_ok','compile_expr','evaluate','within','metrics'},'import ast, math, re, keyword\nimport numpy as np',('FUN','OPS','NAME','MAX_ROWS'))
excerpt(fetch('meta','48261bcbd8f00ad4f500304e235e4c2bb2090989','app/cognicao31.py'),'meta_pure.py',{'tokens'},'import re, unicodedata')
recipe=fetch('recipes','d25484713caf4b005b4d3e4d54b9ff20ecefd679','src/receitas_v32.py')
excerpt(recipe,'recipe_native_plan.py',{'envelope','unicos','replanejar'},'from p_ver import obj, nomes, universo, estado\nfrom heapq import heappush, heappop\nfrom p_base import digest')
recipe=fetch('recipes','d25484713caf4b005b4d3e4d54b9ff20ecefd679','src/receitas_v31.py')
# source pinned recipe validation itself, with same digest primitive as the original APRENDIZ.
excerpt(recipe,'recipe_native_verify.py',{'obj','nomes','env','universo','estado','grupos','aprender_acoes','conformidade','distancia'},'from collections import defaultdict\nfrom p_base import digest')
(out/'new_api_server.py').write_bytes(fetch('api','51071f47cd89d3bd071ca2fc0ab748c0c03afdbb','programa/candidato/server.py'))
(out/'source-pins.json').write_text(json.dumps(pins,indent=2));print(json.dumps(pins))
