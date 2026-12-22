"""Adaptador gerado pelo MOTRIZ: expõe segment_distance() de V0.6\praxis\physics3d.py (PRÁXIS — Motor de Manipulação e Aprendizado Motor) como motor."""

# --- guarda do MOTRIZ: este motor roda sem poder gravar/apagar arquivos, abrir processos ou usar a rede ---
import sys as _s
_s.dont_write_bytecode = True
_BLOQ = ("os.remove", "os.rmdir", "os.rename", "os.replace", "os.mkdir", "os.makedirs", "os.chmod", "os.chown", "os.link", "os.symlink",
         "os.truncate", "os.utime", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.startfile", "os.kill", "os.fork",
         "shutil.rmtree", "shutil.move", "shutil.copyfile", "shutil.make_archive", "subprocess.Popen", "_winapi.CreateProcess",
         "socket.connect", "socket.bind", "socket.sendto", "socket.getaddrinfo", "urllib.Request", "ctypes.dlopen", "winreg.", "webbrowser.open")
def _guarda(ev, args):
    if ev == "open":
        modo = args[1] if len(args) > 1 else "r"; flags = args[2] if len(args) > 2 else 0
        if (isinstance(modo, str) and any(c in modo for c in "wax+")) or (isinstance(flags, int) and flags & 0o3 or (isinstance(flags, int) and flags & 0o100)):
            raise PermissionError("bloqueado pelo MOTRIZ: gravar arquivo")
    elif ev.startswith(_BLOQ): raise PermissionError("bloqueado pelo MOTRIZ: " + ev)
_s.addaudithook(_guarda)
# --- fim da guarda ---
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *['fonte']))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    faltam = [k for k in ['p', 'a', 'b'] if entrada.get(k) is None]
    if faltam: return {"erro": "faltam entradas: " + ", ".join(faltam)}
    for k, t in {'p': 'lista_numeros', 'a': 'lista_numeros', 'b': 'lista_numeros'}.items():
        v = entrada.get(k)
        if v is None: continue
        ok = {"numero": isinstance(v, (int, float)) and not isinstance(v, bool), "texto": isinstance(v, str), "lista": isinstance(v, list),
              "lista_numeros": isinstance(v, list) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v),
              "objeto": isinstance(v, dict), "booleano": isinstance(v, bool)}.get(t, True)
        if not ok: return {"erro": f"entrada '{k}' precisa ser {t}"}
    try:
        import importlib
        alvo = importlib.import_module('physics3d')
        return {"resultado": alvo.segment_distance(**entrada)}
    except Exception as x:
        return {"erro": f"{type(x).__name__}: {x}"}
