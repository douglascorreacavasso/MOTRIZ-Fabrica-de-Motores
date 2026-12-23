"""Olho de Tela: in-memory RGB fixture composition, never captures screen.
Four CPU children, no cv2/guard mutation, no physical or semantic claims.
"""
import numpy as np
from heat_cpu import executar as heat
from layers_cpu import executar as layers
from contour_cpu import executar as contour
from image_cpu import executar as measure
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada'}
    h=heat(e);c=contour(e);l=layers(e)
    if any('erro' in x for x in (h,c,l)):return {'erro':'entrada rejeitada'}
    if c.get('estado')!='contorno_candidato' or l.get('estado')!='candidate_layers':return {'estado':'abster','screen_capture':False,'shape':h['shape'],'homologado':False}
    a=np.asarray(e['imagem']);m=np.asarray(l['mask'],bool);comp=np.asarray(l['composite'])
    if not np.array_equal(a[m],comp[m]):return {'erro':'foreground alterado'}
    r=measure({'original':e['imagem'],'reconstruida':l['composite']})
    if 'erro' in r:return {'erro':'medidor rejeitou'}
    return {'estado':'fixture_candidate','screen_capture':False,'homologado':False,'shape':h['shape'],'edge_peak':h['edge_peak'],'area':c['area'],'bbox':c['bbox'],'layer_mask_area':int(m.sum()),'foreground_preserved':True,'sample_count':l['amostras'],'delta_e_mean':r['delta_e_media'],'children':['heat','contour','layers','measure'],'scope':'provided_RGB_not_screen_capture'}
