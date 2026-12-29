import numpy as np
from audio_core import decode,resample
def intervals(x,sr):
    hop=sr//100;lev=np.array([np.sqrt(np.mean(x[i:i+hop]**2)) for i in range(0,len(x),hop)])
    active=lev>max(.003,float(lev.max())*.10);runs=[];start=None
    for i,v in enumerate(active):
        if v and start is None:start=i
        elif not v and start is not None:
            if i-start>=3:runs.append((start*hop/sr,min(i*hop,len(x))/sr))
            start=None
    if start is not None and len(active)-start>=3:runs.append((start*hop/sr,len(x)/sr))
    return runs
def executar(e,p):
    try:
        if type(e) is not dict or set(e)!={'referencia','candidato','autorizado'} or e['autorizado'] is not True:raise ValueError('entrada/autorizacao')
        a,sa,ha=decode(e['referencia']);b,sb,hb=decode(e['candidato']);sr=8000
        x=resample(a.mean(1),sa,sr);y=resample(b.mean(1),sb,sr);u=intervals(x,sr);v=intervals(y,sr)
        if not u or not v:return {'status':'atividade_insuficiente','sha_ref':ha,'sha_candidato':hb,'fonemas_confirmados':False}
        # compare global onset and inter-burst timing, no phonetic inference
        dt=abs(v[0][0]-u[0][0]);off=abs(v[-1][1]-u[-1][1]);length_delta=abs(len(y)/sr-len(x)/sr)
        count_delta=abs(len(u)-len(v));du=sum(b-a for a,b in u);dv=sum(b-a for a,b in v)
        status='temporizacao_proxima' if dt<=.08 and off<=.12 and length_delta<=.12 and count_delta==0 and abs(du-dv)<=.12 else 'temporizacao_distante'
        return {'status':status,'sha_ref':ha,'sha_candidato':hb,'duracao_ref_s':len(x)/sr,'duracao_candidato_s':len(y)/sr,'erro_inicio_s':round(dt,6),'erro_final_s':round(off,6),'erro_duracao_s':round(length_delta,6),'janelas_ref':u,'janelas_candidato':v,'delta_contagens':count_delta,'delta_atividade_s':round(abs(du-dv),6),'fonemas_confirmados':False,'marcacao':'atividade_energetica_nao_vad'}
    except (ValueError,TypeError,OverflowError,KeyError) as err:return {'erro':str(err)}

