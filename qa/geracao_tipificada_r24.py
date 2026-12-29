"""MOTRIZ CAIN R24 - bancada isolada de síntese de motores de séries.
Somente operações numéricas puras de pais auditados; nenhum código arbitrário."""
import ast, hashlib, json, math, pathlib, random, sqlite3, subprocess, sys
from statistics import fmean, pstdev
ROOT=CAT=CAIN=None
PINS={"eco":("0.1.0","0b010667df0fe4e2b41e6fc8fec7315f7af16af1206eb94fb4a2237ba37cc2de"),"limiar":("0.1.1","7c53c482d3296a6c5730372b4510e24ce395dea2d48fc47cfa28346981061fc6")}
OPS={"filtrar":("eco","etapa_filtrar"),"suavizar":("eco","etapa_suavizar"),"normalizar":("limiar","etapa_normalizar"),"estatistica":("limiar","etapa_estatistica"),"classificar":("limiar","etapa_classificar")}
def h(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load_catalog():
 p=CAT/"dados/motriz.db"
 wal=p.with_name(p.name+"-wal")
 if wal.exists() and wal.stat().st_size: raise ValueError("catalogo ativo com WAL; aguarde ou forneca copia consistente")
 with sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True) as c:
  rows=c.execute("SELECT slug,versao_ativa,estado FROM motores ORDER BY slug").fetchall()
  versions=c.execute("SELECT slug,versao,contrato FROM versoes ORDER BY slug,versao").fetchall()
  active=dict((s,(v,e)) for s,v,e in rows)
  sources={}; old=[]
  for s,(v,digest) in PINS.items():
   assert active[s]==(v,"ok")
   f=CAT/"motores"/s/v/"motor.py"
   assert sha(f)==digest
   tree=ast.parse(f.read_text(encoding="utf-8-sig"))
   stages=next(x.value for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="ETAPAS" for t in x.targets))
   old.append([x.id.removeprefix("etapa_") for x in stages.elts if x.id!="etapa_entrada"])
   sources[s]={x.name:ast.get_source_segment(f.read_text(encoding="utf-8-sig"),x) for x in tree.body if isinstance(x,ast.FunctionDef)}
  return {"motor_count":len(rows),"version_count":len(versions),"catalog_sha":h([rows,versions]),"known_parent_recipes":old},sources
def plan(seed,directed,catalog):
 # Estado explícito: aplicação de cada etapa. Parâmetros e ordem escolhidos
 # por sorteio reprodutível / busca CAIN, não uma lista de receitas prontas.
 names=list(OPS);rng=random.Random(seed); order=names.copy();rng.shuffle(order)
 constraints={"filtrar":[[0,0,0],[2,0,0],[3,0,0]],"suavizar":[[1,0,0],[3,0,0]],"normalizar":[[2,0,0],[3,0,0]],"estatistica":[[3,0,0],[2,1,1]],"classificar":[[4,0,0],[3,1,1],[2,1,1]]}
 goal=[(2,1),(3,1),(4,1)]
 if directed=="ruido":goal.append((1,1))
 elif directed=="robusto":goal.append((0,1))
 elif directed=="aleatorio":goal.append((rng.choice([0,1]),1))
 else:raise ValueError("escopo")
 # Todas as receitas novas têm transformação adicional antes da classificação.
 actions=[{"id":n,"role":n,"requires":constraints[n],"delta":[],"assign":[[names.index(n),1]]} for n in order]
 q={"version":3,"id":f"motriz-{seed}","goal":"plan","context":{"domain":"series","initial":[0]*5,"limits":[1]*5,"target":[[i,v,v] for i,v in goal],"actions":actions,"horizon":5},"constraints":{"budget":1200,"alternatives":3}}
 raw=json.dumps({"action":"request","request":q,"memory":{}},separators=(",",":"))
 run=subprocess.run(["node","--permission","--allow-fs-read="+str(CAIN),str(CAIN/"bridge-r24.cjs")],input=raw,text=True,capture_output=True,timeout=15,check=True)
 r=json.loads(run.stdout);assert r["ok"]
 out=[]
 for alt in r["result"]["alternatives"]:
  state=[0]*5;amap={a["id"]:a for a in actions}
  for op in alt["path"]:
   act=amap[op];assert all(lo<=state[i]<=hi for i,lo,hi in act["requires"])
   for i,v in act["assign"]:state[i]=v
  assert all(lo<=state[i]<=hi for i,lo,hi in q["context"]["target"])
  assert alt["path"] not in catalog["known_parent_recipes"]
  params={"desvios_corte":rng.choice([1.5,2.0,2.5]),"janela":rng.choice([2,3,4]),"limiar":rng.choice([.35,.5,.65])}
  receipt={"path":alt["path"],"params":params,"request_sha":h(q),"state":state,"route":r["result"].get("route"),"used":r["result"]["used"]}
  receipt["recipe_sha"]=h({"path":receipt["path"],"params":params})
  out.append(receipt)
 return out
