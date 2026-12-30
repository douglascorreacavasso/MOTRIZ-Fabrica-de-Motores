"""L2-04 single supplied geometric shape contour, no real image capture."""
import numpy as np
from iris.core import automatic
from contorno import contorno_em_nos
from regioes3d import regions
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    a=np.asarray(e.get('imagem'))
    if a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16 or max(a.shape[:2])>128 or not np.issubdtype(a.dtype,np.number) or not np.isfinite(a).all() or (a<0).any() or (a>255).any() or (a!=np.floor(a)).any():return {'erro':'imagem RGB inteira 16–128'}
    a=a.astype(np.uint8);regs=automatic(a,min_area=16)
    if not regs:return {'estado':'sem_objeto','contorno':[],'nos':[],'shares':None}
    mask=regs[0].mask;curve,nodes=contorno_em_nos(mask)
    r={'estado':'contorno_candidato','contorno':curve,'nos':nodes,'area':int(mask.sum()),'bbox':regs[0].metadata()['bbox_xyxy'],'shares':None}
    if e.get('depth') is not None:
        try:
            z=np.asarray(e['depth'],dtype=float)
            lab,rows=regions(np.where(mask,255,127).astype(np.uint8),z,jump=.08,min_area=16,metric=True)
            r['shares']=rows;r['depth_source']='provided_not_inferred'
        except ValueError as ex:return {'erro':str(ex)}
    return r

