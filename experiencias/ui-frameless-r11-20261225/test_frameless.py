"""Real synthetic WebView2 title integration test. No productive app imported."""
from janela_integrada import *
import webview,time,json
from pathlib import Path
from ctypes import *
ROOT=Path(__file__).resolve().parent;result={}
html='<html><head><style>body{margin:0;background:#1b1e2a;color:#e9ebf2;font:16px Segoe UI}.top{display:flex;align-items:center;gap:14px;min-height:60px;padding:8px 16px;background:#131927}.top .dir{margin-left:auto}#content{padding:20px}button{font:inherit}</style></head><body><header class="top"><b>MOTRIZ • teste genérico</b><span>Janela de avaliação</span><div class="dir"><button id="local">Exemplo local</button></div></header><main id="content"><h2>Conteúdo sintético</h2><p>Sem funções do programa.</p></main></body></html>'
api=ControlesJanela();win=webview.create_window('QA - janela integrada',html=html,frameless=True,easy_drag=False,width=1200,height=760,x=-1300,y=0,min_size=(1100,700),js_api=api,background_color='#101a24');api._bind(win)
def await_(fn,secs=5):
    for _ in range(int(secs*10)):
        try:
            if fn():return True
        except Exception:pass
        time.sleep(.1)
    return False
u=windll.user32;g=windll.gdi32
u.GetWindowLongW.argtypes=(wintypes.HWND,c_int);u.GetWindowLongW.restype=c_long
u.GetWindowRgn.argtypes=(wintypes.HWND,wintypes.HRGN);u.GetWindowRgn.restype=c_int
g.CreateRectRgn.argtypes=(c_int,c_int,c_int,c_int);g.CreateRectRgn.restype=wintypes.HRGN
g.PtInRegion.argtypes=(wintypes.HRGN,c_int,c_int);g.DeleteObject.argtypes=(wintypes.HGDIOBJ,)
def rounded():
    h=api._hwnd();r=g.CreateRectRgn(0,0,0,0);c=u.GetWindowRgn(h,r);valid=c>0 and not g.PtInRegion(r,0,0) and g.PtInRegion(r,20,20);g.DeleteObject(r);return bool(valid)
def state():
    return str(win.native.WindowState)
def shot(name):
    hwnd=api._hwnd();r=wintypes.RECT();assert u.GetWindowRect(hwnd,byref(r));w,h=r.right-r.left,r.bottom-r.top
    u.GetWindowDC.argtypes=(wintypes.HWND,);u.GetWindowDC.restype=wintypes.HDC;u.ReleaseDC.argtypes=(wintypes.HWND,wintypes.HDC);u.PrintWindow.argtypes=(wintypes.HWND,wintypes.HDC,wintypes.UINT)
    g.CreateCompatibleDC.argtypes=(wintypes.HDC,);g.CreateCompatibleDC.restype=wintypes.HDC;g.CreateCompatibleBitmap.argtypes=(wintypes.HDC,c_int,c_int);g.CreateCompatibleBitmap.restype=wintypes.HBITMAP
    g.SelectObject.argtypes=(wintypes.HDC,wintypes.HGDIOBJ);g.SelectObject.restype=wintypes.HGDIOBJ;g.DeleteDC.argtypes=(wintypes.HDC,);g.GetDIBits.argtypes=(wintypes.HDC,wintypes.HBITMAP,wintypes.UINT,wintypes.UINT,c_void_p,c_void_p,wintypes.UINT)
    dc=u.GetWindowDC(hwnd);mem=g.CreateCompatibleDC(dc);bmp=g.CreateCompatibleBitmap(dc,w,h);old=g.SelectObject(mem,bmp);ok=u.PrintWindow(hwnd,mem,2);g.SelectObject(mem,old)
    import struct
    b=struct.pack('<IiiHHIIiiII',40,w,-h,1,32,0,w*h*4,0,0,0,0);hdr=create_string_buffer(b);buf=create_string_buffer(w*h*4);n=g.GetDIBits(mem,bmp,0,h,buf,hdr,0)
    g.DeleteObject(bmp);g.DeleteDC(mem);u.ReleaseDC(hwnd,dc);assert n==h and ok
    raw=buf.raw;(ROOT/name).write_bytes(struct.pack('<2sIHHI',b'BM',54+len(raw),0,0,54)+b+raw)
    return True
