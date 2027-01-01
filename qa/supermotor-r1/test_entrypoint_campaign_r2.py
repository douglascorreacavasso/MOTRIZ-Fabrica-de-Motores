"""Run actual frozen app in disposable hosted profile, interact with native web UI through Edge.
No user's DB, hardware, live app or install operation; central installer workflow separately tests setup."""
import argparse,collections,json,os,pathlib,shutil,socket,sqlite3,subprocess,sys,tempfile,time,urllib.request,urllib.error
from contextlib import closing
ROOT=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from motriz.servico import Fabrica
from playwright.sync_api import sync_playwright
def snap(db):
 with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as c:
  return {t:collections.Counter(tuple(x) for x in c.execute('select * from "'+t+'"')) for t, in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--payload",type=pathlib.Path,required=True);ap.add_argument("--out",type=pathlib.Path,required=True);a=ap.parse_args();result={"scope":"actual frozen entrypoint, disposable upgrade-state and browser; no live installation","approved":False}
 try:
  with tempfile.TemporaryDirectory(prefix="motriz-supermotor-entrypoint-") as td:
   root=pathlib.Path(td);profile=root/"profile";shutil.copytree(a.payload.resolve(),profile)
   assert (profile/"MOTRIZ.exe").is_file()
   # Existing non-empty catalogue from prior native source, then new package on top.
   prior=root/"prior";(prior/"dados").mkdir(parents=True)
   import hashlib
   for n in ("base_aprendida.json","motores_conhecidos.json","icones_motores.json"):
    shutil.copy2(profile/"dados"/n,prior/"dados"/n)
   seed_sha=hashlib.sha256((profile/"dados/base_aprendida.json").read_bytes()).hexdigest()
   assert seed_sha==hashlib.sha256((ROOT/"dados/base_aprendida.json").read_bytes()).hexdigest()
   (prior/"dados/config.json").write_text('{"motores_embarcados_autorizados":[]}')
   old=Fabrica(str(prior));old.b.con.close()
   old_db=prior/"dados/motriz.db";before=snap(old_db)
   with closing(sqlite3.connect(old_db.as_uri()+"?mode=ro",uri=True)) as db:
    player_before=db.execute("select slug,estado,versao_ativa from motores where slug like 'player-textura-%' or slug like 'player-complexidade-%' or slug like 'player-historia-%' order by slug").fetchall()
    assert len(player_before)==30 and all(x[2]=="1.0.0" for x in player_before),player_before
   shutil.copy2(old_db,profile/"dados/motriz.db")
   sentinel=root/"numpy-runtime";sentinel.mkdir();(sentinel/"motor.py").write_text("import numpy as np\nimport numpy._core._exceptions\ndef executar(e,p):\n return {'numpy':np.__version__,'dot':float(np.array([1,2,3])@np.array([1,2,3]))}\n",encoding="utf8")
   rr=subprocess.run([str(profile/"MOTRIZ.exe"),"--motriz-executor",str(sentinel)],input=json.dumps({"lote":[{"entrada":{},"parametros":{}}]}).encode(),capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
   rrj=json.loads(rr.stdout.decode("utf8"));assert rrj["resultados"][0]["saida"]=={"numpy":"2.2.6","dot":14.0},rrj
   assert len(list(profile.glob("numpy-*.dist-info")))==1
   result["numpy_runtime"]="2.2.6 frozen sentinel";result["player_seed_sha256"]=seed_sha
   queue=profile/"dados/fila_experiencias";queue.mkdir(exist_ok=True)
   fixture={"sha256":"a"*64,"receipt_sha256":"b"*64,"kind":"metadata","label":"entrypoint-fixture","category":"test","origin":"proprio","authorized":True,"protected":False,"priority":100,"source_status":"extracted"}
   (queue/"inbox.json").write_text(json.dumps({"schema":"motriz-experience-inbox/1","records":[fixture]}),encoding="utf8")
   with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
   log=profile/"qa-entrypoint.log"
   with log.open("wb") as lh:
    proc=subprocess.Popen([str(profile/"MOTRIZ.exe"),"--so-servidor","--porta",str(port)],cwd=profile,stdout=lh,stderr=lh,creationflags=subprocess.CREATE_NO_WINDOW)
    base=f"http://127.0.0.1:{port}"
    try:
     until=time.monotonic()+90
     while time.monotonic()<until:
      try:
       with urllib.request.urlopen(base+"/api/supermotor/status",timeout=3) as resp:status=json.load(resp);break
      except Exception:
       if proc.poll() is not None:raise RuntimeError("entrypoint exited")
       time.sleep(1)
     else:raise RuntimeError("entrypoint did not serve status")
     assert len(status["stages"])==3 and all(x["bundle_verified"] for x in status["stages"]),status
     cap=json.loads((profile/"dados/fila_experiencias/runtime-capability.json").read_text("utf8"));assert cap["candidate"]=="r4" and cap["contract_review_enabled"] is False and json.load(urllib.request.urlopen(base+"/api/supermotor/processor/status",timeout=5))["contract_review_enabled"] is False and cap["campaign_schema"]=="motriz-campaign/1" and cap["schema"]=="motriz-supermotor-processor/1" and cap["port"]==port and cap["processor_available"] and "token" not in cap
     with sync_playwright() as p:
      browser=p.chromium.launch(channel="msedge",headless=True)
      page=browser.new_page();page.goto(base,wait_until="networkidle",timeout=60000)
      page.locator('[data-k="supermotor_serial"]').click(timeout=30000);page.locator("#serial-input").wait_for(timeout=20000)
      page.locator("#serial-inbox").click();page.get_by_text("entrypoint-fixture",exact=True).wait_for(timeout=20000)
      page.locator("#serial-p0").click();page.get_by_text("selecionado: 1",exact=True).wait_for(timeout=20000)
      result["ui_inbox_and_p0"]=True
      page.locator("#processor-mode").select_option("triagem");page.locator("#processor-start").click()
      page.wait_for_function("document.querySelector('#processor-status').textContent.includes('completed') || document.querySelector('#processor-status').textContent.includes('waiting_resources')",timeout=45000)
      pstate=json.load(urllib.request.urlopen(base+"/api/supermotor/processor/status",timeout=5))["processor"]["state"]
      if pstate=="waiting_resources":
       page.locator("#processor-pause").click();page.wait_for_function("document.querySelector('#processor-status').textContent.includes('paused')",timeout=20000)
      result["ui_processor_start_pause"]=pstate
      # Separate new metadata, authorise one campaign via the UI and start from the BIM API.
      fixture2=dict(fixture,sha256="c"*64,receipt_sha256="d"*64,label="campaign-fixture")
      (queue/"inbox.json").write_text(json.dumps({"schema":"motriz-experience-inbox/1","records":[fixture,fixture2]}),encoding="utf8")
      page.locator("#serial-inbox").click();page.get_by_text("campaign-fixture",exact=True).wait_for(timeout=20000)
      page.locator("#processor-bim").check();page.locator("#campaign-mode").select_option("triagem");page.locator("#campaign-max").fill("1")
      page.once("dialog",lambda dialog:dialog.accept());page.locator("#campaign-authorize").click()
      page.wait_for_function("document.querySelector('#campaign-status').textContent.includes('ready')",timeout=20000)
      st=json.load(urllib.request.urlopen(base+"/api/supermotor/processor/status",timeout=5));assert st["campaign"]["pending"] and st["bim_authorized"]
      req=urllib.request.Request(base+"/api/supermotor/processor/start",data=json.dumps({"source":"bim","mode":"triagem","batch_size":1,"confirmed":True}).encode(),headers={"Content-Type":"application/json","Origin":base,"X-CAIN-CSRF":st["token"]},method="POST")
      urllib.request.urlopen(req,timeout=10).close()
      deadline=time.monotonic()+45
      while time.monotonic()<deadline:
       st=json.load(urllib.request.urlopen(base+"/api/supermotor/processor/status",timeout=5))
       if st["processor"]["state"] in ("completed","waiting_resources","held","error"):break
       time.sleep(.25)
      else:raise AssertionError("campaign did not reach terminal or resource gate")
      if st["processor"]["state"]=="waiting_resources":
       page.locator("#processor-pause").click();page.wait_for_function("document.querySelector('#processor-status').textContent.includes('paused')",timeout=20000)
      st=json.load(urllib.request.urlopen(base+"/api/supermotor/processor/status",timeout=5));assert not st["campaign"]["pending"] and st["campaign"]["remaining"]==0
      assert st["processor"]["state"] in ("completed","paused") and st["campaign"]["status"] in ("completed","held"),st
      if st["processor"]["state"]=="completed":assert st["processor"]["completed"][0]["result"]=={"state":"hold","motor_created":False}
      retry=urllib.request.Request(base+"/api/supermotor/processor/start",data=json.dumps({"source":"bim","mode":"triagem","batch_size":1,"confirmed":True}).encode(),headers={"Content-Type":"application/json","Origin":base,"X-CAIN-CSRF":st["token"]},method="POST")
      try:
       urllib.request.urlopen(retry,timeout=5).close();raise AssertionError("budget exhaustion bypass")
      except urllib.error.HTTPError as e:assert e.code in (400,403,409),e.code
      result["campaign_ui_and_api"]=st["campaign"]["status"]
      page.locator("#serial-prepare").click()
      page.wait_for_function("document.querySelector('#serial-state') && !document.querySelector('#serial-prepare').disabled",timeout=180000)
      status_text=page.locator("#serial-state").inner_text()
      if "Candidato salvo" in status_text:
       page.locator("#serial-run").click();page.wait_for_function("document.querySelector('#serial-result').textContent.includes('abstencao')",timeout=40000)
       result["ui_prepare_analyze"]="candidate_saved_and_abstention"
      elif "aguardando recursos" in status_text:
       result["ui_prepare_analyze"]="held_by_resource_guard; native isolated proof separate"
      else:raise AssertionError("unexpected preparation result: "+status_text)
      browser.close()
     after=snap(profile/"dados/motriz.db");missing={t:sum((v-after.get(t,collections.Counter())).values()) for t,v in before.items()};assert not any(missing.values()),missing
     with closing(sqlite3.connect((profile/"dados/motriz.db").as_uri()+"?mode=ro",uri=True)) as db:
      assert db.execute("select count(*) from motores where slug='supermotor-proveniencia-serial' and versao_ativa is not null").fetchone()[0]==0
      assert db.execute("pragma quick_check").fetchone()[0]=="ok"
      player_after=db.execute("select slug,estado,versao_ativa from motores where slug like 'player-textura-%' or slug like 'player-complexidade-%' or slug like 'player-historia-%' order by slug").fetchall()
      assert player_after==player_before
     assert hashlib.sha256((profile/"dados/base_aprendida.json").read_bytes()).hexdigest()==seed_sha
     result["player_active_preserved"]=30
     result.update({"entrypoint_alive":True,"bundle_verified":True,"baseline_rows_preserved":True,"missing_rows":missing,"activation_added":0,"approved":True});print(json.dumps(result,ensure_ascii=True),flush=True)
    finally:
     if proc.poll() is None:
      proc.terminate()
      proc.wait(timeout=15)
 finally:a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
if __name__=="__main__":main()
