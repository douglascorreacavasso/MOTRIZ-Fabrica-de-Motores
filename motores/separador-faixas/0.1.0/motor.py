import numpy as np
from audio_core import decode,encode_f32
def executar(e,p):
    try:
        if type(e) is not dict or set(e)!={'audio','modo','corte_hz','autorizado'} or e['autorizado'] is not True:raise ValueError('entrada/autorizacao')
        x,sr,h=decode(e['audio']);mode=e['modo'];fc=e['corte_hz']
        if type(fc) not in (int,float) or not 100<=fc<=sr*.45:raise ValueError('corte')
        if mode=='canais' and x.shape[1]==2:
            a,b=x[:,0],x[:,1];res=np.stack([a,b],axis=1)-x;tracks={'esquerda':encode_f32(a),'direita':encode_f32(b)}
        elif mode=='mid_side' and x.shape[1]==2:
            a=(x[:,0]+x[:,1])*.5;b=(x[:,0]-x[:,1])*.5;res=np.stack([a+b,a-b],axis=1)-x;tracks={'mid':encode_f32(a),'side':encode_f32(b)}
        elif mode=='bandas' and x.shape[1]==1:
            z=x[:,0];sp=np.fft.rfft(z);f=np.fft.rfftfreq(len(z),1/sr);a=np.fft.irfft(sp*(f<fc),n=len(z)).astype(np.float32);b=z-a;res=a+b-z;tracks={'abaixo_corte':encode_f32(a),'acima_corte':encode_f32(b)}
        else:raise ValueError('modo/canais incompativeis; Demucs requer worker separado')
        return {'modo':mode,'pistas':tracks,'sr':sr,'frames':len(x),'sha_pcm':h,'residuo_rms':float(np.sqrt(np.mean(res*res))),'identidade_instrumental_confirmada':False,'separacao_semantica':False,'demucs_disponivel_via_worker':True}
    except (ValueError,TypeError,OverflowError,KeyError) as err:return {'erro':str(err)}

