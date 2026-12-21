import subprocess,sys,tempfile,pathlib,json,os,urllib.request,base64
from playwright.sync_api import sync_playwright
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1]; out=root/'evidencias/v02'; logs=[]
with tempfile.TemporaryDirectory() as t:
 t=pathlib.Path(t); fixture=t/'projeto-demo';fixture.mkdir();(fixture/'demo.py').write_text('x=1\n');(fixture/'config.json').write_text('{"ok":true}');
 proc=subprocess.Popen([sys.executable,'-m','cerberus.studio','--home',str(t/'data'),'--no-browser'],cwd=root,stdout=subprocess.PIPE,text=True)
 try:
  url=proc.stdout.readline().strip(); print(url)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));
   # Render the actual local UI using a test transport because browser localhost navigation is blocked in this environment.
   base,token=url.split('#');
   def proxy(path,options):
    req=urllib.request.Request(base.rstrip('/')+path,data=options.get('body','').encode() if options.get('method')=='POST' else None,headers={'X-Cerberus-Token':token,'Content-Type':'application/json'});
    try:
     with urllib.request.urlopen(req) as r: return {'ok':True,'data':json.loads(r.read())}
    except urllib.error.HTTPError as e: return {'ok':False,'data':json.loads(e.read())}
   page.expose_function('localProxy',proxy)
   html=(root/'ui/index.html').read_text();html=html.replace('<link rel="stylesheet" href="/style.css">','<style>'+(root/'ui/style.css').read_text()+'</style>').replace('/icon.png','data:image/png;base64,'+base64.b64encode((root/'assets/cerberus.png').read_bytes()).decode()).replace('/flow.svg','data:image/svg+xml;base64,'+base64.b64encode((root/'ui/flow.svg').read_bytes()).decode()).replace('<script src="/app.js"></script>','')
   def boot():
    page.set_content(html);page.evaluate("() => {window.fetch=async (path, options={})=>{const r=await window.localProxy(path,options);return {ok:r.ok,json:async()=>r.data}};}");page.add_script_tag(content=(root/'ui/app.js').read_text().replace('location.hash.slice(1)',repr(token)));page.wait_for_selector('.navbtn')
   boot();assert page.locator('.navbtn').count()==26
   for i in range(26):
    page.locator(f'[data-i="{i}"]').click();page.wait_for_timeout(40);assert page.locator('h1').inner_text();assert page.locator('#execute').is_visible();page.screenshot(path=str(out/f'{i+1:02}.png'),full_page=True);logs.append(f'Bancada {i+1:02}: navegação, formulário e captura OK')
   page.locator('[data-i="0"]').click();page.locator('#f0').fill(str(fixture));page.locator('#execute').click();page.wait_for_function("document.querySelector('#resultStatus').textContent==='INCONCLUSIVO'");page.screenshot(path=str(out/'central-executada.png'),full_page=True);logs.append('Análise estática de fixture: INCONCLUSIVO (esperado)')
   page.locator('[data-i="5"]').click();page.locator('#f0').fill('10000');page.locator('#execute').click();page.wait_for_function("document.querySelector('#resultStatus').textContent==='PASS'");logs.append('Autoteste JSON: 10000 casos, PASS')
   page.locator('[data-i="14"]').click();page.locator('#f0').fill('Falha de demonstração');page.locator('#f1').fill('Abrir e reproduzir');page.locator('#execute').click();page.wait_for_function("document.querySelector('#resultStatus').textContent==='REGISTRADO'");page.locator('[data-i="19"]').click();page.locator('#execute').click();page.wait_for_function("document.querySelector('#output').textContent.includes('Falha de demonstração')");logs.append('Registro e leitura de defeito OK')
   page.locator('[data-i="7"]').click();page.locator('#f0').fill('Instalador candidato');page.locator('#execute').click();page.wait_for_function("document.querySelector('#resultStatus').textContent.includes('PLANEJADO')");page.reload();boot();page.locator('[data-i="7"]').click();assert page.locator('#f0').input_value()=='Instalador candidato';logs.append('Plano persistido no servidor e restaurado após reload')
   xml=t/'test.xml';xml.write_text('<testsuite><testcase name="a"/><testcase name="b"><failure/></testcase></testsuite>');page.locator('[data-i="3"]').click();page.locator('#junit').set_input_files(str(xml));page.locator('#execute').click();page.wait_for_function("document.querySelector('#resultStatus').textContent.includes('NÃO VERIFICADO')");assert '"falhas": 1' in page.locator('#output').inner_text();logs.append('JUnit externo: 2 casos / 1 falha, não verificado')
   a=t/'a.png';b=t/'b.png';Image.new('RGB',(2,2),'red').save(a);im=Image.new('RGB',(2,2),'red');im.putpixel((0,0),(0,0,0));im.save(b);page.locator('[data-i="15"]').click();page.locator('#f0').set_input_files(str(a));page.locator('#f1').set_input_files(str(b));page.locator('#execute').click();page.wait_for_function("document.querySelector('#resultStatus').textContent.includes('COMPARADO')");assert '"percentual": 25' in page.locator('#output').inner_text();logs.append('Comparador PNG: 1 de 4 pixels diferente (25%)')
   page.locator('#flowBtn').click();assert page.locator('#flowDialog').is_visible();page.locator('#closeFlow').click();logs.append('Fluxograma abre e fecha OK');assert not errors,errors
   browser.close()
 finally: proc.terminate();proc.wait(timeout=5)
(out/'validacao-ui.txt').write_text('\n'.join(logs)+'\nSem erros JavaScript observados.\n',encoding='utf-8');print('\n'.join(logs))
