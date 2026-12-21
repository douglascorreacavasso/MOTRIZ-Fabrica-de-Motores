"""Strict JSON protocol for the independently packaged scientific interpreter."""
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import sys
from .native_runtime import PROTOCOL,ENGINES


def main(request_path,result_path):
    from .engines import prepare,_native,NATIVE
    try:
        if Path(request_path).stat().st_size>8_000_000:raise ValueError('Entrada do worker excede o limite')
        req=json.loads(Path(request_path).read_text(encoding='utf-8'))
        if not isinstance(req,dict) or req.get('protocol')!=PROTOCOL:raise ValueError('Protocolo incompatível')
        if req.get('action')=='probe':
            versions={}
            for name in ENGINES:
                try:versions[name]=importlib.metadata.version(name) if importlib.util.find_spec(name) else None
                except importlib.metadata.PackageNotFoundError:versions[name]=None
            r={'versions':versions,'python_version':sys.version.split()[0]}
        elif req.get('action')=='execute':
            task=req['task'];data=prepare(task,req['data'])
            try:r=_native(task,data)
            except (OSError,ImportError) as exc:
                raise _Operational(f'{type(exc).__name__}: {exc}') from exc
            except RuntimeError as exc:
                # Julia startup/runtime errors are operational; causal identification
                # failures remain scientific errors and are never hidden by OLS.
                if task=='causal':raise
                raise _Operational(f'{type(exc).__name__}: {exc}') from exc
            r['version']=importlib.metadata.version(NATIVE[task])
            r['runtime']='private-science'
        else:raise ValueError('Ação não reconhecida')
        envelope={'protocol':PROTOCOL,'result':r}
        raw=json.dumps(envelope,ensure_ascii=False,allow_nan=False)
    except (_Operational,ImportError,OSError) as exc:
        raw=json.dumps({'protocol':PROTOCOL,'unavailable':str(exc)[:1000]},ensure_ascii=False)
    except Exception as exc:
        raw=json.dumps({'protocol':PROTOCOL,'error':f'{type(exc).__name__}: {str(exc)[:1000]}'},ensure_ascii=False)
    Path(result_path).write_text(raw,encoding='utf-8')


class _Operational(RuntimeError):pass
