"""JANUS 0.1.1 candidate: evidence-aware comparison, preserving baseline."""
from janus_base import executar as old
def executar(e,p=None):
    base=old(e,p)
    if not isinstance(e,dict) or 'visual_evidence' not in e or 'erro' in base:return base
    v=e['visual_evidence']
    keys=('changed_pixels','edge_changed','contour_count')
    if not isinstance(v,dict) or any(type(v.get(k)) is not int or not 0<=v[k]<=16384 for k in keys):return {'erro':'evidencia visual invalida'}
    return {**base,'visual_evidence':{k:v[k] for k in keys},'visual_review':bool(base['total'] or v['changed_pixels'] or v['edge_changed']),'visual_state':'direto_parcial','homologado':False}
