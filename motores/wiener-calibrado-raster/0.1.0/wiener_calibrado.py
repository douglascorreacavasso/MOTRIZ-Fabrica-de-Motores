"""Wiener calibrado, seletivo, luminancia linear. Sem inferir PSF ou detalhe ausente.
Somente opcao com evidencia explicitamente documentada e controles de ruido/gamut.
O chamador e responsavel pela autenticidade da calibracao fornecida.
"""
import cv2,numpy as np,math
MAX_PIXELS=20_000_000

def _lin(s):return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4).astype(np.float32)
def _srgb(s):return np.where(s<=.0031308,12.92*s,1.055*np.maximum(s,0)**(1/2.4)-.055).astype(np.float32)
def _validar(a):
 if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<24 or a.shape[0]*a.shape[1]>MAX_PIXELS:raise ValueError('BGR8 de 24x24 a 20 MP')
def _num(v):return type(v) in (int,float) and math.isfinite(v)
def _mask(m,shape):
 if m is None:return np.zeros(shape,bool)
 if not isinstance(m,np.ndarray) or m.shape!=shape or m.dtype.kind not in 'buif' or not np.isfinite(m).all() or (m<0).any():raise ValueError('mascara invalida')
 return m>0

def _wiener(f,sigma,K,pad=None):
 """PSF centralizada na grade COMPLETA padded, FFT: ifftshift, DC normalizado."""
 if not isinstance(f,np.ndarray) or f.dtype!=np.float32 or f.ndim!=2:raise ValueError('plano float32')
 if pad is None:pad=max(32,int(math.ceil(10*sigma)))
 h,w=f.shape;p=cv2.copyMakeBorder(f,pad,pad,pad,pad,cv2.BORDER_REFLECT_101);H,W=p.shape;r=int(math.ceil(4*sigma));x=np.arange(-r,r+1,dtype=np.float32);k=np.exp(-(x*x)/(2*sigma*sigma));k/=k.sum();ps=np.zeros((H,W),np.float32);cy,cx=H//2,W//2;ps[cy-r:cy+r+1,cx-r:cx+r+1]=np.outer(k,k);otf=np.fft.fft2(np.fft.ifftshift(ps));g=otf.conj()/(abs(otf)**2+K);g/=g[0,0].real;out=np.fft.ifft2(np.fft.fft2(p)*g).real.astype(np.float32);return out[pad:pad+h,pad:pad+w]

def _ruido(a,prot):
 # MAD do residual de alta frequencia em superficies suaves NAO saturadas.
 # E uma estimativa conservadora do ruido sRGB em unidade 8-bit, nao medicao de sensor.
 y=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32);g=cv2.GaussianBlur(y,(0,0),1.3);gx=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3,scale=.125);gy=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3,scale=.125);sd=np.sqrt(np.maximum(cv2.blur(y*y,(7,7))-cv2.blur(y,(7,7))**2,0));flat=(cv2.magnitude(gx,gy)<.8)&(sd<3.0)&(y>=8)&(y<=247)&~prot;flat[:4]=False;flat[-4:]=False;flat[:,:4]=False;flat[:,-4:]=False;n=int(flat.sum());
 if n<max(64,int(.005*y.size)):return None,n
 z=(y-cv2.GaussianBlur(y,(0,0),.8))[flat];sig=1.4826*float(np.median(abs(z-np.median(z))))/.75;return sig,n

def _abster(a,info,reason):
 info.update(status='abstido',motivo=reason,pixels_alterados=0,recuperacao_optica_comprovada=False);return a.copy(),info

