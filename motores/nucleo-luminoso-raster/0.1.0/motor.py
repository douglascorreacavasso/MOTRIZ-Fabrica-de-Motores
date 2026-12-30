"""Núcleo luminoso seletivo: diagnóstico/correção opt-in, protege halo, curvas e áreas neutras."""
import math
import cv2,numpy as np
from nucleo_luminoso import process

def _validate(a,proteger):
 if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not a.size or a.shape[0]*a.shape[1]>20_000_000:raise ValueError('RGB8 invalido ou acima de 20MP')
 if proteger is not None and (not isinstance(proteger,np.ndarray) or proteger.shape!=a.shape[:2] or proteger.dtype.kind!='b'):raise ValueError('mascara booleana da mesma dimensao')

def diagnosticar_rgb(a,proteger=None):
 _validate(a,proteger);_,mask,recs=process(a)
 if proteger is not None:mask=mask&~proteger
 return {'segmentos':[{k:v for k,v in z.items() if k not in ('t','s')} for z in recs],'mapa_diagnostico':mask,'pixels_candidatos':int(mask.sum()),'abstencao':not mask.any(),'motivo':'sem evidencia forte de nucleo luminoso reto' if not mask.any() else 'reta luminosa cromatica sustentada; halo e extremidades protegidos','recuperacao_optica':False}

def aplicar_rgb(a,intensidade=1.,proteger=None):
 _validate(a,proteger)
 if type(intensidade) not in (float,int) or not math.isfinite(intensidade) or not 0<=intensidade<=1:raise ValueError('intensidade 0..1')
 out,mask,recs=process(a);m=mask if proteger is None else mask&~proteger
 if intensidade==0:q=a.copy()
 else:
  q=a.copy();q[m]=np.rint(a[m].astype(np.float32)+(out[m].astype(np.float32)-a[m])*intensidade).clip(0,255).astype(np.uint8)
 applied=np.any(q!=a,2);new_clip=int(np.count_nonzero(((q==0)|(q==255))&~((a==0)|(a==255))))
 if new_clip:raise ValueError('clipping novo detectado; correção recusada')
 return q,{'segmentos':[{k:v for k,v in z.items() if k not in ('t','s')} for z in recs],'mapa_diagnostico':m,'mapa_aplicado':applied,'pixels_alterados':int(applied.sum()),'new_clip':new_clip,'abstencao':not applied.any(),'recuperacao_optica':False,'ampliacao':False}

def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados objeto obrigatorio')
  d=entrada['dados'];g=d.get('grade');acao=d.get('acao','diagnosticar');v=d.get('intensidade',1.)
  if acao not in ('diagnosticar','corrigir'):raise ValueError('acao diagnosticar ou corrigir')
  if not isinstance(g,list) or not 16<=len(g)<=256 or not isinstance(g[0],list) or not 16<=len(g[0])<=256:raise ValueError('grade RGB 16..256 por eixo')
  h,w=len(g),len(g[0]);
  if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError('grade RGB retangular 0..255')
  a=np.array(g,dtype=np.uint8);prot=d.get('proteger')
  if prot is not None:
   if not isinstance(prot,list) or len(prot)!=h or any(not isinstance(row,list) or len(row)!=w or any(type(q)!=bool for q in row) for row in prot):raise ValueError('proteger deve ser grade booleana de mesma dimensao')
   prot=np.array(prot,dtype=bool)
  cv2.setNumThreads(1)
  if acao=='diagnosticar':
   info=diagnosticar_rgb(a,prot);mask=info.pop('mapa_diagnostico');return {'resultado':{'acao':acao,'largura':w,'altura':h,'pixels_alterados':0,'mapa_diagnostico':mask.tolist(),'info':info},'etapas':['diagnostico','evidencia_reta_cromatica','abstencao']}
  if d.get('aceita_correcao_luminosa') is not True:raise ValueError('correcao luminosa exige aceite explicito')
  q,info=aplicar_rgb(a,v,prot);md=info.pop('mapa_diagnostico');ma=info.pop('mapa_aplicado');return {'resultado':{'acao':acao,'largura':w,'altura':h,'grade':q.tolist(),'mapa_diagnostico':md.tolist(),'mapa_aplicado':ma.tolist(),'info':info,'pixels_alterados':info['pixels_alterados']},'etapas':['diagnostico','correcao_transicao_luminosa','protege_halo_extremidades','gate_clipping','auditoria']}
 except (ValueError,TypeError,RuntimeError,OverflowError,cv2.error,np.linalg.LinAlgError) as e:return {'erro':str(e)}
