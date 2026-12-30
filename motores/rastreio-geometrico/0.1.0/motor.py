"""L2-05 geometry from supplied virtual meshes, no capture/reconstruction."""
import numpy as np
from linhas import quinas,segmentos
from modelagem import Malha
from metric_rules_v18 import surface_boundaries
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    try:
        v=np.asarray(e['vertices'],float);f=np.asarray(e['faces'],int);labels=e['labels']
        if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not 3<=len(v)<=500 or not 1<=len(f)<=1000 or not np.isfinite(v).all() or np.any(f<0) or np.any(f>=len(v)) or len(labels)!=len(f):return {'erro':'malha inválida'}
        m=Malha(v,f);n,l=m.normais_faces()
        if (l<=1e-10).any():return {'erro':'triângulo degenerado'}
        q=quinas(m,angulo_min=35.)
        res=surface_boundaries(v,f,labels)
        out={'quinas':q.tolist(),'count':len(q),'label_boundaries':[list(x) for x in res['boundaries']],'boundary_length':res['boundary_length'],'open_edges':res['open_edges'],'nonmanifold_edges':res['nonmanifold_edges'],'scope':'geometria_fornecida_nao_reconstrucao'}
        if e.get('imagem') is not None:
            im=np.asarray(e['imagem'])
            if im.ndim!=2 or max(im.shape)>128 or not np.issubdtype(im.dtype,np.number) or not np.isfinite(im).all() or (im<0).any() or (im>255).any():return {'erro':'raster inválido'}
            out['segmentos_2d']=segmentos(im.astype(np.uint8)).tolist()
        return out
    except (ValueError,TypeError,KeyError):return {'erro':'malha/parâmetros inválidos'}

