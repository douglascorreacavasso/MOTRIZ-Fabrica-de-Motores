import sys,json,urllib.request,urllib.error,threading,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent;r=D.parent;sys.path.insert(0,str(r))
from motriz.compilador import CRITERIA_HASH,rank
from motriz.laboratorio import git_blob
from motriz.compilador_cli import setup
f=json.loads((D/"fixtures.json").read_text(encoding="utf-8"));profile=r/"testprofile";(profile/"dados").mkdir(parents=True);(profile/"empty").mkdir()
(profile/"dados"/"config.json").write_text(json.dumps({"laboratorio_isolado":True,"raizes":[],"raizes_publicas":[],"raiz_programas":str(profile/"empty")}))
(profile/"dados"/"motores_conhecidos.json").write_text("[]")
src=r/"receipts";manifest=[]
for c in f["eligibility"]:
    k={"schema":"motriz.knowledge/1","kind":c.get("kind","rule"),"statement":"Registro declarativo de fixture sintética, sem pretensão científica","domain":"universo artificial da fixture","limits":"não aplicar fora deste caso de teste","independent_count":18,"holdout_gain":.12,"split_ok":True,"contradictions":0,"repetitions":0,"reward_hacking":False}
    k.update(c.get("changes",{}))
    if "remove" in c:k.pop(c["remove"])
    data={"gate":True,"checks":{"fixture":True},"scope":"fixture artificial, rótulos de contrato; não é ciência","knowledge":k}
    b=json.dumps(data,sort_keys=True).encode();(src/(c["id"]+".json")).write_bytes(b)
    manifest.append({"id":c["id"],"source":"fixture-sintetica/"+c["id"],"chain_status":c.get("origin","verified"),"dependencies":[c["dependency"]] if "dependency" in c else [],"blob":git_blob(b),"sha256":hashlib.sha256(b).hexdigest()})
training=[{"features":dict(zip(f["features"],v["features"])),"benefit":v["benefit"]} for v in f["training"]]
fab,lab,compiler,s=setup(profile,manifest,src,training);threading.Thread(target=s.serve_forever,daemon=True).start();base=f"http://127.0.0.1:{s.server_port}"
for c in f["eligibility"]:
    if c.get("tamper"):
        p=src/(c["id"]+".json");p.write_bytes(p.read_bytes()+b" ")
def req(path,data=None):
    kw={} if data is None else {"data":json.dumps(data).encode(),"headers":{"Content-Type":"application/json","Origin":base}}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,**kw),timeout=20) as z:return z.status,z.read()
    except urllib.error.HTTPError as e:return e.code,e.read()
def api(n,d=None):
    c,b=req("/api/compilador/"+n,d);return c,json.loads(b)
checks={};cases=[]
try:
    n0=req("/api/motores")[1]
    c,state=api("state");assert c==200
    labstate={x["id"]:x for x in lab.snapshot()["results"]};actual={x["id"]:x for x in state["rows"]}
    for c in f["eligibility"]:
        id=c["id"];a=labstate[id]["gate"] and labstate[id]["byte_valid"];b=actual[id]["state"];cases.append({"id":id,"expected":c["expected"],"A_naive_accept":a,"B":b})
        code,_=api("compile",{"id":id})
        checks["compile_"+id]=(code==200)==(c["expected"]=="eligible")
    checks["all_truth_match"]=all(x["expected"]==x["B"] for x in cases)
    metrics={"A_false_accept":sum(x["A_naive_accept"] and x["expected"]!="eligible" for x in cases),"B_false_accept":sum(x["B"]=="eligible" and x["expected"]!="eligible" for x in cases),"B_positive":sum(x["B"]=="eligible" and x["expected"]=="eligible" for x in cases)}
    c,state=api("propose",{});assert c==200;p=state["proposals"][0]
    w=[p["after"][k] for k in f["features"]];rows=[]
    for x in f["ranking_holdout"]:
        va=rank(dict(zip(f["features"],x["a"])),w);vb=rank(dict(zip(f["features"],x["b"])),w)
        a="a" if x["count"][0]>x["count"][1] else "b"
        b="a" if va>vb else "b" if vb>va else "abstain"
        rows.append({"A":a,"B":b,"truth":x["best"],"scores":[va,vb]})
    metrics.update({"A_rank":sum(x["A"]==x["truth"] for x in rows),"B_rank":sum(x["B"]==x["truth"] for x in rows),"B_rank_losses":sum(x["A"]==x["truth"] and x["B"]!=x["truth"] for x in rows)})
    checks["metrics_gate"]=metrics["B_false_accept"]==0 and metrics["B_positive"]==4 and metrics["B_rank"]>=metrics["A_rank"]+2 and metrics["B_rank_losses"]==0
    checks["criteria_immutable"]=state["criteria_sha256"]==CRITERIA_HASH==p["criteria_sha256"] and state["weights"]==p["before"]
    checks["withdraw"]=api("withdraw",{"id":p["id"]})[1]["proposals"][0]["state"]=="withdrawn"
    checks["arbitrary_training_refused"]=api("propose",{"training":[]})[0]==400
    checks["criteria_mutation_refused"]=api("compile",{"id":"p-rule","min_gain":0})[0]==400
    code,result=req("/api/laboratorio/invalidate",{"id":"p-rule","reason":"fixture de nova contraprova"});checks["derived_suspended"]=code==200 and next(x for x in api("state")[1]["knowledge"] if x["id"]=="p-rule")["state"]=="suspended"
    checks["default_catalog_preserved"]=req("/api/motores")[1]==n0
    checks["activate_refused"]=req("/api/ativar",{"slug":"x","versao":"x"})[0]==403
    for ext in ("html","css","js"):checks["ui_"+ext]=req("/compilador."+ext)[0]==200
    checks["lab_default_available"]=req("/laboratorio.html")[0]==200
    out={"checks":checks,"gate":all(checks.values()),"metrics":metrics,"cases":cases,"ranking":rows,"criteria_sha256":CRITERIA_HASH,"weights_proposed":p["after"],"scope":"artificial labeled contract and review ranking fixtures, native opt-in HTTP, no scientific inference, no reward change or promotion"}
    (D/"receipt.json").write_text(json.dumps(out,indent=2),encoding="utf-8");print(json.dumps(out,indent=2));assert out["gate"]
finally:s.shutdown();s.server_close()
