"""Janela própria do MOTRIZ: programa local, sem navegador e sem janela preta.
Windows: só a janela nativa (pywebview + WebView2). Se ela falhar, mostra um aviso e grava o motivo no registro; nunca abre navegador.
Linux/macOS: janela nativa (GTK/Qt ou WebKit); sem ela, Chrome/Edge em modo app."""
# Janela do Windows • infraestrutura Codex, 27/12/2026
def janela_desktop(win):
    """Windows. Reutiliza o cabeçalho do aplicativo, sem título duplicado."""
    import sys
    if sys.platform != 'win32' or not hasattr(win.events, 'before_show'):
        return win

    def comando_janela_v2(action):
        import ctypes as c
        from ctypes import wintypes as w
        u = c.WinDLL('user32')
        h = w.HWND(win.native.Handle.ToInt64())
        if action in ('min', 'max', 'close'):
            cmd = {'min':0xf020,'max':0xf120 if u.IsZoomed(h) else 0xf030,'close':0xf060}
            u.PostMessageW(h, 0x112, cmd[action], 0)
        elif action == 'move':
            u.PostMessageW(h, 0xA1, 2, 0)
        elif win.resizable and not u.IsZoomed(h):
            hit = {'w':10,'e':11,'n':12,'nw':13,'ne':14,'s':15,'sw':16,'se':17}
            if action in hit:
                u.PostMessageW(h, 0xA1, hit[action], 0)

    attached = False
    def attach():
        nonlocal attached
        if attached:
            return
        from System.Drawing import Region
        from System.Drawing.Drawing2D import GraphicsPath
        from System.Windows.Forms import FormWindowState, FormBorderStyle, Screen
        form = win.native
        def resize(*args):
            if form.IsDisposed or form.WindowState == FormWindowState.Minimized:
                return
            w, h = int(form.Width), int(form.Height)
            if min(w, h) < 64:
                return
            if form.WindowState == FormWindowState.Maximized:
                form.Region = None
                return
            r = min(30, round(14 * int(getattr(form, 'DeviceDpi', 96)) / 96))
            shape = GraphicsPath()
            try:
                shape.AddArc(0, 0, 2*r, 2*r, 180, 90)
                shape.AddArc(w-2*r, 0, 2*r, 2*r, 270, 90)
                shape.AddLine(w, r, w, h)
                shape.AddLine(w, h, 0, h)
                shape.CloseFigure()
                form.Region = Region(shape)
            finally:
                shape.Dispose()
        def monitor(*args):
            if form.WindowState == FormWindowState.Normal:
                form.MaximizedBounds = Screen.FromControl(form).WorkingArea
        form.FormBorderStyle = getattr(FormBorderStyle, 'None')
        attached = True
        form.Resize += resize
        form.LocationChanged += monitor
        monitor()
        resize()

    def loaded():
        if not win.evaluate_js(r"""
(() => {
 if (document.getElementById('desktop-controls-v2')) return true;
 const api = window.pywebview?.api;
 if (!api?.comando_janela_v2) return false;
 const send = action => api.comando_janela_v2(action);
 const box = document.createElement('div');
 box.id = 'desktop-controls-v2';
 box.setAttribute('role','group');
 box.setAttribute('aria-label','Janela');
 box.style.cssText='display:flex;align-items:center;gap:4px;position:fixed;right:10px;top:8px;z-index:2147483646;color:#fff;user-select:none';
 const grip=document.createElement('span');
 grip.textContent='⠿';
 grip.title='Arrastar janela';
 grip.style.cssText='cursor:move;font:20px/28px Segoe UI Symbol,sans-serif;padding:0 4px;color:inherit';
 box.append(grip);
 for (const [act,icon,label] of [['min','−','Minimizar'],['max','□','Maximizar ou restaurar'],['close','×','Fechar']]) {
   const b=document.createElement('button');
   b.type='button'; b.title=label; b.setAttribute('aria-label',label);
   b.textContent=icon;
   b.style.cssText='all:initial;box-sizing:border-box;display:grid;place-items:center;width:30px;height:30px;cursor:pointer;font:16px/1 Segoe UI,sans-serif;color:inherit;border:1px solid #8886;border-radius:8px;background:#8882';
   b.onmouseenter=()=>b.style.background=act==='close'?'#c03232':'#8885';
   b.onmouseleave=()=>b.style.background='#8882';
   b.onfocus=()=>b.style.outline='2px solid currentColor';
   b.onblur=()=>b.style.outline='';
   b.onclick=e=>{e.stopPropagation();send(act)};
   box.append(b);
 }
 document.body.append(box);
 let head;
 function sync(){
   const next=document.querySelector('.top') || document.querySelector('header,.topbar,.topo,.top,.titulo');
   if(next && next!==head){
     head=next;
     head.style.setProperty('padding-right','148px','important');
     head.style.setProperty('box-sizing','border-box','important');
     if(getComputedStyle(head).display==='flex') head.style.flexWrap='wrap';
   }
   const bounds=head?.getBoundingClientRect();
   box.style.top=(bounds && bounds.top>=-1 && bounds.top<32 ? Math.max(5,bounds.top+(Math.min(62,bounds.height)-30)/2):7)+'px';
   box.style.color=head?getComputedStyle(head).color:'white';
   box.style.background=(!bounds || bounds.bottom<34 || bounds.top>32)?'#202329':'transparent';
   if(box.style.background==='#202329'||box.style.background==='rgb(32, 35, 41)') box.style.color='white';
   box.style.borderRadius='8px';
   box.hidden=!!document.fullscreenElement;
   box.style.display=box.hidden?'none':'flex';
 }
 sync();
 window.addEventListener('resize',sync);
 document.addEventListener('fullscreenchange',sync);
 window.addEventListener('scroll',sync,{passive:true});
 new MutationObserver(()=>{if(!head?.isConnected)sync();if(!box.isConnected)document.body.append(box)}).observe(document.body,{childList:true,subtree:true});
 document.addEventListener('mousedown',e=>{
   if(e.button!==0 || e.target.closest('button,input,textarea,a,select,[role=button],[onclick],[contenteditable],label,canvas,svg,.chip,[data-action]'))return;
   if(e.target===grip || e.target===head || (head?.contains(e.target)&&e.target.matches('h1,h2,.brand,.marca,strong,small'))){
     e.preventDefault();send(e.detail===2?'max':'move');
   }
 });
 for(const [edge,style] of Object.entries({n:'top:0;left:6px;right:6px;height:4px',s:'bottom:0;left:6px;right:6px;height:4px',w:'left:0;top:6px;bottom:6px;width:4px',e:'right:0;top:6px;bottom:6px;width:4px',sw:'left:0;bottom:0',se:'right:0;bottom:0',nw:'left:0;top:0',ne:'right:0;top:0'})){
   const el=document.createElement('div');
   el.style.cssText='position:fixed;z-index:2147483647;cursor:'+edge+'-resize;'+style+(edge.length===2?';width:9px;height:9px':'');
   el.onmousedown=e=>{if(!e.button){e.preventDefault();send(edge)}};
   document.body.append(el);
 }
 return true;
})()

"""):
            return
        from System import Action
        win.native.Invoke(Action(attach))

    win.expose(comando_janela_v2)
    win.events.loaded += loaded
    return win




