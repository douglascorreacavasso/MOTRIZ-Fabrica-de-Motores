"""JANUS 0.1.2: actual CPU visual children composed in guarded candidate.
Legacy box comparison preserved; supplied RGB arrays only; no screen/camera.
"""
import numpy as np
from janus_011 import executar as old
from heat_cpu import executar as heat
from contour_cpu import executar as contour
from cis_math import _medir
def executar(e,p=None):
    if not isinstance(e,dict) or 'visual_pair' not in e:return old(e,p)
    v=e['visual_pair']
    if not isinstance(v,dict):return {'erro':'visual_pair objeto'}
    a=np.asarray(v.get('original'));b=np.asarray(v.get('copia'))
    if a.shape!=b.shape:return {'erro':'imagens desalinhadas'}
    images=[v.get('original'),v.get('copia')]
    h=[heat({'imagem':x}) for x in images];c=[contour({'imagem':x}) for x in images]
    if any('erro' in q for q in h+c):return {'erro':'imagem rejeitada'}
    if any(q.get('estado')!='contorno_candidato' for q in c):return {'estado':'abster_contorno','homologado':False}
    d,m=_medir(a.astype(np.int16),b.astype(np.int16))
    ev={'changed_pixels':int(np.count_nonzero(m)),'edge_changed':int(np.count_nonzero(abs(np.asarray(h[0]['edge'])-np.asarray(h[1]['edge']))>.01)),'contour_count':2}
    out=old({'original':[{'id':'shape','caixa':c[0]['bbox']}],'copia':[{'id':'shape','caixa':c[1]['bbox']}],'visual_evidence':ev},p)
    return {**out,'visual_state':'cpu_children_native_candidate','screen_capture':False}
