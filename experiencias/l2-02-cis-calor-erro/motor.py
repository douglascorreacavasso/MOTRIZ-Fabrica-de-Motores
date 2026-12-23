"""L2-02 CIS exact aligned image differences. Offline supplied synthetic arrays."""
import numpy as np
from comparar_capturas import _medir
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {'erro':'entrada precisa ser objeto'}
    a=np.asarray(entrada.get('original'));b=np.asarray(entrada.get('reconstruida'))
    if a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or not 1<=min(a.shape[:2])<=128 or max(a.shape[:2])>128:return {'erro':'RGB alinhadas, mesmas dimensões, máximo 128'}
    for x in (a,b):
        if not np.issubdtype(x.dtype,np.number) or not np.isfinite(x).all() or (x<0).any() or (x>255).any() or (x!=np.floor(x)).any():return {'erro':'RGB inteiros 0–255'}
    d,m=_medir(a.astype(np.int16),b.astype(np.int16));d['mapa_erro']=m.astype(int).tolist();return d