def make_executor(recipe,source):
 # Arquivo Python gerado somente de funções de pais pinados.
 path=recipe["path"]
 assert len(path)==len(set(path)) and all(n in OPS for n in path)
 selected=[]
 for n in path:
  parent,fn=OPS[n]; selected.append(source[parent][fn])
 pre="\n\n".join(selected)
 stages=",".join(OPS[n][1] for n in path)
 return pre+f"\n\nETAPAS=[{stages}]\nPADRAO={recipe['params']!r}\n"+'''
def executar(entrada,parametros=None):
    import math
    v=entrada.get("valores") if isinstance(entrada,dict) else None
    if not isinstance(v,list) or not 1<=len(v)<=10000 or not all(type(x) in (int,float) and math.isfinite(x) and abs(x)<=1e12 for x in v):
        return {"erro":"serie invalida"}
    if parametros:
        return {"erro":"parametros fixados na receita"}
    e={"valores":[float(x) for x in v],"resultado":{}}
    for f in ETAPAS: e=f(e,dict(PADRAO))
    return {"resultado":e["resultado"]}
'''
def oracle(v,path,p):
 v=list(map(float,v));out={}
 for n in path:
  if n=="filtrar" and len(v)>2:
   m=fmean(v);sd=pstdev(v) or 1;v=[x for x in v if abs(x-m)<=p["desvios_corte"]*sd] or v
  elif n=="suavizar":
   k=p["janela"];v=[fmean(v[max(0,i-k+1):i+1]) for i in range(len(v))]
  elif n=="normalizar":
   a,b=min(v),max(v);v=[(x-a)/(b-a) if b>a else 0.0 for x in v]
  elif n=="estatistica":
   out.update(media=round(fmean(v),6),minimo=min(v),maximo=max(v),desvio=round(pstdev(v),6),n=len(v))
  elif n=="classificar":
   out.update(classe="alto" if out["media"]>=p["limiar"] else "baixo",classes=["alto" if x>=p["limiar"] else "baixo" for x in v])
 return {"resultado":out}
def equal(a,b):
 if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
 if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
 if type(a) in (int,float) and type(b) in (int,float):return math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-8)
 return a==b
def main():
 global CAT,CAIN,ROOT
 import argparse
 a=argparse.ArgumentParser();a.add_argument("--catalog",type=pathlib.Path,required=True);a.add_argument("--cain",type=pathlib.Path,required=True);a.add_argument("--output",type=pathlib.Path,required=True);opts=a.parse_args()
 CAT,CAIN,ROOT=opts.catalog.resolve(),opts.cain.resolve(),opts.output.resolve()
 if ROOT.exists() or ROOT.is_relative_to(CAT) or ROOT.is_relative_to(CAIN): raise ValueError("saida deve ser nova e isolada")
 manifest=json.loads((CAIN/"MANIFEST.json").read_text(encoding="utf-8"))
 for name,digest in manifest.items():
  item=(CAIN/name).resolve();assert item.is_relative_to(CAIN) and sha(item)==digest
 ROOT.mkdir(parents=True,exist_ok=False)
 cat,src=load_catalog()
 recipes={}
 for seed,target in [(4381,"ruido"),(7853,"robusto"),(9241,"aleatorio")]:
  for rec in plan(seed,target,cat):recipes.setdefault(rec["recipe_sha"],rec)
 assert len(recipes)>=3
 checked=0;rng=random.Random(5019)
 heldout=[[0]*10,[3],[0,1,2,100,3,5],[-3,-2,-1,-5,0]]+[[rng.uniform(-12,15) for _ in range(rng.randint(5,40))] for _ in range(12)]
 for k,rec in recipes.items():
  code=make_executor(rec,src);scope={};exec(compile(code,"verified-generated-recipe","exec"),scope)
  fn=scope["executar"]
  for case in heldout:
   assert equal(fn({"valores":case}),oracle(case,rec["path"],rec["params"])),(rec,case)
   checked+=1
  for bad in [None,[],[True],[float('inf')],["bad"]]:
   assert "erro" in fn({"valores":bad});checked+=1
  target=ROOT/"candidates"/k
  target.mkdir(parents=True,exist_ok=False)
  (target/"motor.py").write_text(code,encoding="utf-8")
  (target/"receipt.json").write_text(json.dumps(rec,indent=2),encoding="utf-8")
  rec["source_sha"]=sha(target/"motor.py")
 proof={"status":"PASS_ISOLATED_CANDIDATE_NOT_INSTALLED","catalog":cat,"recipes":list(recipes.values()),"unique_recipes":len(recipes),"independent_checks":checked,"known_parent_only_novelty":True,"global_catalog_semantic_novelty_not_proven":True,"host_unchanged":load_catalog()[0]==cat,"no_automatic_activation":True}
 (ROOT/"PROOF.json").write_text(json.dumps(proof,indent=2),encoding="utf-8")
 print(json.dumps({k:proof[k] for k in ("status","unique_recipes","independent_checks","host_unchanged")}))
if __name__=="__main__":main()
