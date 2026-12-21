"""Smoke test UI real, requires chromium and playwright; run separately."""
import json,os,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from heureka.server import make_server
from heureka.workspace import SUPPORTED
from test_engines import causal_data,dynamics_data

CAP=Path(os.environ.get('HEUREKA_CAPTURES','docs/capturas'))
CAP.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as d, make_server(0,Path(d)/'ui.sqlite') as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
            page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            buttons=page.locator('#tabs button');expect(buttons).to_have_count(24)
            # Run math first for a reproducible evidence id, then all 22 backend-connected tabs.
            order=[4]+[i for i in sorted(SUPPORTED) if i!=4]
            source_id=None
            for i in order:
                buttons.nth(i).click()
                if i in (5,9):page.locator('#advancedInput').fill(json.dumps(causal_data()))
                if i==6:page.locator('#advancedInput').fill(json.dumps(dynamics_data()))
                if i==12:page.locator('#advancedInput').fill(json.dumps({'id':source_id}))
                with page.expect_response(lambda r:r.url.endswith('/api/run') and r.request.method=='POST',timeout=150000) as response:
                    page.locator('nav button.primary').click()
                out=response.value.json()
                assert out['status']=='executado',(i,out)
                if i==4:source_id=out['id']
                expect(page.locator('#status')).to_contain_text('Registro persistido',timeout=10000)
                if i in range(24):page.screenshot(path=str(CAP/f'{i+1:02d}.png'))
                print(f'UI bench={i+1:02d} backend={out["status"]} evidence={out["id"][:12]}')
            # Evidence export is a real download from backend history.
            with page.expect_download() as download:page.get_by_role('button',name='Exportar JSON').click()
            doc=json.loads(Path(download.value.path()).read_text())
            assert len(doc['records'])==24,len(doc['records'])
            assert not errors,errors
            print('24/24 operações GUI aprovadas no escopo alpha; 24 registros exportados.')
            browser.close()
    finally:server.shutdown();thread.join()
