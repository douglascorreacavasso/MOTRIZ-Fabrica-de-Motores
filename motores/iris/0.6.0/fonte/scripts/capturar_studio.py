from pathlib import Path
import subprocess,sys,time,urllib.request,json,base64
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]; dest=ROOT/'evidencias/abas'; dest.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT))
from iris.studio import run
p=subprocess.Popen([sys.executable,'-m','iris.studio','--no-browser','--port','8766'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try: urllib.request.urlopen('http://127.0.0.1:8766/',timeout=.5);break
        except Exception: time.sleep(.2)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.expose_function('irisRun',lambda d:run(d));html=(ROOT/'studio/index.html').read_text().replace('<link rel="stylesheet" href="/studio.css">','<style>'+ (ROOT/'studio/studio.css').read_text()+'</style>').replace('/icon.png','data:image/png;base64,'+base64.b64encode((ROOT/'assets/iris.png').read_bytes()).decode()).replace('<script src="/studio.js"></script>','<script>window.fetch=async (u,o)=>{try{let d=await window.irisRun(JSON.parse(o.body));return {ok:true,json:async()=>d}}catch(e){return {ok:false,json:async()=>({error:String(e)})}}};</script><script>'+(ROOT/'studio/studio.js').read_text()+'</script>');page.set_content(html);page.wait_for_function('document.body.dataset.ready');names=[]
        for i in range(25):
            page.locator(f'[data-index="{i}"]').click();page.wait_for_function(f"document.body.dataset.ready === '{i+2}'");page.wait_for_function('document.getElementById("original").complete && document.getElementById("result").complete');page.screenshot(path=str(dest/f'{i+1:02}.png'),full_page=True);names.append({'id':i+1,'title':page.locator('#title').inner_text(),'status':page.locator('#state').inner_text(),'notice':page.locator('#notice').inner_text()})
        # interactive path: import, selection by drag, export, second frame
        page.locator('[data-index="1"]').click();page.wait_for_function("document.body.dataset.ready === '27'");page.locator('#box').click();r=page.locator('#original').bounding_box();page.mouse.move(r['x']+r['width']*.05,r['y']+r['height']*.10);page.mouse.down();page.mouse.move(r['x']+r['width']*.46,r['y']+r['height']*.78);page.mouse.up();page.wait_for_function("document.body.dataset.ready === '28'");assert page.locator('#count').inner_text()=='1';
        with page.expect_download() as d:page.locator('#export').click()
        assert d.value.suggested_filename=='iris_box.png'
        page.locator('#file').set_input_files(str(ROOT/'evidencias/entrada_sintetica.png'));page.wait_for_function("document.body.dataset.ready === '29'");assert page.locator('#source').inner_text()=='Arquivo importado';assert not errors,errors
        # Exercise new specialized tools, using generated fixtures (not photos).
        import numpy as np
        from PIL import Image
        from iris.studio import demo
        from iris.core import automatic
        from iris.advanced import mask_trimap
        a=demo(); union=np.logical_or.reduce([r.mask for r in automatic(a)])
        Image.fromarray(mask_trimap(union)).save(ROOT/'evidencias/trimap_v05.png')
        dep=np.tile(np.linspace(0,255,a.shape[1],dtype=np.uint8),(a.shape[0],1));Image.fromarray(dep).save(ROOT/'evidencias/mapa_relativo_v05.png')
        def ready(action):
            old=page.locator('body').get_attribute('data-ready');action();page.wait_for_function('(old)=>document.body.dataset.ready!==old && !!document.body.dataset.ready',arg=old);page.wait_for_function('document.getElementById("result").complete');
        ready(lambda:page.locator('[data-index="8"]').click())
        ready(lambda:page.locator('#trimapfile').set_input_files(str(ROOT/'evidencias/trimap_v05.png')))
        assert 'Alfa contínuo' in page.locator('#notice').inner_text();page.screenshot(path=str(ROOT/'evidencias/matting_v05.png'),full_page=True)
        ready(lambda:page.locator('[data-index="9"]').click())
        ready(lambda:page.locator('#depthfile').set_input_files(str(ROOT/'evidencias/mapa_relativo_v05.png')))
        assert 'Mapa relativo importado' in page.locator('#notice').inner_text();page.screenshot(path=str(ROOT/'evidencias/depth_v05.png'),full_page=True)
        ready(lambda:page.locator('[data-index="13"]').click())
        ready(lambda:page.locator('#second').set_input_files(str(ROOT/'evidencias/entrada_sintetica.png')))
        assert 'Similaridade de histogramas' in page.locator('#notice').inner_text();page.screenshot(path=str(ROOT/'evidencias/recognition_v05.png'),full_page=True)
        ready(lambda:page.locator('[data-index="22"]').click())
        with page.expect_download() as dl: page.get_by_role('button',name='Exportar contrato ÍRIS JSON').click()
        exported=json.loads(Path(dl.value.path()).read_text());assert exported['schema']=='iris.regions/1' and exported['regions'];page.screenshot(path=str(ROOT/'evidencias/exchange_v05.png'),full_page=True)
        ready(lambda:page.locator('[data-index="16"]').click())
        for inp in page.locator('#special input[type="text"]').all():inp.fill('objeto de teste')
        page.once('dialog',lambda d:d.accept())
        with page.expect_download() as dl: page.get_by_role('button',name='Exportar anotações revisadas').click()
        ann=json.loads(Path(dl.value.path()).read_text());assert ann['schema']=='iris.annotation/1' and ann['reviewed_by_user'] and len(ann['labels'])==len(ann['regions']);page.screenshot(path=str(ROOT/'evidencias/annotation_v05.png'),full_page=True)
        ready(lambda:page.locator('[data-index="19"]').click())
        assert 'Memória local' in page.locator('#notice').inner_text();page.screenshot(path=str(ROOT/'evidencias/memory_v05.png'),full_page=True)
        assert not errors,errors
        browser.close();(ROOT/'evidencias/navegacao.json').write_text(json.dumps({'tabs':names,'interactive':['25 abas navegadas','seleção por caixa','exportação PNG','importação de imagem','matting com trimap','mapa relativo importado','similaridade HSV','download e leitura do contrato JSON','exportação de anotações com rótulos','abertura de memória visual'],'js_errors':errors,'capture_mode':'Chromium DOM with Python binding to real run() because loopback browser navigation blocked by environment'},ensure_ascii=False,indent=2))
finally:p.terminate();p.wait(timeout=10)
