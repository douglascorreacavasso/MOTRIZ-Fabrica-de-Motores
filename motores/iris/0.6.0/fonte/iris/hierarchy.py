"""Geometric containment graph for candidate masks, not semantic part recognition."""
import numpy as np
from .core import Region


def containment(regions, threshold=.95):
    if not .5 < threshold <= 1:
        raise ValueError('Limiar de contenção deve estar em (0,5; 1]')
    rs=list(regions)
    if len(rs)>64:
        raise ValueError('Limite de 64 regiões para hierarquia')
    if len({r.object_id for r in rs})!=len(rs):
        raise ValueError('IDs de região duplicados')
    if rs and any(r.mask.shape != rs[0].mask.shape for r in rs):
        raise ValueError('Dimensões divergentes')
    areas={r.object_id:int(r.mask.sum()) for r in rs}
    nodes=[]
    for r in rs:
        area=areas[r.object_id]; candidates=[]
        if area:
            for parent in rs:
                pa=areas[parent.object_id]
                if pa<=area: continue
                ratio=np.count_nonzero(r.mask & parent.mask)/area
                if ratio>=threshold:
                    candidates.append((pa,-ratio,parent.object_id))
        best=min(candidates) if candidates else None
        nodes.append({'object_id':r.object_id,'parent_id':best[2] if best else None,
                      'containment_ratio':-best[1] if best else None,'area':area})
    return nodes
