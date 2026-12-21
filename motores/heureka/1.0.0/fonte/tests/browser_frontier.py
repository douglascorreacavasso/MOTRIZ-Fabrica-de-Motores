"""Real browser regression for V1 operations (network service tested separately)."""
import json,os,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from heureka.server import make_server
from test_engines import causal_data

CAP=Path(os.environ.get('HEUREKA_CAPTURES','docs/capturas-r10'));CAP.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/'ui.sqlite') as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True,args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1440,'height':1000});errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            x=list(range(30))
            for bench,operation in [(3,'curiosity'),(6,'temporal'),(9,'counterfactual'),(16,'cumulative'),(17,'novelty'),(0,'batch'),(19,'memory_search'),(21,'audit_integrity'),(21,'method_review')]:
                page.locator('#tabs button').nth(bench).click()
                page.locator('#methodChoice').select_option(operation)
                data=json.loads(page.locator('#advancedInput').input_value())
                if operation=='counterfactual':
                    data.update(causal_data());data.update(assume_dag=True,assume_structural=True)
                if operation=='cumulative':data['confirm_holdout']=True
                if operation=='novelty':data.update(claim='symbolic regression',references=[{'id':'test-corpus-example','title':'symbolic regression'}])
                if operation=='batch':data['confirm_execution']=True
                page.locator('#advancedInput').fill(json.dumps(data))
                with page.expect_response(lambda r:r.url.endswith('/api/run') and r.request.method=='POST') as response:
                    page.locator('nav button.primary').click()
                r=response.value.json();assert r['status']=='executado',r
                expect(page.locator('#status')).to_contain_text('Registro persistido')
                page.screenshot(path=str(CAP/f'v1-{operation}.png'))
                print(operation,r['id'][:12],r['status'])
            page.locator('#updateIndicator').click()
            expect(page.locator('#updateDialog')).to_be_visible()
            expect(page.locator('#updateInfo')).to_contain_text('1.0.0')
            expect(page.locator('#updateStage')).to_be_disabled()
            page.screenshot(path=str(CAP/'v1-update.png'))
            assert not errors,errors
            browser.close()
    finally:server.shutdown();thread.join()
