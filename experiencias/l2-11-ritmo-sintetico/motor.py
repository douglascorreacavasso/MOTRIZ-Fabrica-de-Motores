"""L2-11 temporal measurement of synthetic non-speech pulses only."""
import numpy as np
from sinal_entonacao import frases
from orfeu_sinal import describe,compare
def executar(e,p=None):
    if not isinstance(e,dict) or e.get('origem')!='sintetica':return {'erro':'origem sintética exigida'}
    x=np.asarray(e.get('signal'),float)
    if x.ndim!=1 or not 1<=x.size<=64000 or not np.isfinite(x).all() or np.max(abs(x))>1:return {'erro':'sinal inválido'}
    cuts,en,f0=frases(x)
    out={'bursts_s':[[a*.01,b*.01] for a,b in cuts],'scope':'synthetic_pulse_timing_not_speech','comparison':None}
    try:
        d=describe(x);out['duration_s']=d['duracao'];out['rms']=d['rms']
        if 'reference' in e:
            y=np.asarray(e['reference'],float)
            if y.ndim!=1 or y.size>64000 or not np.isfinite(y).all() or np.max(abs(y))>1:return {'erro':'referencia inválida'}
            out['comparison']=compare(describe(y),d)
        out['estado']='measured'
    except ValueError:out['estado']='abster'
    return out