def wiener_calibrado(bgr,sigma,K,evidencia,intensidade=.8,proteger=None,alpha=None,diagnostico=None):
 _validar(bgr);H,W=bgr.shape[:2];prot=_mask(proteger,(H,W))
 if alpha is not None:
  if not isinstance(alpha,np.ndarray) or alpha.dtype!=np.uint8 or alpha.shape!=(H,W):raise ValueError('alpha deve ser uint8 HxW')
  # Nao alterar pixels sem opacidade total ou vizinhos imediatos: evita franjas.
  prot|=cv2.dilate((alpha<255).astype(np.uint8),np.ones((9,9),np.uint8))>0
 if not _num(sigma) or not .2<=sigma<=4 or not _num(K) or not .01<=K<=.25 or not _num(intensidade) or not 0<=intensidade<=1:raise ValueError('sigma .2..4, K .01..25, intensidade 0..1')
 info={'motor':'wiener_calibrado','sigma_px':float(sigma),'K':float(K),'intensidade':float(intensidade),'tamanho':[W,H],'protegidos':int(prot.sum()),'recuperacao_optica_comprovada':False}
 if intensidade==0:return _abster(bgr,info,'intensidade_zero')
 if not isinstance(evidencia,dict) or evidencia.get('tipo') not in ('psf_medido','referencia_controlada') or not isinstance(evidencia.get('fonte'),str) or not evidencia['fonte'].strip() or len(evidencia['fonte'])>500:return _abster(bgr,info,'evidencia_calibracao_ausente')
 sig=evidencia.get('sigma_px');inc=evidencia.get('incerteza_sigma_px');nr=evidencia.get('ruido_sigma_8bit')
 if not _num(sig) or not .2<=sig<=4 or not _num(inc) or not 0<=inc<=.25 or not _num(nr) or nr<0:return _abster(bgr,info,'evidencia_numerica_invalida')
 info['evidencia']={'tipo':evidencia['tipo'],'sigma_px':float(sig),'incerteza_sigma_px':float(inc),'ruido_sigma_8bit':float(nr),'fonte':evidencia['fonte'],'autenticidade_declarada_nao_verificada_pelo_motor':True}
 if abs(sigma-sig)>max(.07,min(.2,inc+.05)):return _abster(bgr,info,'sigma_incompativel_com_calibracao')
 if nr>1.25:return _abster(bgr,info,'ruido_declarado_alto_para_wiener')
 # Psf medido no mundo real: diagnostico local precisa autorizar deblur candidato,
 # nao marcar area lisa/bokeh/detalhe preservado ou origem de escala apenas suspeita.
 if evidencia['tipo']=='psf_medido':
  if not isinstance(diagnostico,dict) or not isinstance(diagnostico.get('decisao'),dict) or not isinstance(diagnostico.get('metricas'),dict):return _abster(bgr,info,'diagnostico_estrutural_ausente')
  d=diagnostico['decisao'];met=diagnostico['metricas'];classe=d.get('classe');bw=met.get('largura_borda_px');nb=met.get('bordas_validas')
  info['classe_diagnostico']=classe
  if classe not in ('estrutura_desfocada_candidata','desfoque_indeterminado') or 'deblur_candidato_A_B' not in d.get('especialistas',[]) or not _num(bw) or type(nb)!=int or nb<8:return _abster(bgr,info,'diagnostico_nao_justifica_deblur')
  if bw<max(1.5,1.7*(sigma-inc)):return _abster(bgr,info,'bordas_mais_estreitas_que_psf_declarada')
  if bw>max(4.5,5.5*(sigma+inc)):return _abster(bgr,info,'bordas_muito_mais_largas_que_psf_declarada')
 # Medicao independente de ruido na imagem ou ROI, antes de usar FFT.
 ruido,n=_ruido(bgr,prot);info['ruido_medido_mad_8bit']=None if ruido is None else round(ruido,4);info['amostras_ruido']=n
 if ruido is None:return _abster(bgr,info,'amostra_ruido_insuficiente')
 if ruido>1.25:return _abster(bgr,info,'ruido_medido_alto_para_wiener')
 # Tiles com margem grande, PSF espelhada. Gamut: correção de luminancia por razão RGB.
 out=np.empty_like(bgr);lado=640;margem=max(48,int(math.ceil(12*sigma)))
 for y in range(0,H,lado):
  for x in range(0,W,lado):
   y0=max(0,y-margem);x0=max(0,x-margem);y1=min(H,y+lado+margem);x1=min(W,x+lado+margem);a=bgr[y0:y1,x0:x1];lin=_lin(a.astype(np.float32)/255);L=(.0722*lin[...,0]+.7152*lin[...,1]+.2126*lin[...,2]).astype(np.float32);rec=_wiener(L,float(sigma),float(K));smooth=cv2.GaussianBlur(L,(0,0),.8);gx=cv2.Sobel(smooth,cv2.CV_32F,1,0,ksize=3,scale=.125);gy=cv2.Sobel(smooth,cv2.CV_32F,0,1,ksize=3,scale=.125);gate=np.clip((cv2.GaussianBlur(cv2.magnitude(gx,gy),(0,0),1.2)-.001)/.012,0,1)
   lo=cv2.erode(L,np.ones((7,7),np.uint8));hi=cv2.dilate(L,np.ones((7,7),np.uint8));delta=np.clip((rec-L)*gate*float(intensidade),np.maximum(lo-L,-.035),np.minimum(hi-L,.035));ratio=delta/np.maximum(L,.004);ratio=np.clip(ratio,-.35,.35);peak=np.max(lin,axis=2);ratio=np.minimum(ratio,(1-peak)/np.maximum(peak,1e-6));res=lin*(1+ratio[...,None]);b=np.rint(np.clip(_srgb(res),0,1)*255).astype(np.uint8);h=min(lado,H-y);w=min(lado,W-x);out[y:y+h,x:x+w]=b[y-y0:y-y0+h,x-x0:x-x0+w]
 out[prot]=bgr[prot]
 diff=cv2.absdiff(out,bgr);mae=float(diff.mean());maxd=int(diff.max());clip0=float(np.mean((bgr==0)|(bgr==255)));clip1=float(np.mean((out==0)|(out==255)));g=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY);q=cv2.cvtColor(out,cv2.COLOR_BGR2GRAY);ea=cv2.Canny(g,25,75,L2gradient=True)>0;eb=cv2.Canny(q,25,75,L2gradient=True)>0
 da=cv2.distanceTransform((~ea).astype(np.uint8),cv2.DIST_L2,3);db=cv2.distanceTransform((~eb).astype(np.uint8),cv2.DIST_L2,3);recall=float(np.mean(db[ea]<=2)) if ea.any() else None;prec=float(np.mean(da[eb]<=2)) if eb.any() else None
 info['auditoria']={'mae':round(mae,4),'delta_max':maxd,'clipping_antes':round(clip0,6),'clipping_depois':round(clip1,6),'edge_recall_2px':recall,'edge_precision_2px':prec}
 if mae>3 or maxd>25 or clip1-clip0>.002 or recall is None or prec is None or recall<.85 or prec<.7:return _abster(bgr,info,'candidato_reprovado_na_auditoria')
 altered=int(np.any(out!=bgr,axis=2).sum());
 if not altered:return _abster(bgr,info,'sem_ganho_mensuravel')
 info.update(status='candidato',motivo='evidencia_declarada_e_auditoria_compativeis; revisar A/B antes de aceitar',pixels_alterados=altered);return out,info

def aplicar(bgr,sigma,K,evidencia,intensidade=.8,proteger=None,alpha=None,diagnostico=None):
 return wiener_calibrado(bgr,sigma,K,evidencia,intensidade,proteger,alpha,diagnostico)[0]
