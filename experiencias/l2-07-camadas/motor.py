"""L2-07 candidate CPU layered appearance, no semantic reconstruction."""
import numpy as np
from iris.core import automatic
from background_v14 import background
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    a=np.asarray(e.get('imagem'))
    if a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16 or max(a.shape[:2])>128 or not np.issubdtype(a.dtype,np.number) or not np.isfinite(a).all() or (a<0).any() or (a>255).any() or (a!=np.floor(a)).any():return {'erro':'imagem RGB valida'}
    a=a.astype(np.uint8);regs=automatic(a,min_area=30)
    if not regs:return {'estado':'abster','reason':'sem_foreground'}
    m=regs[0].mask
    try:
        est=background(a.astype(np.float32)/255,m)
        pred=np.round(est['rgb']*255).astype(np.uint8);out=np.where(m[:,:,None],a,pred)
        return {'estado':'candidate_layers','mask':m.astype(int).tolist(),'fundo_estimado':pred.tolist(),'composite':out.tolist(),'amostras':est['sample_count'],'residuo':est['median_residual'],'scope':'quadratic_background_estimate_not_hidden_object'}
    except ValueError as ex:return {'estado':'abster','reason':str(ex)}

