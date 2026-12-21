"""Process-isolated batch evaluation. No database writes inside workers."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from time import perf_counter
import os
from .planner3d import search


def worker(scene):
    r=search(scene)
    return dict(pid=os.getpid(), success=r['success'], best=r['best'], attempts=len(r['attempts']))


def batch(scenes, workers=4, parallel=True):
    scenes=list(scenes)
    if type(workers) is not int or not 1<=workers<=4 or not 1<=len(scenes)<=64:
        raise ValueError('Use 1–4 processos e 1–64 cenas')
    start=perf_counter()
    if parallel:
        with ProcessPoolExecutor(max_workers=workers, mp_context=get_context('spawn')) as pool:
            rows=list(pool.map(worker,scenes,chunksize=1))
    else:
        rows=list(map(worker,scenes))
    return dict(seconds=perf_counter()-start, pids=sorted({r['pid'] for r in rows}), rows=rows)
