"""L2-10 acoustic features for explicitly synthetic non-speech signals only."""
import numpy as np
from sinal_fonemas import quadros,alinhar_quadros
from sinal_entonacao import curvas
def executar(e,p=None):
    if not isinstance(e,dict) or e.get('origem')!='sintetica':return {'erro':'apenas sinal sintético declarado'}
    x=np.asarray(e.get('signal'),dtype=float)
    if x.ndim!=1 or not 1<=x.size<=32000 or not np.isfinite(x).all() or np.max(abs(x))>1:return {'erro':'sinal 16kHz normalizado inválido'}
    mf,en,f0=quadros(x);c,ref=curvas(x)
    out={'frames':int(len(en)),'mfcc':mf.tolist(),'energy_db':en.tolist(),'f0_hz':f0.tolist(),'pitch_curves':c,'reference_hz':ref,'phoneme_recognition':None,'scope':'synthetic_acoustic_features_not_recognition'}
    if 'labels' in e:
        lab=e['labels']
        if not isinstance(lab,list) or any(not isinstance(t,list) or len(t)!=2 or not isinstance(t[0],str) or type(t[1]) not in (int,float) or not np.isfinite(t[1]) or t[1]<0 for t in lab) or any(a[1]>=b[1] for a,b in zip(lab,lab[1:])):return {'erro':'rótulos sintéticos ordenados esperados'}
        out['aligned_supplied_labels']=alinhar_quadros(len(en),lab).tolist()
    return out

