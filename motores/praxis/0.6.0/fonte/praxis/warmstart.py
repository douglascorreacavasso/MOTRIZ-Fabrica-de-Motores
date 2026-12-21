"""Fast first-feasible planning; always re-simulate memory, then cold fallback."""
from time import perf_counter
from .planner3d import candidates, evaluate


def first_feasible(scene, memory=None, budget=7):
    if type(budget) is not int or not 1<=budget<=7: raise ValueError('Orçamento 1–7')
    start=perf_counter(); attempts=[]; seen={}; hit=False
    def check(name, points):
        points=tuple(tuple(p) for p in points)
        if points not in seen:
            seen[points]=evaluate(scene,name,points); attempts.append(seen[points][0])
        return seen[points]
    def finish(row=None, episode=None):
        return dict(model='first-feasible-warm-v1',success=row is not None,best=row,episode=episode,
                    attempts=attempts,warm_hit=hit,seconds=perf_counter()-start)
    if memory is not None:
        route=memory.route(scene)
        if route is not None:
            row,ep=check('Memória revalidada',route)
            if row['success']:
                hit=True
                return finish(row,ep)
    # Failed cache can cost one extra validation, but does not reduce cold budget.
    for i,(name,points) in enumerate(candidates(scene)):
        if i>=budget: break
        row,ep=check(name,points)
        if row['success']: return finish(row,ep)
    return finish()
