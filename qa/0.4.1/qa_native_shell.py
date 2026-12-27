from pathlib import Path
import sys,os,ctypes,time,json,urllib.request,argparse
ap=argparse.ArgumentParser();ap.add_argument('--source',required=True);ap.add_argument('--out',required=True);ap.add_argument('--port',type=int,default=18871);args=ap.parse_args();R=Path(args.out).resolve(strict=True);S=Path(args.source).resolve(strict=True);assert not (S/'dados/motriz.db').exists(), 'Use isolated checkout only';sys.path.insert(0,str(S))
from motriz import janela,servidor
from motriz.janela_integrada import ControlesJanela
from ctypes import wintypes,windll,byref,c_int,c_long
import psutil
p=psutil.Process();p.cpu_affinity(p.cpu_affinity()[:1]);p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
assert psutil.cpu_percent(1)<65 and psutil.virtual_memory().available>=8*2**30
res={};u=windll.user32;g=windll.gdi32
u.GetWindowLongW.argtypes=(wintypes.HWND,c_int);u.GetWindowLongW.restype=c_long
u.GetWindowRgn.argtypes=(wintypes.HWND,wintypes.HRGN);u.GetWindowRgn.restype=c_int
g.CreateRectRgn.argtypes=(c_int,c_int,c_int,c_int);g.CreateRectRgn.restype=wintypes.HRGN
g.PtInRegion.argtypes=(wintypes.HRGN,c_int,c_int);g.DeleteObject.argtypes=(wintypes.HGDIOBJ,)
def native_hwnd(j):return wintypes.HWND(int(j.native.Handle.ToInt64()))
def region(j):
 rect=wintypes.RECT();h=native_hwnd(j);assert u.GetWindowRect(h,byref(rect));w=rect.right-rect.left;ht=rect.bottom-rect.top
 rg=g.CreateRectRgn(0,0,0,0);c=u.GetWindowRgn(h,rg)
 pts=[bool(g.PtInRegion(rg,x,y)) for x,y in [(0,0),(w-1,0),(0,ht-1),(w-1,ht-1),(20,20)]]
 g.DeleteObject(rg);return c,pts
def wait(fn,secs=8):
 for _ in range(secs*10):
  try:
   if fn():return True
  except Exception:pass
  time.sleep(.1)
 return False
# Borrow native PrintWindow capture from the previously validated shell QA (only capture this isolated window).
def shot(name):
    hwnd=native_hwnd(win);r=wintypes.RECT();assert u.GetWindowRect(hwnd,byref(r));w,h=r.right-r.left,r.bottom-r.top
    u.GetWindowDC.argtypes=(wintypes.HWND,);u.GetWindowDC.restype=wintypes.HDC;u.ReleaseDC.argtypes=(wintypes.HWND,wintypes.HDC);u.PrintWindow.argtypes=(wintypes.HWND,wintypes.HDC,wintypes.UINT)
    g.CreateCompatibleDC.argtypes=(wintypes.HDC,);g.CreateCompatibleDC.restype=wintypes.HDC;g.CreateCompatibleBitmap.argtypes=(wintypes.HDC,c_int,c_int);g.CreateCompatibleBitmap.restype=wintypes.HBITMAP
    g.SelectObject.argtypes=(wintypes.HDC,wintypes.HGDIOBJ);g.SelectObject.restype=wintypes.HGDIOBJ;g.DeleteDC.argtypes=(wintypes.HDC,);g.GetDIBits.argtypes=(wintypes.HDC,wintypes.HBITMAP,wintypes.UINT,wintypes.UINT,c_void_p,c_void_p,wintypes.UINT)
    dc=u.GetWindowDC(hwnd);mem=g.CreateCompatibleDC(dc);bmp=g.CreateCompatibleBitmap(dc,w,h);old=g.SelectObject(mem,bmp);ok=u.PrintWindow(hwnd,mem,2);g.SelectObject(mem,old)
    import struct
    b=struct.pack('<IiiHHIIiiII',40,w,-h,1,32,0,w*h*4,0,0,0,0);hdr=create_string_buffer(b);buf=create_string_buffer(w*h*4);n=g.GetDIBits(mem,bmp,0,h,buf,hdr,0)
    g.DeleteObject(bmp);g.DeleteDC(mem);u.ReleaseDC(hwnd,dc);assert n==h and ok
    raw=buf.raw;(R/name).write_bytes(struct.pack('<2sIHHI',b'BM',54+len(raw),0,0,54)+b+raw)
    return True
