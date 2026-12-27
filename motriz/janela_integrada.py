"""Generic rounded frameless WebView2 shell. No application capabilities exposed."""
from ctypes import windll, wintypes, POINTER, byref, c_int
import ctypes, threading, os

JS=r"""
(() => {
  if (document.getElementById('native-window-controls-style')) return;
  const style=document.createElement('style');style.id='native-window-controls-style';
  style.textContent=`
    .top .search{flex:1 1 240px!important;min-width:130px;max-width:380px;margin-left:8px}
    .top .brand{flex:0 0 auto;white-space:nowrap}
    .top .chips{flex:0 0 auto;gap:6px;white-space:nowrap}
    .top{gap:9px;padding-right:10px}
    #native-window-controls{display:flex;align-items:center;gap:5px;flex:0 0 auto;margin-left:8px;position:relative;z-index:2147483645}
    #native-window-controls button,#native-window-controls .window-drag{width:30px;height:30px;display:grid;place-items:center;color:inherit;
      background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.18);border-radius:8px;font:17px/1 Segoe UI,sans-serif;cursor:pointer;padding:0}
    #native-window-controls button:hover{background:rgba(255,255,255,.17)}
    #native-window-controls button:focus-visible,#native-window-resize:focus-visible{outline:2px solid #93c4cf;outline-offset:2px}
    #native-window-controls .window-close:hover{background:#a53b43}
    #native-window-controls .window-drag{cursor:move;user-select:none;font-size:18px}
    #native-window-controls.window-fallback{position:fixed;right:10px;top:8px;margin:0;color:#e9ebf2;background:#1b1e2a;border-radius:10px;padding:4px}
    #native-window-resize{position:fixed;right:0;bottom:0;width:18px;height:18px;background:transparent;border:0;z-index:2147483645;
      color:rgba(255,255,255,.45);cursor:nwse-resize;line-height:18px;font-size:15px;padding:0}
  `;
  document.head.appendChild(style);
  const api=()=>window.pywebview?.api;
  const group=document.createElement('div');
  group.id='native-window-controls';group.setAttribute('role','group');group.setAttribute('aria-label','Controles da janela');
  const drag=document.createElement('div');drag.className='window-drag pywebview-drag-region';drag.title='Arrastar janela';drag.textContent='⠿';drag.setAttribute('aria-hidden','true');group.appendChild(drag);
  const controls=[['window-minimize','−','Minimizar',()=>api()?.minimizar()],['window-maximize','□','Maximizar ou restaurar',()=>api()?.maximizar()],['window-close','×','Fechar',()=>api()?.fechar()]];
  for(const [id,text,name,fn] of controls){let b=document.createElement('button');b.id=id;b.className=id;b.type='button';b.title=name;b.setAttribute('aria-label',name);b.textContent=text;b.addEventListener('click',fn);group.appendChild(b)}
  drag.addEventListener('dblclick',()=>api()?.maximizar());
  function place(){let h=document.querySelector('.top');let shown=h && h.getClientRects().length>0;let dest=shown?h:document.body;if(group.parentNode!==dest)dest.appendChild(group);group.classList.toggle('window-fallback',!shown)}
  place();
  const observer=new MutationObserver(place);observer.observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class','style']});
  const grip=document.createElement('button');grip.id='native-window-resize';grip.type='button';grip.title='Redimensionar janela; Ctrl+Alt+setas';grip.setAttribute('aria-label','Redimensionar janela, Ctrl Alt setas');grip.textContent='◢';document.body.appendChild(grip);
  let start=null;
  grip.addEventListener('pointerdown',e=>{if(e.button!==0)return;start=[e.screenX,e.screenY];grip.setPointerCapture(e.pointerId);e.preventDefault()});
  grip.addEventListener('pointerup',e=>{if(!start)return;const [x,y]=start;start=null;api()?.redimensionar(Math.round(e.screenX-x),Math.round(e.screenY-y));});
  grip.addEventListener('pointercancel',()=>start=null);
  window.addEventListener('keydown',e=>{if(!e.ctrlKey||!e.altKey)return;const move={ArrowLeft:[-32,0],ArrowRight:[32,0],ArrowUp:[0,-32],ArrowDown:[0,32]}[e.key];if(move){e.preventDefault();api()?.redimensionar(...move)}});
  window.nativeWindowState=state=>{const b=document.getElementById('window-maximize');b.textContent=state?'❐':'□';b.title=state?'Restaurar':'Maximizar';b.setAttribute('aria-label',b.title);grip.hidden=!!state};
})();
"""

class ControlesJanela:
    def __init__(self):
        self._window=None
    def _bind(self,window):
        self._window=window
        window.events.before_show += self._round
        window.events.loaded += self._inject
        window.events.resized += self._round
        window.events.maximized += self._update
        window.events.restored += self._update
    def _hwnd(self):
        return wintypes.HWND(int(self._window.native.Handle.ToInt64()))
    def _max(self):
        if os.name!='nt':return False
        return bool(windll.user32.IsZoomed(self._hwnd()))
    def _round(self,*_):
        if os.name!='nt' or not self._window:return False
        try:
            h=self._hwnd();r=wintypes.RECT()
            if not windll.user32.GetWindowRect(h,byref(r)):return False
            user=windll.user32;g=windll.gdi32
            user.SetWindowRgn.argtypes=(wintypes.HWND,wintypes.HRGN,wintypes.BOOL)
            if self._max():return bool(user.SetWindowRgn(h,None,True))
            g.CreateRoundRectRgn.argtypes=(c_int,c_int,c_int,c_int,c_int,c_int);g.CreateRoundRectRgn.restype=wintypes.HRGN
            g.DeleteObject.argtypes=(wintypes.HGDIOBJ,)
            try:dpi=user.GetDpiForWindow(h)
            except Exception:dpi=96
            rad=max(12,round(22*dpi/96))
            width,height=r.right-r.left,r.bottom-r.top
            # Round only the top corners. Union with a full-width lower rectangle.
            g.CreateRectRgn.argtypes=(c_int,c_int,c_int,c_int);g.CreateRectRgn.restype=wintypes.HRGN
            g.CombineRgn.argtypes=(wintypes.HRGN,wintypes.HRGN,wintypes.HRGN,c_int);g.CombineRgn.restype=c_int
            region=g.CreateRoundRectRgn(0,0,width+1,height+1,rad,rad)
            lower=g.CreateRectRgn(0,rad,width+1,height+1)
            if not region or not lower:
                if region:g.DeleteObject(region)
                if lower:g.DeleteObject(lower)
                return False
            combined=g.CombineRgn(region,region,lower,2)  # RGN_OR
            g.DeleteObject(lower)
            if not combined or not user.SetWindowRgn(h,region,True):g.DeleteObject(region);return False
            return True
        except Exception:return False
    def _update(self,*_):
        self._round()
        try:self._window.evaluate_js("window.nativeWindowState?.("+("true" if self._max() else "false")+")")
        except Exception:pass
    def _inject(self,*_):
        try:self._window.evaluate_js(JS);self._update()
        except Exception:pass
    def minimizar(self):
        self._window.minimize()
    def maximizar(self):
        if self._max():self._window.restore()
        else:self._window.maximize()
    def fechar(self):
        # Only the host window; no program, hardware, or filesystem commands.
        threading.Timer(.1,self._window.destroy).start()
    def redimensionar(self,dx,dy):
        if self._max() or type(dx) is not int or type(dy) is not int:return False
        if abs(dx)>1500 or abs(dy)>1500:return False
        self._window.resize(max(1100,self._window.width+dx),max(700,self._window.height+dy))
        return True