import os, sys, shutil, subprocess, threading, time
WIN = sys.platform.startswith("win")
TITULO = "MOTRIZ · Fábrica de Motores"
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
_principal = None  # janela aberta neste processo
_marca = None  # marca de "já aberto" do Windows, guardada enquanto o programa vive
def icone():
    """No Windows a janela só aceita .ico: com .png o .NET derruba o programa ao abrir."""
    return os.path.join(WEB, "icone.ico" if WIN else "icone.png")
def preparar_registro(dir_dados):
    """Sem console (MOTRIZ.exe, pythonw) não existe saída padrão: as mensagens vão para dados/motriz.log."""
    if sys.stdout is not None and sys.stderr is not None: return None
    os.makedirs(dir_dados, exist_ok=True); arq = os.path.join(dir_dados, "motriz.log")
    try:
        if os.path.exists(arq) and os.path.getsize(arq) > 512 * 1024: os.replace(arq, arq + ".1")
        f = open(arq, "a", encoding="utf-8", errors="replace", buffering=1)
    except OSError: return None
    f.write(time.strftime("\n--- %Y-%m-%d %H:%M:%S ---\n")); sys.stdout = sys.stdout or f; sys.stderr = sys.stderr or f
    return arq
def avisar(texto):
    print(texto)
    if WIN:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, texto, "MOTRIZ", 0x10)
