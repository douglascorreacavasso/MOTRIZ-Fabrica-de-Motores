"""Native pure geometry of supplied virtual meshes; binary raster fixture lines only."""
import numpy as np
from mesh_puros import Malha,quinas,surface_boundaries
def runs(line,minlen=4):
    edges=np.flatnonzero(np.diff(np.r_[False,line,False].astype(int)))
    return [(int(a),int(b-1)) for a,b in zip(edges[::2],edges[1::2]) if b-a>=minlen]
def segments(im):
    m=np.asarray(im)
    if m.ndim!=2 or not 8<=min(m.shape) or max(m.shape)>128 or not np.isin(m,[0,255]).all():raise ValueError('binary orthogonal fixture')
    m=m>0;out=[]
    for y,row in enumerate(m):
        out.extend([a,y,b,y] for a,b in runs(row))
    for x,col in enumerate(m.T):
        out.extend([x,a,x,b] for a,b in runs(col))
    if len(out)>128:raise ValueError('line budget')
    return out
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    try:
        v=np.asarray(e['vertices'],float);f=np.asarray(e['faces']);labels=e['labels']
        if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or f.dtype.kind not in 'iu' or not 3<=len(v)<=500 or not 1<=len(f)<=1000 or not np.isfinite(v).all() or np.max(abs(v))>1e6 or np.any(f<0) or np.any(f>=len(v)) or not isinstance(labels,list) or len(labels)!=len(f) or any(type(x) not in (int,str) for x in labels):return {'erro':'malha invalida'}
        m=Malha(v,f);n,l=m.normais_faces()
        if (l<=1e-10).any():return {'erro':'triangulo degenerado'}
        res=surface_boundaries(v,f,labels)
        if res['nonmanifold_edges']:return {'estado':'abster','reason':'nonmanifold_edges','nonmanifold_edges':res['nonmanifold_edges']}
        q=quinas(m,angulo_min=35.)
        out={'quinas':q.tolist(),'count':len(q),'label_boundaries':[list(x) for x in res['boundaries']],'boundary_length':res['boundary_length'],'open_edges':res['open_edges'],'nonmanifold_edges':res['nonmanifold_edges'],'scope':'geometria_fornecida_nao_reconstrucao'}
        if e.get('imagem') is not None:
            out['segmentos_2d']=segments(e['imagem']);out['raster_scope']='binary_orthogonal_runs_not_lsd'
        return out
    except (ValueError,TypeError,KeyError,OverflowError):return {'erro':'malha/parametros invalidos'}

