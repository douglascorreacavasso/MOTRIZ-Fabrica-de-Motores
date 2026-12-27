"""Janela própria do MOTRIZ: programa local, sem navegador e sem janela preta.
Windows: só a janela nativa (pywebview + WebView2). Se ela falhar, mostra um aviso e grava o motivo no registro; nunca abre navegador.
Linux/macOS: janela nativa (GTK/Qt ou WebKit); sem ela, Chrome/Edge em modo app."""
# Janela do Windows • infraestrutura Codex, 27/12/2026
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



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