from ctypes import *
def setup(j):
 global win
 win=j
 try:
  assert j.events.loaded.wait(30)
  res['app_loaded']=wait(lambda:j.evaluate_js("document.querySelectorAll('.nav').length===14 && document.querySelector('#main h1')!==null && document.querySelectorAll('#native-window-controls').length===1"))
  assert res['app_loaded']
  res['single_header']=bool(j.evaluate_js("document.querySelectorAll('.top').length===1 && document.querySelectorAll('.top #native-window-controls').length===1"))
  res['no_windows_caption']=(u.GetWindowLongW(native_hwnd(j),-16)&0xC00000)==0
  c,pts=region(j);res['top_round_bottom_straight']=c>0 and pts==[False,False,True,True,True];res['corner_points']=pts
  res['actual_catalog_370']=len(json.load(urllib.request.urlopen(url+'api/motores',timeout=8)))==370
  res['bridge_minimal']=bool(j.evaluate_js("Object.keys(window.pywebview.api).sort().join(',')==='fechar,maximizar,minimizar,redimensionar'"))
  res['icon_original']=bool(j.evaluate_js("document.querySelector('.top img').getAttribute('src')==='icone.svg' && document.querySelector('.top img').complete"))
  res['width_1440_no_clipping']=bool(j.evaluate_js("document.querySelector('#native-window-controls').getBoundingClientRect().right<=innerWidth && document.querySelector('#busca').getBoundingClientRect().right<document.querySelector('.chips').getBoundingClientRect().left"))
  res['footer_actual']=wait(lambda:j.evaluate_js("document.getElementById('foot').innerText.includes('370 motores')"));res['shot_real_1440']=shot('MOTRIZ-real-1440.bmp')
  before=(j.width,j.height);j.resize(1100,700);res['width_1100_really']=wait(lambda:j.width<=1105 and j.height<=705)
  res['width_1100_no_clipping']=wait(lambda:j.evaluate_js("document.querySelector('#native-window-controls').getBoundingClientRect().right<=innerWidth && document.querySelector('#busca').getBoundingClientRect().right<=document.querySelector('.chips').getBoundingClientRect().left"))
  res['shot_real_1100']=shot('MOTRIZ-real-1100.bmp')
  j.evaluate_js("document.querySelector('#busca').value='Comparador Audio';document.querySelector('#busca').dispatchEvent(new Event('input'))")
  res['search_motor']=wait(lambda:j.evaluate_js("document.querySelector('#main').innerText.includes('Comparador Audio')"))
  j.evaluate_js("document.querySelector('.nav[data-k=bancada]').click()")
  res['bancada_works']=wait(lambda:j.evaluate_js("document.querySelector('#main h1').innerText.includes('Bancada')"))
  j.evaluate_js("document.getElementById('window-maximize').click()")
  res['maximize_real']=wait(lambda:u.IsZoomed(native_hwnd(j)));res['max_no_region']=wait(lambda:region(j)[0]==0 or all(region(j)[1]))
  j.evaluate_js("document.getElementById('window-maximize').click()")
  res['restore_real']=wait(lambda:not u.IsZoomed(native_hwnd(j)));res['restore_shape']=wait(lambda:region(j)[1]==[False,False,True,True,True])
  j.evaluate_js("document.getElementById('window-minimize').click()");res['min_real']=wait(lambda:str(j.native.WindowState)=='Minimized')
  j.restore();res['restore_min_real']=wait(lambda:str(j.native.WindowState)=='Normal')
  res['controls_accessible']=bool(j.evaluate_js("Array.from(document.querySelectorAll('#native-window-controls button,#native-window-resize')).every(x=>x.getAttribute('aria-label'))"))
  res['no_duplicate_after_nav']=bool(j.evaluate_js("document.querySelectorAll('#native-window-controls').length===1"))
  (R/'PROOF-NATIVE-SHELL-PRECLOSE.json').write_text(json.dumps(res,indent=2),encoding='utf8')
  j.evaluate_js("document.getElementById('window-close').click()")
 except Exception as e:res['error']=repr(e);j.destroy()
print('starting source server',flush=True);srv,url,fab=servidor.subir(str(S),args.port);print('source server ready',flush=True);import threading;watchdog=threading.Timer(95,lambda:os._exit(124));watchdog.daemon=True;watchdog.start()
try:janela._nativa(url,str(R/'qa-data-r4'),setup)
finally:srv.shutdown();watchdog.cancel()
res['closed_real']=janela._principal is None
# screenshot BMP converted to PNG without editing
from PIL import Image
for n in ('1440','1100'):
 q=R/f'MOTRIZ-real-{n}.bmp'
 if q.exists():Image.open(q).save(R/f'MOTRIZ-real-{n}.png')
(R/'PROOF-NATIVE-SHELL.json').write_text(json.dumps(res,indent=2),encoding='utf8');print(json.dumps(res),flush=True)
assert all(v is True for k,v in res.items() if k!='corner_points'),res




