import json,threading,sys,urllib.request,urllib.error,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent;root=D.parent;sys.path.insert(0,str(root))
from motriz.laboratorio_cli import create
from motriz.laboratorio import Laboratorio
profile=root/"testprofile-pacto-guard"; (profile/"dados").mkdir(parents=True,exist_ok=True)
(profile/"programas-vazio").mkdir(exist_ok=True)
(profile/"dados"/"config.json").write_text(json.dumps({"laboratorio_isolado":True,"raizes":[],"raizes_publicas":[],"raiz_programas":str(profile/"programas-vazio")}))
(profile/"dados"/"motores_conhecidos.json").write_text("[]")
manifest=json.loads((D/"manifest.json").read_text(encoding="utf-8"))
fab,lab,s=create(profile,manifest,root/"receipts");threading.Thread(target=s.serve_forever,daemon=True).start();base=f"http://127.0.0.1:{s.server_port}"
checks={}
def req(path,data=None,origin=True):
    kwargs={} if data is None else {"data":json.dumps(data).encode(),"headers":{"Content-Type":"application/json",**({"Origin":base} if origin else {})}}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,**kwargs)) as r:return r.status,r.read()
    except urllib.error.HTTPError as e:return e.code,e.read()
def api(name,data=None,origin=True):
    c,b=req("/api/laboratorio/"+name,data,origin);return c,json.loads(b)
def freeze(id,deps):
    return {"id":id,"title":"Hipótese sintética de teste","criterion":"erro <= 0.01, sem revisar após holdout","dependencies":deps,"holdout":"a"*64}
try:
    n0=req("/api/motores")[1];active0=fab.b.q("SELECT * FROM motores")
    for x in ("html","css","js"):
        c,b=req("/laboratorio."+x);checks["ui_"+x]=c==200 and len(b)>100
    c,v=api("verify",{});checks["import"]=(c==200 and len(v["results"])>=3)
    ids={r["id"]:r for r in v["results"]};checks["gaia_rejected"]=ids["GAIA-H3"]["state"]=="rejected" and ids["GAIA-H3"]["metrics"]["gain"]==0
    checks["pacto_rejected"]=ids["PACTO-HIST"]["state"]=="rejected"
    checks["l6_not_promoted"]=ids["L6-07"]["state"]=="suspended"
    checks["all_bytes_verified"]=all(x["byte_valid"] for x in ids.values())
    checks["freeze_parent"]=api("freeze",freeze("lab-h1",[]))[0]==200
    checks["freeze_child"]=api("freeze",freeze("lab-h2",["lab-h1"]))[0]==200
    checks["freeze_grandchild"]=api("freeze",freeze("lab-h3",["lab-h2"]))[0]==200
    checks["freeze_immutable"]=api("freeze",freeze("lab-h1",[]))[0]==400
    checks["unknown_deps"]=api("freeze",freeze("lab-missing",["unknown"]))[0]==400
    checks["holdout_plain_refused"]=api("freeze",dict(freeze("lab-leak",[]),holdout="dados reais"))[0]==400
    checks["origin_refused"]=api("invalidate",{"id":"lab-h1","reason":"fake"},False)[0]==403
    c,v=api("invalidate",{"id":"lab-h1","reason":"contraexemplo sintético de teste"});checks["cascade"]=c==200 and all(x in v["invalidations"] for x in ["lab-h1","lab-h2","lab-h3"])
    # Open new registry instance to prove persisted state.
    again=Laboratorio(profile/"laboratorio.sqlite",root/"receipts",manifest).snapshot();checks["persisted"]=again==v
    checks["default_unchanged"]=req("/api/motores")[1]==n0 and fab.b.q("SELECT * FROM motores")==active0
    checks["never_activate"]=not v["activation"]
    checks["native_write_refused"]=req("/api/ativar",{"slug":"test","versao":"test"})[0]==403 and req("/api/config",{})[0]==403
    # On a separate fixture copy tamper locally, never alter source receipts.
    p=profile/"tamper";p.mkdir(exist_ok=True);raw=(root/"receipts"/"GAIA-H3.json").read_bytes();(p/"GAIA-H3.json").write_bytes(raw)
    tmp=Laboratorio(profile/"tamper.sqlite",p,[idsm for idsm in manifest if idsm["id"]=="GAIA-H3"])
    checks["tamper_before"]=len(tmp.verify()["results"])==1
    (p/"GAIA-H3.json").write_bytes(raw+b" ");checks["tamper_after"]=not tmp.snapshot()["results"][0]["byte_valid"]
    receipt={"checks":checks,"gate":all(checks.values()),"imported":[{"id":r["id"],"state":r["state"],"blob":r["blob"],"sha256":r["sha256"]} for r in v["results"]],"scope":"opt-in isolated native MOTRIZ HTTP handler and SQLite, synthetic receipts; no activation; no browser/manual approval"}
    (D/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8");print(json.dumps(receipt,ensure_ascii=True,indent=2))
    assert receipt["gate"]
finally:s.shutdown();s.server_close()
