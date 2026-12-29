"""MOTRIZ R24 generation from pinned, pure catalogue operations.
No catalogue write, no activation, no arbitrary user code.
"""
from contextlib import closing
import ast,hashlib,json,math,pathlib,random,sqlite3,subprocess,sys,secrets,zipfile,threading,re
from statistics import fmean,pstdev
from . import contrato as C
from .criativo import guard,canonical,write,read
CAIN=pathlib.Path(__file__).resolve().parent/"cain_r24_assets"
PINS={"eco":("0.1.0","0b010667df0fe4e2b41e6fc8fec7315f7af16af1206eb94fb4a2237ba37cc2de"),"limiar":("0.1.1","7c53c482d3296a6c5730372b4510e24ce395dea2d48fc47cfa28346981061fc6")}
OPS={"filtrar":("eco","etapa_filtrar"),"suavizar":("eco","etapa_suavizar"),"normalizar":("limiar","etapa_normalizar"),"estatistica":("limiar","etapa_estatistica"),"classificar":("limiar","etapa_classificar")}
def h(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def current(fab):
    # Separate read-only SQLite snapshot; does not consult unrelated files/code.
    p=pathlib.Path(fab.b.caminho).resolve()
    with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON");db.execute("BEGIN")
        rows=db.execute("SELECT slug,versao_ativa,estado FROM motores ORDER BY slug").fetchall()
        versions=db.execute("SELECT slug,versao,contrato FROM versoes ORDER BY slug,versao").fetchall()
    active={s:(v,e) for s,v,e in rows}; sources={};old=[]
    base=pathlib.Path(fab.dir_motores).resolve()
    for s,(v,expected) in PINS.items():
        if active.get(s)!=(v,"ok"):raise ValueError("Pai auditado não está ativo: "+s)
        f=(base/s/v/"motor.py").resolve()
        if not f.is_relative_to(base) or sha(f)!=expected:raise ValueError("Pai auditado foi alterado: "+s)
        text=f.read_text("utf-8-sig");tree=ast.parse(text)
        stages=next(x.value for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="ETAPAS" for t in x.targets))
        old.append([x.id.removeprefix("etapa_") for x in stages.elts if x.id!="etapa_entrada"])
        sources[s]={x.name:ast.get_source_segment(text,x) for x in tree.body if isinstance(x,ast.FunctionDef)}
    known=set()
    for _,_,contract in versions:
        try:
            k=json.loads(contract).get("cain_recipe_sha")
            if isinstance(k,str) and re.fullmatch("[a-f0-9]{64}",k):known.add(k)
        except (ValueError,TypeError):pass
    return dict(motor_count=len(rows),version_count=len(versions),catalog_sha=h([rows,versions]),known_parent_recipes=old),sources,known,set(active)
def check_engine():
    for name,digest in json.loads((CAIN/"MANIFEST.json").read_text("utf8")).items():
        f=(CAIN/name).resolve()
        if not f.is_relative_to(CAIN) or sha(f)!=digest:raise ValueError("CAIN asset integrity")
def bridge(script,payload):
    node,why=C._node()
    if not node:raise ValueError(why)
    try:
        r=subprocess.run([node,"--permission","--allow-fs-read="+str(CAIN),str(CAIN/script)],input=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False),text=True,encoding="utf8",capture_output=True,timeout=15,check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)|getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0))
        return json.loads(r.stdout)
    except subprocess.CalledProcessError as e:
        try:msg=json.loads(e.stdout).get("error","recusado")
        except (TypeError,ValueError):msg="recusado"
        raise ValueError("CAIN recusou: "+str(msg)[:120]) from None
    except (OSError,ValueError,subprocess.SubprocessError):raise ValueError("CAIN não retornou resposta válida") from None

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
 r=bridge("bridge-r24.cjs",json.loads(raw));assert r["ok"] and r["result"]["id"]==q["id"] and 0<=r["result"]["used"]<=q["constraints"]["budget"]
 out=[]
 for alt in r["result"]["alternatives"]:
  state=[0]*5;amap={a["id"]:a for a in actions};assert len(alt["path"])==len(set(alt["path"])) and len(alt["path"])<=5
  for op in alt["path"]:
   act=amap[op];assert all(lo<=state[i]<=hi for i,lo,hi in act["requires"])
   for i,v in act["assign"]:state[i]=v
  assert all(lo<=state[i]<=hi for i,lo,hi in q["context"]["target"])
  assert state==alt["state"] and alt["path"] not in catalog["known_parent_recipes"]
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

