"""MOTRIZ R24 integration source QA. No real installation or profile.
Runtime guard remains unchanged. Test mocks only measurement to prove the
refusal and then controlled candidate logic on CI runner, not production.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from contextlib import closing
import shutil,json,sys,hashlib,zipfile
from io import BytesIO
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from motriz.servidor import subir
from motriz.geracao_r24 import current
from motriz import banco
def run():
    with TemporaryDirectory(prefix="motriz-r24-qa-") as t:
        temp=Path(t);p=temp/"perfil";(p/"dados").mkdir(parents=True);(temp/"programas").mkdir()
        for n in ("base_aprendida.json","motores_conhecidos.json","icones_motores.json"):
            shutil.copy2(ROOT/"dados"/n,p/"dados"/n)
        for sl,ver in (("eco","0.1.0"),("limiar","0.1.1"),("prisma","0.1.0")):
            a=p/"motores"/sl/ver;a.mkdir(parents=True)
            for n in ("motor.json","motor.py"):shutil.copy2(ROOT/"motores"/sl/ver/n,a)
        server,base,fab=subir(str(p),0,str(temp/"programas"));base=f"http://127.0.0.1:{server.server_port}"
        def pins():return {t:hashlib.sha256(json.dumps(fab.b.q("SELECT * FROM "+t+" ORDER BY rowid"),sort_keys=True,default=str).encode()).hexdigest() for t in ("motores","versoes","nos","arestas","provas","treinos","consumo","programas","retorno","diario")}
        before=pins()
        gates=[]
        def ck(name,v):assert v,name;gates.append(name)
        st=json.load(urlopen(base+"/api/cain/status"));token=st["token"];cat=current(fab)[0]
        def post(path,data,valid=True):
            try:
                with urlopen(Request(base+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json","Origin":base,"X-CAIN-CSRF":token if valid else "bad"}),timeout=75) as f:return f.status,json.load(f)
            except HTTPError as e:return e.code,json.load(e)
        q={"mode":"aleatorio","seed":9241,"confirmed":True}
        all_records=[]
        try:
            ck("catalog metadata real fixture",cat["motor_count"]>300 and cat["version_count"]>300)
            ck("token refused",post("/api/cain/gerar-r24",q,False)[0]==403)
            ck("confirmation necessary",post("/api/cain/gerar-r24",{**q,"confirmed":False})[0]==400)
            ck("illegal mode refused",post("/api/cain/gerar-r24",{**q,"mode":"external-code"})[0]==400)
            # Resource refusal tested on API; no existence of generation root.
            with patch("motriz.geracao_r24.guard",side_effect=ValueError("aguardando recursos fixture")):
                ck("resource guard refusal",post("/api/cain/gerar-r24",q)[0]==400 and not (p/"dados"/"cain_r24_geracao").exists())
            # Test only: real planner and native executor run with synthetic resource measurement on CI runner.
            with patch("motriz.geracao_r24.guard",return_value={"ram_gib":16,"cpu_pct":10,"fixture":True}):
                for mode,seed in (("ruido",4381),("robusto",7853)):
                    status,o=post("/api/cain/gerar-r24",{"mode":mode,"seed":seed,"confirmed":True})
                    ck("actual engine candidate "+mode,status==200 and o["status"]=="ready" and all(x["status"]=="approved_fixture" and x["checks"]==x["passed_checks"]==12 for x in o["results"]))
                    all_records.extend(o["results"]);print("NEURAL:",mode,o.get("neural"),flush=True)
                with sync_playwright() as pw:
                    b=pw.chromium.launch(channel="msedge",headless=True);page=b.new_page(viewport={"width":1400,"height":900});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base) else route.abort())
                    page.goto(base+"/");page.locator('[data-k="cain_sugestao"]').click()
                    page.locator("#r24-mode").select_option("aleatorio");page.locator("#r24-seed").fill("9241")
                    with page.expect_response(lambda r:r.url.endswith("/api/cain/gerar-r24"),timeout=90000) as rr:
                        page.locator("#r24-generate").click()
                    r=rr.value.json();ck("real UI random mode",r["status"]=="ready" and all(x["status"]=="approved_fixture" for x in r["results"]))
                    all_records.extend(r["results"]);print("NEURAL random:",r.get("neural"),flush=True);expect(page.locator("#r24-results [data-r24-use]").first).to_be_visible()
                    rid=r["results"][0]["recipe_sha"]
                    with page.expect_response(lambda r:r.url.endswith("/api/cain/feedback-r24"),timeout=30000) as fr:
                        page.locator("#r24-results [data-r24-use]").first.click()
                    ck("feedback real UI",fr.value.json()["ok"])
                    page.screenshot(path=str(ROOT/"QA-R24-GENERATION.png"),full_page=True);ck("no UI errors",not errors);b.close()
                ck("native recipe dedup",post("/api/cain/gerar-r24",q)[1]["status"]=="abstain")
                ck("duplicate feedback refused",post("/api/cain/feedback-r24",{"recipe_sha":rid,"rating":"useful"})[0]==400)
            # Package verified, readonly native host proof.
            for rec in all_records:
                raw=urlopen(base+"/api/cain/geracao-pacote?id="+rec["recipe_sha"]).read()
                with zipfile.ZipFile(BytesIO(raw)) as f:
                    assert set(f.namelist())=={"motor.py","motor.json","proof.json"} and json.loads(f.read("proof.json"))["passed"]
            ck("candidate motor downloads",len(all_records)>=3)
            ck("all recipes distinct",len({r["recipe_sha"] for r in all_records})==len(all_records))
            ck("native catalogue graph proofs preserved",pins()==before)
            state=json.loads((p/"dados"/"cain_r24_geracao"/"state.json").read_text("utf8"))
            g=json.loads(state["graph"]);ck("native CAIN separate graph",g["projeto"]=="cain24-motriz-series" and len(g["eventos"])==len(all_records)+1)
            ck("persistent feedback",state["feedback"][rid]=="useful")
            neural=json.loads((p/"dados"/"cain_r24_geracao"/"neural-cain-r24.json").read_text("utf8"))
            print("NEURAL persisted",len(neural["receipts"]),[x["cycle"] for x in neural["state"]["functionalReplay"]],[x["y"] for x in neural["state"]["functionalReplay"]],len(all_records),flush=True)
            ck("real CAIN MLP cold-start, six honest validity labels",len(neural["receipts"])==len(all_records) and neural["state"]["functionalGuard"] is None and all(x["y"]==1 for x in neural["state"]["functionalReplay"]))
            ck("separate cycle data",len(set(x["cycle"] for x in neural["state"]["functionalReplay"]))==3)
            proof={"status":"PASS","tested":len(gates),"gates":gates,"candidate_count":len(all_records),"checks":sum(r["checks"] for r in all_records),"catalog":cat,"resource_measurement_mocked_in_CI":True,"runtime_guard_preserved":True,"no_install":True}
            (ROOT/"PROOF-INTEGRATION-R24.json").write_text(json.dumps(proof,indent=2),"utf8");print(json.dumps(proof))
        finally:server.shutdown();server.server_close();fab.b.con.close()
if __name__=="__main__":run()


