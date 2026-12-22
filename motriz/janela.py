"""Janela própria do MOTRIZ (programa local, não página no navegador).
Ordem: 1) janela nativa (pywebview: WebView2 no Windows, WebKit no macOS, GTK/Qt no Linux);
2) Edge/Chrome/Chromium em modo app (janela sem barra de navegador, perfil separado);
3) navegador padrão (último recurso, avisa no console)."""
import os, sys, shutil, subprocess, webbrowser
def _app_navegador():
    if sys.platform.startswith("win"):
        c = [os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"), os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
             os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"), os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")]
        return next((x for x in c if os.path.isfile(x)), None)
    if sys.platform == "darwin":
        c = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Chromium.app/Contents/MacOS/Chromium"]
        return next((x for x in c if os.path.isfile(x)), None)
    return next((shutil.which(x) for x in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser") if shutil.which(x)), None)
def abrir(url, titulo="MOTRIZ · Fábrica de Motores", pasta_dados=None, icone=None):
    """Abre a janela e BLOQUEIA até ela ser fechada (quando dá para saber). Devolve o modo usado."""
    try:
        import webview  # pywebview
        webview.create_window(titulo, url, width=1440, height=920, min_size=(1100, 700))
        try: webview.start(icon=icone) if icone else webview.start()
        except TypeError: webview.start()
        return "nativa"
    except Exception as e:
        motivo = f"{type(e).__name__}: {e}"
    exe = _app_navegador()
    if exe:
        perfil = os.path.join(pasta_dados or os.path.expanduser("~"), "perfil-janela"); os.makedirs(perfil, exist_ok=True)
        p = subprocess.Popen([exe, "--app=" + url, "--user-data-dir=" + perfil, "--no-first-run", "--no-default-browser-check", "--window-size=1440,920"])
        p.wait()  # com perfil próprio, o processo vive enquanto a janela estiver aberta
        return "app"
    print(f"Janela nativa indisponível ({motivo}) e nenhum Edge/Chrome encontrado: abrindo no navegador padrão.")
    webbrowser.open(url); return "navegador"
