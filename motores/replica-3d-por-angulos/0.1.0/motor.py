"""L2-06 visual hull voxel occupancy from supplied calibrated synthetic views; no inferred unseen geometry."""
import numpy as np
from contour_observation import observe_shape
from scan3d.reconstrucao import Vista,_carvar
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    try:
        views=e['vistas'];grid=np.asarray(e['pontos'],float)
        if not isinstance(views,list) or not 1<=len(views)<=6 or grid.ndim!=2 or grid.shape[1]!=3 or not 1<=len(grid)<=100000 or not np.isfinite(grid).all():return {'erro':'vistas/pontos inválidos'}
        vs=[]
        for view in views:
            im=np.asarray(view['imagem'])
            if im.ndim!=3 or im.shape[2]!=3 or min(im.shape[:2])<24 or max(im.shape[:2])>128 or not np.issubdtype(im.dtype,np.number) or not np.isfinite(im).all() or (im<0).any() or (im>255).any():return {'erro':'imagem RGB inválida'}
            # Explicit polygon supplied for synthetic calibration; does not infer depth/hidden surfaces.
            if not view.get('polygon'):return {'erro':'polígono explícito necessário'}
            m=observe_shape(im.astype(np.uint8),polygons=[view['polygon']])['mask']
            v=Vista(m,yaw=float(view['yaw']),pitch=float(view.get('pitch',0)))
            v.s=float(view['pixels_per_unit']);v.cu=float(view['cx']);v.cv=float(view['cy'])
            if not np.isfinite([v.s,v.cu,v.cv,v.yaw,v.pitch]).all() or v.s<=0:return {'erro':'calibracao invalida'}
            vs.append(v)
        occ=_carvar(vs,grid.astype(np.float32))
        return {'occupied':occ.astype(int).tolist(),'count':int(occ.sum()),'scope':'visual_hull_voxels_no_mesh_no_hidden_geometry'}
    except (TypeError,KeyError,ValueError) as x:return {'erro':str(x)}