def _identidade():
    """Rodando pelo .py, faz a barra de tarefas mostrar o ícone do MOTRIZ em vez do ícone do Python."""
    if WIN and not getattr(sys, "frozen", False):
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DouglasCorreaCavasso.MOTRIZ")
def _nativa(url, pasta_dados=None, ao_abrir=None, oculta=False):
    global _principal
    import webview  # pywebview
    _identidade()
    webview.settings["ALLOW_DOWNLOADS"] = True  # documentos Word e exportações
    _principal = janela_desktop(webview.create_window(TITULO, url, width=1440, height=920, min_size=(1100, 700), hidden=oculta))
    op = {"icon": icone()}
    if WIN: op["gui"] = "edgechromium"  # nunca o motor antigo do Internet Explorer
    if pasta_dados:
        perfil = os.path.join(pasta_dados, "perfil-janela"); os.makedirs(perfil, exist_ok=True)
        op |= {"private_mode": False, "storage_path": perfil}  # lembra a última tela e o último motor
    try: webview.start(ao_abrir, _principal, **op) if ao_abrir else webview.start(**op)
    finally: _principal = None
def unico(raiz):
    """Windows: marca esta instalação como aberta. True = é a primeira; False = já há uma aberta (ou abrindo); None = não dá para saber."""
    global _marca
    if not WIN: return None
    import ctypes, hashlib
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateMutexW.restype = ctypes.c_void_p
    nome = "Local\\MOTRIZ-" + hashlib.md5(os.path.normcase(os.path.abspath(raiz)).encode("utf-8")).hexdigest()
    _marca = k.CreateMutexW(None, False, nome)  # o Windows solta a marca sozinho quando o programa termina
    return ctypes.get_last_error() != 183  # 183 = já existe
def trazer_para_frente(espera_s=8):
    """Chamado quando o MOTRIZ é aberto de novo: mostra a janela que já existe em vez de abrir outra."""
    fim = time.time() + espera_s
    while _principal is None and time.time() < fim: time.sleep(.1)  # a primeira ainda pode estar abrindo
    if _principal is None: return False
    _principal.restore(); _principal.show(); return True
def _app_navegador():
    if sys.platform == "darwin":
        c = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Chromium.app/Contents/MacOS/Chromium"]
        return next((x for x in c if os.path.isfile(x)), None)
    return next((shutil.which(x) for x in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser") if shutil.which(x)), None)
def abrir(url, pasta_dados=None):
    """Abre a janela e BLOQUEIA até ela ser fechada. Devolve o modo usado: 'nativa', 'app' ou None (não abriu)."""
    try: _nativa(url, pasta_dados); return "nativa"
    except Exception as e:
        import traceback; traceback.print_exc(); motivo = f"{type(e).__name__}: {e}"
    exe = None if WIN else _app_navegador()
    if exe:
        perfil = os.path.join(pasta_dados or os.path.expanduser("~"), "perfil-janela-app"); os.makedirs(perfil, exist_ok=True)
        subprocess.Popen([exe, "--app=" + url, "--user-data-dir=" + perfil, "--no-first-run", "--no-default-browser-check", "--window-size=1440,920"]).wait()
        return "app"
    avisar("Não consegui abrir a janela do MOTRIZ.\n\nMotivo: " + motivo + ("\n\nInstale ou repare o Microsoft Edge WebView2 Runtime e abra o MOTRIZ de novo." if WIN else "\n\nInstale o pywebview com GTK ou Qt."))
    return None
def testar(url, limite_s=60):
    """Teste de fumaça: abre a janela nativa escondida, espera a tela carregar e fecha. Devolve (ok, detalhe)."""
    achado = {}
    def travou(): print(f"janela: FALHA (não carregou em {limite_s} s)", flush=True); os._exit(3)
    relogio = threading.Timer(limite_s, travou); relogio.daemon = True; relogio.start()
    def conferir(j):
        try:
            if j.events.loaded.wait(limite_s - 5): achado["titulo"] = j.evaluate_js("document.title")
        finally: j.destroy()
    try: _nativa(url, None, conferir, oculta=True)
    except Exception as e: return False, f"{type(e).__name__}: {e}"
    finally: relogio.cancel()
    return "MOTRIZ" in (achado.get("titulo") or ""), f"título: {achado.get('titulo')!r}"
