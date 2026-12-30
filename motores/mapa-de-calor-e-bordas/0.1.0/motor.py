"""L2-01 candidate: maps evidence, not semantic classification or surveillance."""
import numpy as np,cv2
from ota.surface_observation import inspect_surface
from ota.qualidade3d import assess,EDGE
from nitidez3d import sharpness
from iris.core import attention
def executar(entrada,parametros=None):
    parametros=parametros or {}
    im=np.asarray(entrada.get('imagem'))
    if im.ndim!=3 or im.shape[2]!=3 or not 16<=min(im.shape[:2]) or max(im.shape[:2])>128 or not np.issubdtype(im.dtype,np.number) or not np.isfinite(im).all() or (im<0).any() or (im>255).any() or (im!=np.floor(im)).any():return {'erro':'Imagem RGB 16–128, inteiros 0–255'}
    im=im.astype(np.uint8); gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY).astype(np.float32)
    # Own normalized gradient map; source OTA heat remains independent.
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=3)
    mag=np.hypot(gx,gy); peak=float(mag.max());edge=mag/peak if peak>1e-7 else np.zeros_like(mag)
    heat=attention(im)
    resp={'heat':np.round(heat,5).tolist(),'edge':np.round(edge,5).tolist(),'shape':list(heat.shape),'sharpness':sharpness(im),'edge_peak':peak,'depth_edge_count':None,'mode':'visual_evidence_not_semantic'}
    if entrada.get('roi_confirmado') is True:
        _,meta=inspect_surface(im,entrada.get('roi') or [0,0,im.shape[1],im.shape[0]],confirmed=True)
        resp['orientation']=meta
    if entrada.get('depth') is not None:
        try:r=assess(im,np.asarray(entrada['depth'],dtype=float))
        except ValueError as e:return {'erro':str(e)}
        resp['depth_edge_count']=int(np.count_nonzero(r['flags']&EDGE));resp['depth_source']='provided_fixture_not_inferred'
    return resp