def setup():
    try:
        ready=await_(lambda:win.evaluate_js("!!document.getElementById('native-window-controls') && !!window.pywebview?.api"))
        result['injected']=ready;assert ready
        result['single_header']=win.evaluate_js("document.querySelectorAll('header').length===1 && document.querySelectorAll('#native-window-controls').length===1 && document.querySelector('.top #native-window-controls')!==null")
        result['sem_native_caption']=(u.GetWindowLongW(api._hwnd(),-16)&0xC00000)==0
        result['rounded_restore']=rounded()
        result['bridge_only_window_controls']=win.evaluate_js("Object.keys(window.pywebview.api).sort().join(',')==='fechar,maximizar,minimizar,redimensionar'")
        result['accessible']=win.evaluate_js("[...document.querySelectorAll('#native-window-controls button,#native-window-resize')].every(x=>!!x.getAttribute('aria-label'))")
        result['local_control_preserved']=win.evaluate_js("!!document.getElementById('local')")
        # Capture content UI only via pywebview native screenshot API? PrintWindow separate proof later.
        before=(win.width,win.height);win.evaluate_js("window.pywebview.api.redimensionar(48,32)");result['resize_real']=await_(lambda:win.width>=before[0]+40 and win.height>=before[1]+24)
        result['resize_round']=rounded()
        win.evaluate_js("document.getElementById('window-maximize').click()");result['max_real']=await_(lambda:api._max())
        result['max_no_round']=not rounded()
        win.evaluate_js("document.getElementById('window-maximize').click()");result['restore_real']=await_(lambda:not api._max())
        result['restore_round']=await_(rounded)
        win.evaluate_js("document.getElementById('window-minimize').click()");result['min_real']=await_(lambda:state()=='Minimized')
        win.restore();result['native_restore_after_min']=await_(lambda:state()=='Normal')
        win.evaluate_js("document.querySelector('.top').style.display='none'");result['fallback_controls']=await_(lambda:win.evaluate_js("document.querySelector('#native-window-controls.window-fallback')!==null"))
        win.evaluate_js("document.querySelector('.top').style.display='flex'");result['header_reattach']=await_(lambda:win.evaluate_js("document.querySelectorAll('#native-window-controls').length===1&&!!document.querySelector('.top #native-window-controls')"))
        result['drag_markup']=win.evaluate_js("!!document.querySelector('.pywebview-drag-region')")
        result['focus_real']=win.evaluate_js("document.getElementById('window-minimize').focus();document.activeElement.id==='window-minimize'")
        before=(win.width,win.height);win.evaluate_js("window.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',ctrlKey:true,altKey:true,bubbles:true}))")
        result['keyboard_resize_real']=await_(lambda:win.width>=before[0]+28)
        xx,yy=win.x,win.y
        win.evaluate_js("document.querySelector('.pywebview-drag-region').dispatchEvent(new MouseEvent('mousedown',{button:0,bubbles:true,clientX:10,clientY:10}));window.dispatchEvent(new MouseEvent('mousemove',{button:0,bubbles:true,screenX:"+str(xx+50)+",screenY:"+str(yy+40)+"}));window.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}))")
        result['drag_native_move']=await_(lambda:abs(win.x-xx)>=20 or abs(win.y-yy)>=20)
        result['dpi_actual']=int(u.GetDpiForWindow(api._hwnd()))
        result['synthetic_shell_capture']=shot('frameless-after.bmp')
        result['static_scope']=True
        (ROOT/'proof-pre-close.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        win.evaluate_js("document.getElementById('window-close').click()")
    except Exception as e:
        result['error']=str(e);win.destroy()
def closed():result['closed_event']=True
win.events.closed += closed
webview.start(setup,gui='edgechromium',private_mode=True,storage_path=str(ROOT/'qa-profile'))
(ROOT/'proof.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result),flush=True)
