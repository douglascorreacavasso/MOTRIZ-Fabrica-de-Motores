"""Janela própria do MOTRIZ: programa local, sem navegador e sem janela preta.
Windows: só a janela nativa (pywebview + WebView2). Se ela falhar, mostra um aviso e grava o motivo no registro; nunca abre navegador.
Linux/macOS: janela nativa (GTK/Qt ou WebKit); sem ela, Chrome/Edge em modo app."""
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
    if WIN:
        from .janela_integrada import ControlesJanela
        controles = ControlesJanela()
        _principal = webview.create_window(TITULO, url, width=1440, height=920, min_size=(1100, 700), hidden=oculta,
                                           frameless=True, easy_drag=False, js_api=controles, background_color='#100d0b')
        controles._bind(_principal)
    else:
        _principal = webview.create_window(TITULO, url, width=1440, height=920, min_size=(1100, 700), hidden=oculta)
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
