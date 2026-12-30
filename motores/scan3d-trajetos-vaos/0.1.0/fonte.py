"""Conservative SCAN3D candidate: reorder isolated gap-fill paths without adding segments.
Pure algorithm, no file/hardware operations, original implementation. Distances in mm.
"""
import math
from collections import Counter

MAX_PATHS=512
MAX_POINTS=50000

def _q(p):
    return tuple(round(float(v),3) for v in p[:2])

def _d(a,b):
    return math.hypot(float(a[0])-float(b[0]),float(a[1])-float(b[1]))

def _valid_path(p):
    return len(p)>=2 and all(len(v)==3 and all(math.isfinite(float(x)) for x in v) and float(v[2])>0 for v in p)

def _reversible(p):
    # Variable-width emitter discards zero length without advancing its width state.
    # Do not reverse such paths: the emitted extrusion then could change.
    return p[0]!=p[-1] and all(_d(_q(a),_q(b))>=.001 for a,b in zip(p,p[1:]))

def _edges(paths):
    # Undirected exact endpoints + widths, with multiplicity. No new line, no deleted line.
    return Counter(tuple(sorted((tuple(a),tuple(b)))) for p in paths for a,b in zip(p,p[1:]))

def _last_xy(path):
    # Match the emitter's last actually advanced point, not a dropped tiny segment.
    prev=_q(path[0])
    for p in path[1:]:
        q=_q(p)
        if _d(prev,q)>=.001:prev=q
    return prev

def _transition_pairs(paths,prev,following):
    pairs=[(_last_xy(a),b[0]) for a,b in zip(paths,paths[1:])]
    if prev is not None and paths:pairs.insert(0,(_q(prev),paths[0][0]))
    if following is not None and paths:pairs.append((_last_xy(paths[-1]),following))
    return pairs

def _cost(paths,prev,following,minimum):
    distances=[_d(a,b) for a,b in _transition_pairs(paths,prev,following)]
    return sum(d>=minimum for d in distances if d>.001),sum(d for d in distances if d>.001)

def _safe_transitions(paths,prev,following):
    # Existing emitter omits G0 below 1um. If quantized points differ, it would
    # deposit from previous actual XY rather than the new path's first point.
    return all(_d(a,b)>.001 or tuple(a)==_q(b) for a,b in _transition_pairs(paths,prev,following))

def optimize_gaps(paths,previous=None,following=None,minimum=2.0):
    """Preserve exact multiset of segments+width. Reorder only a contiguous gap group.
    Closed loops, paths with rounded duplicate vertices, huge groups remain untouched.
    Return original group if either travel or threshold-crossings regresses.
    """
    if not 2<=len(paths)<=MAX_PATHS or sum(map(len,paths))>MAX_POINTS or not all(map(_valid_path,paths)):
        return paths
    rev=[_reversible(p) for p in paths]
    if not all(rev) or not _safe_transitions(paths,previous,following):return paths
    left=set(range(len(paths)));out=[]
    pt=previous if previous is not None else paths[0][0]
    # Greedy nearest endpoint; identical endpoint+width first. Avoid joining a closed loop or uncertain path.
    while left:
        candidates=[]
        for i in left:
            p=paths[i]
            for flipped in (False,True) if rev[i] else (False,):
                target=p[-1] if flipped else p[0]
                same=bool(out and tuple(out[-1][-1])==tuple(target) and rev[i] and _reversible(out[-1]))
                candidates.append((0 if same else 1,_d(pt,target),i,flipped))
        _,_,i,flip=min(candidates)
        left.remove(i)
        p=list(reversed(paths[i])) if flip else list(paths[i])
        # Shared original coordinate and width, exact: skip repeated junction point only.
        # Never create a connector across a gap or modify the width at a junction.
        if out and tuple(out[-1][-1])==tuple(p[0]) and rev[i] and _reversible(out[-1]) and tuple(out[-1][0])!=tuple(p[-1]):
            out[-1].extend(p[1:])
        else:out.append(p)
        pt=p[-1]
    original=_cost(paths,previous,following,minimum)
    candidate=_cost(out,previous,following,minimum)
    if candidate[0]>original[0] or candidate[1]>original[1]+1e-9 or _edges(paths)!=_edges(out) or not _safe_transitions(out,previous,following):
        return paths
    return out

def optimize_layers(layers,minimum=2.0):
    """Only gap-fill paths; preserve all other paths, order, seam, layer and metadata."""
    result=[];previous=None
    for c in layers:
        out=[]; paths=c["caminhos"]; i=0
        while i<len(paths):
            tipo,p=paths[i]
            if tipo!="vao":
                out.append(paths[i])
                if len(p)>=2:previous=_last_xy(p)
                i+=1
                continue
            j=i+1
            while j<len(paths) and paths[j][0]=="vao":j+=1
            following=paths[j][1][0] if j<len(paths) and paths[j][1] else None
            group=optimize_gaps([q for _,q in paths[i:j]],previous,following,minimum)
            out.extend(("vao",q) for q in group)
            if group and len(group[-1])>=2:previous=_last_xy(group[-1])
            i=j
        result.append(dict(c,caminhos=out))
    return result
