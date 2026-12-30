"""L2-12 ORFEU measurement for declared synthetic signals only."""
import numpy as np
from orfeu_sinal import describe
def executar(e,p=None):
    if not isinstance(e,dict) or e.get('origem')!='sintetica':return {'erro':'origem sintética exigida'}
    a=np.asarray(e.get('signal'),float)
    if a.ndim!=1 or not 1<=a.size<=64000 or not np.isfinite(a).all() or np.max(abs(a))>1:return {'erro':'sinal normalizado mono 16kHz inválido'}
    try:d=describe(a)
    except ValueError as ex:return {'estado':'abster','reason':str(ex)}
    return {'estado':'medido','duracao_s':d['duracao'],'pico':d['pico'],'rms':d['rms'],'quadros':len(d['active']),
      'flux':d['flux'].tolist(),'active':d['active'].astype(int).tolist(),'chroma':d['chroma'].tolist(),'scope':'synthetic_audio_measurements_no_identity'}

