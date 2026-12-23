import pathlib,sys,os,json,hashlib
from playwright.sync_api import sync_playwright,expect
from controller import Workshop,FIXTURE_ID,OP,canonical,sha
R=pathlib.Path(__file__).resolve().parent
BASE=R.parent.parent.parent # existing L7-03 workspace
stage=pathlib.Path(os.environ.get("L703_STAGE",str(BASE/"proof-r2-ui"))).resolve()
source=pathlib.Path(os.environ.get("L703_SOURCE",str(BASE/"source"))).resolve()
provenance=pathlib.Path(os.environ.get("L703_PINS",str(BASE/"provenance.json")))
w=Workshop(stage,source,provenance);url=w.web()
checks=[]
def ck(name,val):
    assert val,name
    checks.append(name)
def state():return w.state()
def api_negative():
    b={"fixture":FIXTURE_ID,"fixture_scope":True,"missing_sync":True,"conflict":False,"block_edit":False}
    ck("New API contract served",w.api_req("/openapi.json")[0]==200)
    ck("missing Bearer denied",w.api_req("/api/capabilities",authorized=False)[0]==401)
    ck("non-allowlisted system operation denied",w.api_req("/api/jobs",{"operation":"system.command","input":{}})[0]==404)
    ck("external path field rejected",w.job({**b,"path":"outside"})[0]==422)
    for key,change,decision in [("outside scope",{"fixture_scope":False},"proibido"),("contradictory evidence",{"conflict":True},"adiado"),("mandatory change blocked",{"block_edit":True},"abster")]:
        s,j=w.job({**b,**change});ck(key+" abstention",s==200 and j["result"]["decision"]==decision and not j["result"]["steps"])
    s,j=w.job({**b,"missing_sync":False})
    ck("already-corrected abstention",j["result"]["decision"]!="permitido" and not j["result"]["steps"])
    ck("API negatives preserve fixture",w.f.read_bytes()==w.before)
