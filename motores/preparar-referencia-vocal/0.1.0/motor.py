import base64,hashlib,math
import numpy as np
from audio_core import decode
def executar(e,p):
    try:
        if type(e) is not dict or set(e)!={'audio','autorizado','max_gain_db'} or e['autorizado'] is not True:raise ValueError('entrada/autorizacao')
        x,sr,h=decode(e['audio']);cap=e['max_gain_db']
        if type(cap) not in (int,float) or not math.isfinite(cap) or not 0<=cap<=12:raise ValueError('gain cap')
        y=x.mean(axis=1);n=max(1,sr//100);frames=np.array([np.sqrt(np.mean(y[i:i+n]**2)) for i in range(0,len(y),n)])
        peak=float(np.max(np.abs(y)));clip=float(np.mean(np.abs(x)>=.999));active=np.flatnonzero(frames>max(.003,float(frames.max())*.1))
        if not len(active) or peak<.003:return {'status':'reprovado_silencio','sha_entrada':h,'identidade_certificada':False,'clip':clip}
        start=max(0,int(active[0])*n-sr//20);end=min(len(y),(int(active[-1])+1)*n+sr//20)
        z=y[start:end];rms=float(np.sqrt(np.mean(z*z)));gain=min(10**(cap/20),.90/max(1e-12,float(np.max(np.abs(z)))),.12/max(1e-12,rms))
        z=np.rint(np.clip(z*gain,-.99,.99)*32767).astype('<i2');raw=z.tobytes()
        status='reprovado_clipping' if clip>.005 else 'candidato_revisao_tecnica'
        return {'status':status,'sha_entrada':h,'sha_saida':hashlib.sha256(raw).hexdigest(),'corte_inicio_frame':start,'corte_fim_frame':end,'ganho_db':round(20*math.log10(gain),5),'clip':clip,'audio':{'pcm16_b64':base64.b64encode(raw).decode(),'sr':sr,'channels':1},'identidade_certificada':False,'atividade_inferida':'energia_apenas','vad_executado':False}
    except (ValueError,TypeError,OverflowError,KeyError) as err:return {'erro':str(err)}

