"""Bridge to a private, relocatable scientific Python bundled with the installer.

The HTTP layer never accepts an executable path, shell command or module name.
The optional developer override is an environment variable of the launching process.
"""
import contextlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading

PROTOCOL=1
ENGINES=('pysr','pysindy','dowhy')
MAX_RESULT=32_000_000
_DLL_LOCK=threading.Lock()
# Keep at most one external scientific worker alive: Julia uses a shared app cache.
_WORKER_LOCK=threading.Lock()

class RuntimeUnavailable(RuntimeError):
    """Operational failure; the caller may choose an explicit NumPy fallback."""


def runtime_root():
    override=os.environ.get('HEUREKA_SCIENCE_RUNTIME')
    if override:return Path(override).expanduser().resolve()
    if getattr(sys,'frozen',False):return Path(sys.executable).resolve().parent/'science_runtime'
    return None


def _runtime_parts():
    root=runtime_root()
    if root is None:return None
    exe=root/('python.exe' if os.name=='nt' else 'python')
    entry=root/'worker'/'entry.py'
    manifest=root/'runtime.json'
    if not exe.is_file() or not entry.is_file() or not manifest.is_file():return None
    try:
        info=json.loads(manifest.read_text(encoding='utf-8'))
        if info.get('protocol')!=PROTOCOL or not isinstance(info.get('versions'),dict):return None
        if not all(isinstance(info['versions'].get(n),str) and info['versions'][n] for n in ENGINES):return None
    except (OSError,ValueError,TypeError):return None
    return root,exe,entry,info


def bundled_info():
    """Packaged metadata, not proof that any native algorithm has executed."""
    parts=_runtime_parts()
    if parts is None:return None
    _,_,_,info=parts
    return {'kind':'private-runtime','protocol':PROTOCOL,'versions':dict(info['versions']),
            'python_version':info.get('python_version','unknown'),
            'julia':'Runtime Julia preparado sob demanda; a primeira execução do PySR pode requerer internet.'}


def cache_root():
    root=os.environ.get('HEUREKA_NATIVE_CACHE')
    if root:return Path(root).expanduser().resolve()
    return Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local'/'share')))/'HEUREKA'/'science-cache-v1'


@contextlib.contextmanager
def _clean_dll_search():
    # PyInstaller sets a Windows DLL directory globally. Reset it only during
    # process creation; otherwise the private Python could see frozen DLLs.
    with _DLL_LOCK:
        if os.name=='nt' and getattr(sys,'frozen',False):
            import ctypes
            set_dir=ctypes.windll.kernel32.SetDllDirectoryW
            set_dir.argtypes=[ctypes.c_wchar_p]
            set_dir.restype=ctypes.c_int
            if not set_dir(None):raise RuntimeUnavailable('Não foi possível isolar as DLLs do worker')
            try:yield
            finally:set_dir(str(sys._MEIPASS))
        else:yield


def _kill_tree(process):
    if os.name=='nt':
        # taskkill uses a numeric PID; no shell interpolation.
        try:subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=10,check=False)
        except (OSError,subprocess.TimeoutExpired):pass
    else:
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    if process.poll() is None:process.kill()
    process.wait()


def invoke(payload,timeout):
    parts=_runtime_parts()
    if parts is None:raise RuntimeUnavailable('Runtime científico privado ausente ou incompatível')
    root,exe,entry,_=parts
    if not _WORKER_LOCK.acquire(timeout=min(float(timeout),30)):
        raise RuntimeUnavailable('Outro motor científico está em execução; tente novamente')
    try:
        cache=cache_root();cache.mkdir(parents=True,exist_ok=True)
        env=os.environ.copy()
        for name in ('PYTHONHOME','PYTHONPATH','PYTHON_JULIACALL_EXE','PYTHON_JULIACALL_PROJECT','PYTHON_JULIAPKG_EXE','JULIA_PROJECT','JULIA_LOAD_PATH','JULIA_PYTHONCALL_EXE','JULIA_PYTHONCALL_LIB'):
            env.pop(name,None)
        env['PYTHON_JULIAPKG_PROJECT']=str(cache/'project')
        env['JULIA_DEPOT_PATH']=str(cache/'depot')
        env['JULIA_NUM_THREADS']='1'
        env['OPENBLAS_NUM_THREADS']='1'
        env['OMP_NUM_THREADS']='1'
        env['MKL_NUM_THREADS']='1'
        # A caller's offline flag is respected; otherwise JuliaPkg may initialize on request.
        if 'LD_LIBRARY_PATH_ORIG' in env:env['LD_LIBRARY_PATH']=env['LD_LIBRARY_PATH_ORIG']
        elif getattr(sys,'frozen',False) and os.name!='nt':env.pop('LD_LIBRARY_PATH',None)
        with tempfile.TemporaryDirectory(prefix='heureka-native-') as d:
            tmp=Path(d);request=tmp/'request.json';result=tmp/'result.json';log=tmp/'worker.log'
            request.write_text(json.dumps({'protocol':PROTOCOL,**payload},allow_nan=False),encoding='utf-8')
            kwargs={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {'start_new_session':True}
            try:
                with log.open('wb') as stream, _clean_dll_search():
                    p=subprocess.Popen([str(exe),'-I',str(entry),str(request),str(result)],stdin=subprocess.DEVNULL,
                        stdout=stream,stderr=subprocess.STDOUT,cwd=str(tmp),env=env,**kwargs)
                try:p.wait(timeout=float(timeout))
                except subprocess.TimeoutExpired:
                    _kill_tree(p);raise RuntimeUnavailable(f'Tempo limite do runtime privado excedido ({timeout}s)')
                if p.returncode or not result.is_file():
                    raise RuntimeUnavailable(f'Worker privado terminou sem resposta válida (código {p.returncode})')
                if result.stat().st_size>MAX_RESULT:raise RuntimeUnavailable('Resposta do worker excedeu o limite')
                try:reply=json.loads(result.read_text(encoding='utf-8'))
                except (OSError,ValueError) as exc:raise RuntimeUnavailable('Resposta inválida do worker') from exc
                if not isinstance(reply,dict) or reply.get('protocol')!=PROTOCOL:raise RuntimeUnavailable('Protocolo de worker incompatível')
                if 'unavailable' in reply:raise RuntimeUnavailable(str(reply['unavailable'])[:1000])
                if 'error' in reply:raise ValueError(str(reply['error'])[:1000])
                if not isinstance(reply.get('result'),dict):raise RuntimeUnavailable('Resposta sem resultado')
                return reply['result']
            except OSError as exc:raise RuntimeUnavailable(f'Falha ao iniciar runtime privado: {exc}') from exc
    finally:_WORKER_LOCK.release()


def probe():
    return invoke({'action':'probe'},20)