class Gerador:
    def __init__(self,creative):
        self.creative=creative; self.fab=creative.fab
        self.root=pathlib.Path(self.fab.dir_dados)/"cain_r24_geracao"
    def state(self):return read(self.root/"state.json",{"records":{},"graph":None,"feedback":{},"cycles":0})
    def neural_update(self,state):
        observations=[]
        for rid,record in state["records"].items():
            if record.get("cycle") is None:continue
            p=self.root/"candidates"/rid;proof=read(p/"proof.json")
            if not proof:raise ValueError("Não localizado recibo técnico CAIN.")
            receipt=proof.pop("receipt")
            if receipt!=record["receipt"] or h(proof)!=receipt or sha(p/"motor.py")!=proof["source_sha"] or sha(p/"motor.json")!=proof["contract_sha"]:
                raise ValueError("Recibo técnico CAIN divergente.")
            if proof.get("cycle")!=record["cycle"]:raise ValueError("Ciclo técnico divergente")
            label=proof.get("validity_label")
            if label not in (0,1):continue # no infrastructure/stale/ambiguous labels
            if label!=int(all(x["pass"] for x in proof["checks"])):raise ValueError("Veredito técnico inconsistente")
            recipe=proof["recipe"];path=recipe["path"];pr=recipe["params"]
            fs="filtrar" in path;sm="suavizar" in path
            x=[int(fs),int(sm),int(sm and path.index("suavizar")>path.index("normalizar")),len(path)/5,
                (pr["desvios_corte"]-1.5) if fs else 0,(pr["janela"]-2)/2 if sm else 0,
                round((pr["limiar"]-.35)/.30,8),int(fs and sm and path.index("filtrar")<path.index("suavizar"))]
            if not all(0<=v<=1 for v in x):raise ValueError("Descritor inválido")
            observations.append({"receipt":receipt,"cycle":record["cycle"],"x":x,"y":label})
        observations.sort(key=lambda e:e["cycle"])
        saved=read(self.root/"neural-cain-r24.json",None)
        out=bridge("motriz-neural.cjs",{"observations":observations,"saved":saved})
        if not isinstance(out.get("snapshot"),dict):raise ValueError("Estado CAIN neural não verificado")
        write(self.root/"neural-cain-r24.json",out.pop("snapshot"))
        return out
    def generate(self,d):
        return self.creative._guarded(lambda:self._generate(d))
    def _generate(self,d):
        if not isinstance(d,dict) or set(d)!={"mode","seed","confirmed"} or d["confirmed"] is not True or d["mode"] not in ("aleatorio","ruido","robusto") or (d["seed"] is not None and (type(d["seed"]) is not int or not 0<=d["seed"]<=2**31-1)):
            raise ValueError("Modo/confirmacao tipada obrigatória.")
        resources=guard();check_engine();state=self.state()
        cat,src,known,slugs=current(self.fab);cycle=state.get("cycles",0)+1;seed=d["seed"] if d["seed"] is not None else secrets.randbelow(2**31)
        candidates=plan(seed,d["mode"],cat)
        if state["graph"]:
            ranked=bridge("motriz-graph.cjs",{"mode":"rank","origin":"preference","graph":state["graph"]})["rank"]
            order={x["acao"]:i for i,x in enumerate(ranked) if x["acertos"]>0}
            candidates.sort(key=lambda x:order.get(">".join(x["path"]),len(ranked)))
        results=[];rejected=0
        for recipe in candidates:
            rid=recipe["recipe_sha"];slug="cain-r24-"+rid
            if rid in known or rid in state["records"] or slug in slugs or (self.root/"candidates"/rid).exists():rejected+=1;continue
            p=self.root/"candidates"/rid;p.mkdir(parents=True,exist_ok=False)
            code=make_executor(recipe,src)
            source=p/"motor.py";source.write_text(code,encoding="utf8")
            contract={"nome":slug,"versao":"0.1.0","categoria":"CAIN series","descricao":"Composição de operações puras verificadas, sem promoção","origem":"cain_r24_candidata","entradas":[{"nome":"valores","tipo":"lista_numeros"}],"saidas":[{"nome":"resultado","tipo":"objeto"}],"parametros":[],"cain_recipe_sha":rid,"pais":[{"slug":s,"versao":v,"sha256":digest} for s,(v,digest) in PINS.items()]}
            if C.validar(contract):raise ValueError("Contrato nativo inválido")
            C.gravar(str(p),contract)
            # Independent oracle tests same genuine native executor, all fixtures synthetic.
            rng=random.Random(5019+seed%997)
            cases=[[0]*10,[3],[0,1,2,100,3,5],[-3,-2,-1,-5,0]]+[[rng.uniform(-12,15) for _ in range(rng.randint(5,40))] for _ in range(4)]
            bad=[None,[],[True],["bad"],[float("inf")]] # nonfinite JSON is not serialized for native batch; handled separately by invalid typed input
            bad=bad[:-1]
            batch=[{"entrada":{"valores":v},"parametros":{}} for v in cases+bad]
            raw=C.rodar(str(p),batch,limite_s=20);checks=[]
            outputs=raw.get("resultados",[])
            for k,v in enumerate(cases+bad):
                row=outputs[k] if k<len(outputs) else {}
                passed=bool(row.get("ok") and ("erro" in row.get("saida",{}) if k>=len(cases) else equal(row.get("saida"),oracle(v,recipe["path"],recipe["params"]))))
                checks.append({"case":k,"pass":passed,"kind":"negative" if k>=len(cases) else "oracle"})
            passed=all(x["pass"] for x in checks)
            # Re-read only metadata, never change host; refuse if catalogue changed mid-proof.
            now=current(self.fab)[0]
            passed=passed and now==cat
            # Validity labels only for fully observed independent evaluator outcomes
            # in unchanged catalogue; never invent negatives from abstention/timeouts.
            label=int(passed) if now==cat and len(outputs)==len(batch) and all(row.get("ok") for row in outputs) else None
            proof={"recipe":recipe,"parent_pins":PINS,"catalog":cat,"source_sha":sha(source),"contract_sha":sha(p/"motor.json"),"checks":checks,"passed":passed,"status":"candidate","no_activation":True,"scope":"pure numeric series only","validity_label":label,"cycle":cycle}
            receipt=h(proof);proof["receipt"]=receipt
            write(p/"proof.json",proof)
            record={"recipe_sha":rid,"receipt":receipt,"path":recipe["path"],"params":recipe["params"],"status":"approved_fixture" if passed else "rejected_fixture","mode":d["mode"],"cycle":cycle,"passed_checks":sum(x["pass"] for x in checks),"checks":len(checks)}
            # Genuine CAIN graph, separate from old CAIN and MOTRIZ native.
            g=bridge("motriz-graph.cjs",{"mode":"feedback","origin":"technical","signature":">".join(recipe["path"]),"receipt":receipt,"ok":passed,"graph":state["graph"]})
            if not isinstance(g.get("graph"),str):raise ValueError("CAIN graph receipt refused")
            if passed:
                with zipfile.ZipFile(p/(rid+".motor"),"x",zipfile.ZIP_DEFLATED) as pkg:
                    for name in ("motor.py","motor.json","proof.json"):pkg.write(p/name,name)
            state["graph"]=g["graph"];state["records"][rid]=record;state["cycles"]=cycle;write(self.root/"state.json",state)
            results.append(record)
        neural={"status":"cold_start","count":0,"score_use":"disabled"}
        if state["records"]:
            try:neural=self.neural_update(state)
            except (ValueError,OSError,KeyError,TypeError) as ex:neural={"status":"abstain_integrity","score_use":"disabled","note":str(ex)[:140]}
        return {"status":"ready" if results else "abstain","neural":neural,"mode":d["mode"],"seed":seed,"results":results,"duplicates_skipped":rejected,"catalog":cat,"resource":resources,"no_activation":True}
    def feedback(self,d):
        def work():
            if not isinstance(d,dict) or set(d)!={"recipe_sha","rating"} or d["rating"] not in ("useful","not_useful"):raise ValueError("Feedback inválido")
            state=self.state();rid=d["recipe_sha"];r=state["records"].get(rid)
            if not r or r["status"]!="approved_fixture" or rid in state["feedback"]:raise ValueError("Recibo ausente ou feedback duplicado")
            g=bridge("motriz-graph.cjs",{"mode":"feedback","origin":"preference","signature":">".join(r["path"]),"receipt":h([r["receipt"],d["rating"]]),"ok":d["rating"]=="useful","graph":state["graph"]})
            if not isinstance(g.get("graph"),str):raise ValueError("Feedback CAIN recusado")
            state["graph"]=g["graph"];state["feedback"][rid]=d["rating"];write(self.root/"state.json",state)
            return {"ok":True,"no_activation":True}
        return self.creative._guarded(work)
    def package(self,rid):
        if not re.fullmatch("[a-f0-9]{64}",rid):raise ValueError("ID inválido")
        state=self.state();r=state["records"].get(rid)
        if not r or r["status"]!="approved_fixture":raise ValueError("Candidato não aprovado")
        p=self.root/"candidates"/rid;proof=read(p/"proof.json")
        if not proof["passed"] or sha(p/"motor.py")!=proof["source_sha"] or sha(p/"motor.json")!=proof["contract_sha"]:raise ValueError("Integridade recusada")
        stored=proof.pop("receipt")
        if stored!=r["receipt"] or h(proof)!=stored:raise ValueError("Recibo alterado")
        z=p/(rid+".motor")
        with zipfile.ZipFile(z) as f:
            if set(f.namelist())!={"motor.py","motor.json","proof.json"} or any(f.read(n)!=(p/n).read_bytes() for n in f.namelist()):raise ValueError("Pacote divergente")
        return z




