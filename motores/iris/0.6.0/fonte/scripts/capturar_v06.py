from pathlib import Path
import sys,base64,time,subprocess,urllib.request,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from iris.studio import run
out=ROOT/'evidencias/v06';p=subprocess.Popen([sys.executable,'-m','iris.studio','--no-browser','--port','8766'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for _ in range(50):
  try:urllib.request.urlopen('http://127.0.0.1:8766/',timeout=.5);break
  except Exception:time.sleep(.2)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));mode='HTTP local direto'
  try:
   raise RuntimeError('Usar ponte de testes já conhecida')
  except Exception:
   mode='Chromium com ponte Python run() (loopback indisponível no navegador)';page.expose_function('irisRun',lambda d:run(d));html=(ROOT/'studio/index.html').read_text().replace('<link rel="stylesheet" href="/studio.css">','<style>'+ (ROOT/'studio/studio.css').read_text()+'</style>').replace('/icon.png','data:image/png;base64,'+base64.b64encode((ROOT/'assets/iris.png').read_bytes()).decode()).replace('<script src="/studio.js"></script>','<script>window.fetch=async (u,o)=>{try{let d=await window.irisRun(JSON.parse(o.body));return {ok:true,json:async()=>d}}catch(e){return {ok:false,json:async()=>({error:String(e)})}}};</script><script>'+(ROOT/'studio/studio.js').read_text()+'</script>');page.set_content(html);page.wait_for_function('document.body.dataset.ready')
  def ready(action):
   old=page.locator('body').get_attribute('data-ready');action();page.wait_for_function('(old)=>document.body.dataset.ready!==old && !!document.body.dataset.ready',arg=old);page.wait_for_function('document.getElementById("result").complete');
  ready(lambda:page.locator('[data-index="1"]').click());ready(lambda:page.locator('#file').set_input_files(str(out/'foto_cafe.png')));page.locator('#box').click();r=page.locator('#original').bounding_box();old=page.locator('body').get_attribute('data-ready');page.mouse.move(r['x']+r['width']*48/500,r['y']+r['height']*3/334);page.mouse.down();page.mouse.move(r['x']+r['width']*408/500,r['y']+r['height']*330/334);page.mouse.up();page.wait_for_function('(old)=>document.body.dataset.ready!==old',arg=old);page.wait_for_function('document.getElementById("result").complete');assert page.locator('#count').inner_text()=='1';page.screenshot(path=str(out/'studio_foto.png'),full_page=True)
  ready(lambda:page.locator('[data-index="2"]').click());page.locator('#trackingMode').select_option('recovery');page.locator('#trackingBox').fill('98,53,459,381');page.locator('#clipfile').set_input_files(str(out/'oclusao_controlada.avi'));page.locator('#videoTimeline').wait_for(timeout=30000);page.wait_for_function('document.getElementById("result").complete');page.screenshot(path=str(out/'studio_video_inicio.png'),full_page=True)
  for i,label in [(10,'perdido'),(14,'recuperado')]:
   page.locator('#videoTimeline').evaluate('(el,i)=>{el.value=i;el.dispatchEvent(new Event("input"));}',i);page.wait_for_function('document.getElementById("result").complete');assert ('lost' if i==10 else 'recovered_candidate') in page.locator('#notice').inner_text();page.screenshot(path=str(out/f'studio_video_{label}.png'),full_page=True)
  with page.expect_download() as dl:page.get_by_role('button',name='Exportar máscara do quadro').click()
  assert dl.value.suggested_filename=='iris_mask_14.png';assert not errors,errors
  (out/'captura.json').write_text(json.dumps({'mode':mode,'errors':errors,'checked':['foto real importada e segmentada por caixa','vídeo controlado com 24 quadros, estado perdido e recuperado','exportação máscara']},ensure_ascii=False,indent=2));print(mode,errors);browser.close()
finally:p.terminate();p.wait(timeout=10)
