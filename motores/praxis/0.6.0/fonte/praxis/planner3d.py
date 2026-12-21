"""Bounded candidate search with replay validation in the experimental simulator.
Not MoveIt, a complete planner, or a continuous collision proof for the links.
"""
from dataclasses import replace
from math import hypot
from .physics3d import simulate, dist


def candidates(s):
    yield 'Direta', ()
    a,b=s.source,s.target
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=hypot(dx,dy)
    if length<1e-8: return
    nx,ny=-dy/length,dx/length
    for offset in (.14,-.14,.25,-.25,.36,-.36):
        yield f'Desvio {offset:+.2f} m', tuple((a[0]+dx*t+nx*offset,a[1]+dy*t+ny*offset,s.height) for t in (.25,.75))


def evaluate(s, name, points):
    try:
        episode=simulate(s,points)
    except ValueError as e:
        return dict(strategy=name,waypoints=points,success=False,reason=str(e),score=None),None
    m=episode['metrics']
    path=[(s.source[0],s.source[1],s.height),*points,(s.target[0],s.target[1],s.height)]
    length=sum(dist(a,b) for a,b in zip(path,path[1:]))
    # Lower is better; failure is never a candidate for reuse.
    score=length + .05*m['steps']*m['dt_s'] + 10*m['error_m']
    row=dict(strategy=name,waypoints=points,success=episode['success'],reason=episode['reason'],score=score if episode['success'] else None,path_m=length,metrics=m)
    return row,episode


def search(s, extra=(), budget=7):
    if not isinstance(budget,int) or not 1<=budget<=8: raise ValueError('Orçamento deve estar entre 1 e 8')
    rows=[]; best=None; ep=None
    seen=set()
    for name,points in [*extra,*candidates(s)]:
        points=tuple(tuple(p) for p in points)
        if points in seen: continue
        seen.add(points)
        row,e=evaluate(s,name,points); rows.append(row)
        if row['success'] and (best is None or row['score']<best['score']): best,ep=row,e
        if len(rows)>=budget: break
    return dict(model='bounded-route-search-v1',success=best is not None,attempts=rows,best=best,episode=ep)
