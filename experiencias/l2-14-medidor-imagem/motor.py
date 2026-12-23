"""L2-14 synthetic image comparison: region, Lab colour, supplied synthetic text."""
import numpy as np
from comparar_capturas import _medir
from cis_cor_texto import _lab,ciede2000,_dice
from nitidez3d import sharpness
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    a=np.asarray(e.get('original'));b=np.asarray(e.get('reconstruida'))
    if a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16 or max(a.shape[:2])>128:return {'erro':'mesmas dimensoes RGB 16–128'}
    for q in (a,b):
        if not np.issubdtype(q.dtype,np.number) or not np.isfinite(q).all() or (q<0).any() or (q>255).any() or (q!=np.floor(q)).any():return {'erro':'RGB inteiros invalidos'}
    a=a.astype(np.uint8);b=b.astype(np.uint8);d,_=_medir(a.astype(np.int16),b.astype(np.int16))
    # CIS _lab expects BGR, explicit RGB->BGR.
    de=ciede2000(_lab(a[:,:,::-1]),_lab(b[:,:,::-1]))
    out={'mae':d['mae_rgb_0_255'],'regioes':d['regioes'],'delta_e_media':float(np.mean(de)),'delta_e_max':float(np.max(de)),
         'sharpness_original':sharpness(a),'sharpness_reconstruida':sharpness(b),'dice_texto':None,'scope':'comparacao_visual_e_texto_fornecido_nao_ocr'}
    if 'text_original' in e or 'text_candidate' in e:
        x=e.get('text_original');y=e.get('text_candidate')
        if not isinstance(x,str) or not isinstance(y,str) or max(len(x),len(y))>1000:return {'erro':'textos sintéticos fornecidos inválidos'}
        out['dice_texto']=_dice(x,y)
    return out

