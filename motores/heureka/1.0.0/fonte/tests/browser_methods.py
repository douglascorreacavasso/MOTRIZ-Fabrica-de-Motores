"""Execute four additional scientific operations using real Chromium UI."""
import json,os,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from heureka.server import make_server

CAP=Path(os.environ.get('HEUREKA_CAPTURES','docs/capturas-r09'));CAP.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as d,make_server(0,Path(d)/'ui.sqlite') as server:
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),headless=True,args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1440,'height':1000});errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            for bench,operation in [(3,'questions'),(7,'optimize'),(10,'uncertainty'),(11,'counterexamples')]:
                page.locator('#tabs button').nth(bench).click()
                page.locator('#methodChoice').select_option(operation)
                data=json.loads(page.locator('#advancedInput').input_value())
                if operation=='uncertainty':data['assume_iid']=True
                page.locator('#advancedInput').fill(json.dumps(data))
                with page.expect_response(lambda r:r.url.endswith('/api/run') and r.request.method=='POST') as result:
                    page.locator('nav button.primary').click()
                out=result.value.json();assert out['status']=='executado',out
                assert out['data']['operation']==operation
                expect(page.locator('#status')).to_contain_text('Registro persistido')
                page.screenshot(path=str(CAP/f'{operation}.png'))
                print(operation,out['id'][:12],out['status'])
            page.locator('#tabs button').nth(20).click()
            page.locator('#methodChoice').select_option('export_exchange')
            with page.expect_response(lambda r:r.url.endswith('/api/run') and r.request.method=='POST') as result:
                page.locator('nav button.primary').click()
            out=result.value.json();assert out['status']=='executado',out
            package=out['result']['package'];expect(page.locator('#status')).to_contain_text('Registro persistido')
            page.locator('#methodChoice').select_option('import_exchange')
            page.locator('#advancedInput').fill(json.dumps({'operation':'import_exchange','package':package}))
            with page.expect_response(lambda r:r.url.endswith('/api/run') and r.request.method=='POST') as result:
                page.locator('nav button.primary').click()
            out=result.value.json();assert out['result']['state']=='recebido_nao_validado',out
            expect(page.locator('#status')).to_contain_text('Registro persistido')
            page.screenshot(path=str(CAP/'exchange.png'))
            print('exchange export/import',out['id'][:12],out['status'])
            assert not errors,errors
            browser.close()
    finally:server.shutdown();t.join()