try:
    api_negative()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",headless=True,args=["--disable-gpu","--disable-background-networking","--no-first-run","--renderer-process-limit=2"])
        ctx=browser.new_context(viewport={"width":1440,"height":1150})
        denied=[];errors=[];page=ctx.new_page()
        def guard(route):
            if route.request.url.startswith(url+"/"):route.continue_()
            else:denied.append(route.request.url);route.abort()
        ctx.route("**/*",guard);page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url+"/");expect(page.locator("#phase")).to_have_text("initial")
        f=page.frame_locator("#target")
        f.locator("#details").wait_for()
        ck("actual target baseline has no aria-expanded",f.locator("#details").get_attribute("aria-expanded") is None and f.locator("#details-panel").is_hidden())
        probe=ctx.new_page()
        def probe_shot(name):
            probe.goto(url+"/fixture.html");expect(probe.locator("#details-panel")).to_be_hidden();probe.screenshot(path=str(stage/name))
        probe_shot("01-direct-before.png");page.bring_to_front()
        page.locator("#target").screenshot(path=str(stage/"01-target-before.png"))
        page.screenshot(path=str(stage/"01-ui-initial.png"))
        def send(path,payload,headers=True):
            return page.evaluate("""async ([path,body,ok])=>{const h={"Content-Type":"application/json"};if(ok)h["X-Fixture-UI"]="1";const r=await fetch(path,{method:"POST",headers:h,body:JSON.stringify(body)});return {code:r.status,res:await r.json()}}""",[path,payload,headers])
        def phase(value):expect(page.locator("#phase")).to_have_text(value)
        def observe_plan():
            page.locator("#observe").click();expect(page.locator("#message")).to_contain_text("Observação DOM")
            page.locator("#plan").click();phase("planned")
            s=state();ck("native planned before mutation "+str(len(checks)),s["plan"]["steps"]==["identificar","isolar","observar","sincronizar_estado","verificar","registrar"] and w.f.read_bytes()==w.before)
            return s["plan"]
        ck("plan disabled without actual observation",page.locator("#plan").is_disabled())
        p1=observe_plan();page.screenshot(path=str(stage/"02-ui-plan.png"))
        page.locator("#apply").click();ck("UI apply requires explicit confirmation","confirme" in page.locator("#message").inner_text().lower() and w.current_sha()==w.before_sha)
        ck("missing intent header refused",send("/api/apply",{"plan_sha":p1["sha"],"confirmed":True},False)["code"]==403)
        ck("missing explicit confirmed refused",send("/api/apply",{"plan_sha":p1["sha"],"confirmed":False})["code"]==422)
        ck("unexpected path field refused",send("/api/apply",{"plan_sha":p1["sha"],"confirmed":True,"path":"outside"})["code"]==422)
        ck("wrong plan hash refused",send("/api/apply",{"plan_sha":"0"*64,"confirmed":True})["code"]==409)
        # Stale plan: mutate only owned synthetic target, and prove it is never overwritten.
        external=w.before+b"<!-- separate synthetic change -->";w.f.write_bytes(external)
        page.locator("#confirm").check();page.locator("#apply").click();phase("conflict-before")
        ck("stale precondition refusal preserves independent change",w.f.read_bytes()==external)
        page.screenshot(path=str(stage/"03-ui-stale.png"))
        w.f.write_bytes(w.before) # harness resets only its authored test fixture
        p2=observe_plan();page.locator("#confirm").check();page.locator("#apply").click();phase("applied-pending")
        ck("candidate applied exactly after explicit confirmation",w.f.read_bytes()==w.after)
        bad=send("/api/verify",{"plan_sha":p2["sha"],"post":{"simulated_bad_post":True}})
        ck("false postcondition triggers exact automatic rollback",bad["code"]==409 and bad["res"]["phase"]=="rolled-back-failed-post" and bad["res"]["receipt"]["restored_exact"] and w.f.read_bytes()==w.before)
        # Reload candidate UI to read controller state after the deliberate direct API failure.
        page.reload();phase("rolled-back-failed-post")
        page.screenshot(path=str(stage/"04-ui-auto-rollback.png"))
        p3=observe_plan();page.locator("#confirm").check();page.locator("#apply").click();phase("applied-pending")
        f.locator("#details").wait_for();expect(page.locator("#message")).to_contain_text("Candidato aplicado")
        ck("actual DOM expanded false and target association",f.locator("#details").get_attribute("aria-expanded")=="false" and f.locator("#details").get_attribute("aria-controls")=="details-panel")
        f.locator("#details").focus();page.keyboard.press("Enter")
        ck("keyboard opens and ARIA true",f.locator("#details").get_attribute("aria-expanded")=="true" and f.locator("#details-panel").is_visible())
        page.screenshot(path=str(stage/"05-ui-keyboard-open.png"))
        page.keyboard.press("Enter")
        ck("keyboard closes and ARIA false",f.locator("#details").get_attribute("aria-expanded")=="false" and f.locator("#details-panel").is_hidden())
        # Focus indicator is intentionally removed before pixel comparison; geometry checked by postcondition.
        f.locator("#details").evaluate("el=>el.blur()")
        probe_shot("06-direct-after.png");page.bring_to_front()
        page.locator("#target").screenshot(path=str(stage/"06-target-after.png"))
        page.locator("#verify").click();phase("verified");expect(page.locator("#message")).to_contain_text("Pós-condição comprovada")
        good=state()["receipt"]
        ck("UI actual postcondition verified and hash-bound",good["verified"] and good["state_sync"] and good["geometry_equal"] and good["current_sha"]==w.after_sha)
        ck("receipt digest valid",sha(canonical({k:v for k,v in good.items() if k!="receipt_sha"}))==good["receipt_sha"])
        page.screenshot(path=str(stage/"07-ui-verified.png"))
        # After application, rollback also refuses unrelated edits.
        changed=w.after+b"<!-- independent post edit -->";w.f.write_bytes(changed)
        page.locator("#confirm-undo").check();page.locator("#undo").click();phase("conflict-after")
        ck("rollback conflict preserves foreign bytes",w.f.read_bytes()==changed)
        w.f.write_bytes(w.after)
        page.locator("#undo").click();phase("rolled-back")
        expect(page.locator("#message")).to_contain_text("Reversão verificada")
        ck("explicit rollback exact bytes and receipt",w.f.read_bytes()==w.before and state()["receipt"]["restored_exact"])
        ck("actual DOM restored baseline",f.locator("#details").get_attribute("aria-expanded") is None and f.locator("#details-panel").is_hidden())
        probe_shot("08-direct-rollback.png");page.bring_to_front()
        page.locator("#target").screenshot(path=str(stage/"08-target-rollback.png"));page.screenshot(path=str(stage/"08-ui-rollback.png"))
        image_hashes={n:sha((stage/n).read_bytes()) for n in ("01-target-before.png","06-target-after.png","08-target-rollback.png")}
        direct_hashes={n:sha((stage/n).read_bytes()) for n in ("01-direct-before.png","06-direct-after.png","08-direct-rollback.png")}
        ck("direct target PNG byte exact baseline/candidate/rollback",len(set(direct_hashes.values()))==1)
        from PIL import Image,ImageChops
        a=Image.open(stage/"01-target-before.png").convert("RGB");pixel_differences={}
        for n in ("06-target-after.png","08-target-rollback.png"):
            b=Image.open(stage/n).convert("RGB");assert a.size==b.size;d=ImageChops.difference(a,b)
            pixel_differences[n]=sum(1 for x in d.getdata() if x!=(0,0,0))
        ck("iframe screenshots differ under 0.05 percent pixels",max(pixel_differences.values())<a.width*a.height*.0005)
        from urllib.parse import urlparse
        hosts=[urlparse(v).hostname for v in denied]
        print("BROWSER DIAGNOSTIC",json.dumps({"blocked_hosts":hosts,"page_errors":errors},ensure_ascii=True))
        ck("only security injection request attempts blocked; no app page errors",all(h=="me.kis.v2.scr.kaspersky-labs.com" for h in hosts) and not errors)
        ctx.close();browser.close()
    _,api_events=w.api_req("/api/events");seq=[e["event"] for e in api_events["events"]]
    ck("native API actual job transitions",seq.count("completed")>=7 and seq.count("queued")==seq.count("completed"))
    proof={"schema":"l7-03-native-ui-controller-proof.v2","fixture":FIXTURE_ID,"checks":checks,"passed":len(checks),"fixture_hashes":{"baseline":w.before_sha,"candidate":w.after_sha,"rollback":w.current_sha()},"target_png_hashes":image_hashes,"direct_target_png_hashes":direct_hashes,"iframe_pixel_differences":pixel_differences,"verified_receipt":good,"rollback_receipt":state()["receipt"],"controller_trace":w.events,"api_events":seq,"provenance":w.provenance,"blocked_external_attempts":len(denied),"blocked_external_hosts":hosts,"allowed_external_requests":0,"page_errors":len(errors),"scope":"authorial local fixture only; explicit UI plan and confirmation, exact bounded edits, no global desktop/BIM/NERAEL, external communication or general assistant"}
    (stage/"proof.json").write_bytes(canonical(proof));print("PASS",len(checks),sha((stage/"proof.json").read_bytes()))
finally:
    # Test fixture only. If failure, preserve diagnostics; no external input/production target.
    w.close()
