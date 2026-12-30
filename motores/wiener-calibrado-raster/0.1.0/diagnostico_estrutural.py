"""Diagnostico estrutural, observacao antes de reamostrar. Nao infere origem de upscale,
intencao do autor, material, textura oculta ou resolucao original. Confianca heuristica, nao probabilidade."""
import cv2,numpy as np,math
ESCALAS=(1.5,2.,3.,4.,6.,8.)
def _validar(a):
 if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<24 or a.shape[0]*a.shape[1]>20_000_000:raise ValueError('imagem BGR uint8, 24x24 a 20 MP')
def _rms(a):return float(np.sqrt(np.mean(a*a)))
def _q(x):return round(float(x),4) if x is not None and np.isfinite(x) else None

def _metricas(g):
 h,w=g.shape;gx=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3,scale=.125);gy=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3,scale=.125);mag=cv2.magnitude(gx,gy);sd=float(g.std());p90=float(np.percentile(mag,90));p99=float(np.percentile(mag,99));rms=_rms(mag)
 th=(np.arctan2(gy,gx)+np.pi)%np.pi;ori=np.histogram(th,bins=8,range=(0,np.pi),weights=mag)[0];ori=ori/max(1e-8,ori.sum());band=[]
 for f in ESCALAS:
  lo=cv2.resize(g,(max(4,int(round(w/f))),max(4,int(round(h/f)))),interpolation=cv2.INTER_AREA);up=cv2.resize(lo,(w,h),interpolation=cv2.INTER_CUBIC);ux=cv2.Sobel(up,cv2.CV_32F,1,0,ksize=3,scale=.125);uy=cv2.Sobel(up,cv2.CV_32F,0,1,ksize=3,scale=.125);corr=float(np.corrcoef(g.ravel(),up.ravel())[0,1]) if sd>.005 and up.std()>.005 else None
  band.append({'fator':f,'erro_reconstrucao_rel':_q(_rms(g-up)/max(.012,sd)),'erro_gradiente_rel':_q(_rms(cv2.magnitude(gx-ux,gy-uy))/max(.002,rms)),'correlacao':_q(corr)})
 # Perfil de bordas isoladas ao longo da normal, MTF50 aproximada de degrau gaussiano.
 keep=(mag>max(.009,p99*.42))&(mag==cv2.dilate(mag,np.ones((3,3),np.uint8)));keep[:8]=False;keep[-8:]=False;keep[:,:8]=False;keep[:,-8:]=False;ys,xs=np.nonzero(keep);widths=[];angles=[];rej=0
 if len(xs):
  order=np.argsort(-mag[ys,xs])[:600];ys=ys[order].astype(np.float32);xs=xs[order].astype(np.float32);norm=np.maximum(mag[ys.astype(int),xs.astype(int)],1e-7);nx=gx[ys.astype(int),xs.astype(int)]/norm;ny=gy[ys.astype(int),xs.astype(int)]/norm;offset=np.arange(-7,8,dtype=np.float32);profiles=cv2.remap(g,xs[:,None]+nx[:,None]*offset,ys[:,None]+ny[:,None]*offset,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
  for k,v in enumerate(profiles):
   dv=np.diff(v);span=float(np.mean(v[-2:])-np.mean(v[:2]));slope=float(max(np.max(dv),1e-6));mono=float(np.sum(np.maximum(dv,0))/max(1e-6,np.sum(abs(dv))))
   if span<.035 or mono<.86 or slope<.006:rej+=1;continue
   width=span/slope
   if .7<=width<=15:widths.append(width);angles.append(float((math.atan2(ny[k],nx[k])+math.pi)%math.pi))
 med=float(np.median(widths)) if widths else None;ow=[]
 for k in range(4):
  v=[z for z,a in zip(widths,angles) if k*math.pi/4<=a<(k+1)*math.pi/4];md=float(np.median(v)) if v else None;ow.append({'orientacao_gradiente_graus':[k*45,(k+1)*45],'amostras':len(v),'largura_px':_q(md),'mtf50_proxy_ciclos_px':_q(.469/md if md else None)})
 img=np.clip(np.rint(g*255),0,255).astype(np.uint8);low=max(7,min(35,int(p99*255*1.6)));edge=cv2.Canny(img,low,max(low+4,low*2),L2gradient=True);ls=cv2.HoughLinesP(edge,1,np.pi/180,threshold=max(18,min(h,w)//10),minLineLength=max(22,min(h,w)//5),maxLineGap=max(2,min(h,w)//75));segs=[]
 if ls is not None:
  for x1,y1,x2,y2 in np.asarray(ls).reshape(-1,4):segs.append((math.hypot(int(x2)-int(x1),int(y2)-int(y1)),float(math.degrees(math.atan2(int(y2)-int(y1),int(x2)-int(x1)))%180)))
 segs=sorted(segs,reverse=True)[:30];lc=sum(z[0] for z in segs)/max(1,cv2.countNonZero(edge));long=segs[0][0]/min(h,w) if segs else 0.;corn=cv2.goodFeaturesToTrack(img,maxCorners=80,qualityLevel=.025,minDistance=max(3,min(h,w)//35));nc=len(corn) if corn is not None else 0
 # Possivel bokeh: discos compactos luminosos isolados (nao certifica intencao original).
 mask=(g>max(.14,float(np.percentile(g,88)),float(g.mean()+.6*sd))).astype(np.uint8);cont,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);blobs=0;ca=0
 for c in cont:
  area=cv2.contourArea(c);peri=cv2.arcLength(c,True);x,y,ww,hh=cv2.boundingRect(c)
  if area<35 or area>.18*h*w or peri<=0 or min(ww,hh)<6 or x==0 or y==0 or x+ww>=w or y+hh>=h:continue
  if 4*math.pi*area/(peri*peri)>.66 and min(ww,hh)/max(ww,hh)>.66:blobs+=1;ca+=area
 # Cadencia de bloco 8px (pode ser geometria repetitiva, nao prova JPEG).
 block=[]
 for d,axis in [(np.abs(g[:,1:]-g[:,:-1]),1),(np.abs(g[1:]-g[:-1]),0)]:
  vals=[float(np.mean(np.take(d,np.arange(k,d.shape[axis],8),axis=axis))) if k<d.shape[axis] else 0 for k in range(8)];md=float(np.median(vals));best=max(vals);block.append({'ratio':_q((best+.0008)/(md+.0008)),'excesso':_q(best-md),'fase_local':int(np.argmax(vals))})
 # Indicio de grade de interpolacao: energia de derivadas segunda/terceira por fase.
 # Periodicidade em ambos eixos, condicionada a baixa largura de banda e transicoes largas.
 phase=[]
 for period in (2,3,4,6,8):
  order=3 if period==2 else 2;coeff=[]
  for axis in (0,1):
   d=np.abs(np.diff(g,n=order,axis=axis));vals=np.array([np.mean(np.take(d,np.arange(k,d.shape[axis],period),axis=axis)) for k in range(period)]);coeff.append(_q(vals.std()/max(.00002,vals.mean())))
  phase.append({'periodo':period,'variacao_fase_y':coeff[0],'variacao_fase_x':coeff[1],'min_ambos_eixos':min(coeff)})
 viable=[q['fator'] for q in band if q['erro_reconstrucao_rel']<=.045 and q['erro_gradiente_rel']<=.18 and q['correlacao'] is not None and q['correlacao']>=.995]
 return {'std_luma':_q(sd),'grad_rms':_q(rms),'grad_p90':_q(p90),'grad_p99':_q(p99),'cobertura_bordas':_q(np.mean(mag>max(.006,p90*.6))),'lap_rms':_q(_rms(cv2.Laplacian(g,cv2.CV_32F))),'hist_orientacoes':[_q(v) for v in ori],'largura_borda_px':_q(med),'mtf50_proxy':_q(.469/med if med else None),'bordas_validas':len(widths),'bordas_rejeitadas':rej,'orientacoes_mtf_proxy':ow,'reducao_retorno':band,'fator_redundancia_local':max(viable) if viable else 1.,'linhas_longas':len(segs),'comprimento_linha_rel':_q(long),'cobertura_linhas_rel_borda':_q(lc),'cantos_detectados':nc,'discos_luminosos_compactos':blobs,'area_discos_rel':_q(ca/(h*w)),'blocos_8px':{'x':block[0],'y':block[1]},'periodicidade_interpolacao':phase}

def _decidir(m,nom):
 n=m['bordas_validas'];width=m['largura_borda_px'];eq=m['fator_redundancia_local'];long=m['comprimento_linha_rel'];cov=m['cobertura_linhas_rel_borda'];block=min(m['blocos_8px']['x']['ratio'],m['blocos_8px']['y']['ratio']);ex=min(m['blocos_8px']['x']['excesso'],m['blocos_8px']['y']['excesso']);phase=[k for k in m['periodicidade_interpolacao'] if k['min_ambos_eixos']>=.16 and k['periodo']<=max(2.,eq*2.1)];candidate_phase=min((k['periodo'] for k in phase),default=None);evidence=[];esp=[]
 def res(cl,conf,ev,es):return {'classe':cl,'confianca_heuristica':conf,'especialistas':list(dict.fromkeys(es)),'evidencias':ev,'abster_reconstrucao':True}
 if m['std_luma']<.018 or m['grad_rms']<.0013:return res('proteger_area_lisa',.95,['baixo contraste/gradiente; detalhe ausente nao e defeito comprovado'],['preservar'])
 if m['discos_luminosos_compactos']>=2 and m['area_discos_rel']>.004 and long<.65 and cov<.20 and (width is None or width>3.2):return res('preservar_desfoque_possivel',.78,['discos luminosos compactos, transicoes suaves, poucas retas longas; pode ser bokeh intencional'],['preservar','revisao_humana_se_necessario'])
 if m['discos_luminosos_compactos']>=1 and m['area_discos_rel']>.008 and long<.25 and cov<.08 and width is not None and width>=6 and m['grad_p99']<.04:return res('preservar_desfoque_possivel',.64,['disco suave isolado sem reta sustentada; preservar possivel desfoque intencional'],['preservar','revisao_humana_se_necessario'])
 if nom>=3840 and eq>=2 and candidate_phase is not None and n<8 and max(k['min_ambos_eixos'] for k in phase)>=.28 and m['grad_p99']>=.025 and m['std_luma']>=.035:
  return res('4k_interpolacao_suspeita',.64,['ha baixa largura de banda e cadencia de derivada bilateral forte; bordas isoladas insuficientes para MTF, causa nao certificada'],['diagnostico_4k_redundante','revisao_geometrica_se_houver_retas','referencia_original_se_disponivel'])
 if n<6 and long<.60:return res('abster_textura_indeterminada',.35,['poucas bordas isoladas validas; textura ausente e hipotese'],['preservar','referencia_original_se_disponivel'])
 if block>=1.45 and ex>=.004:evidence.append('cadencia 8 px suspeita: JPEG ou geometria repetitiva; confirmar em multiplas regioes');esp.append('deblock_se_confirmado')
 structural=m['linhas_longas']>=2 and (long>=.65 or cov>=.23) and n>=6
 if structural:evidence.append('retas/cantos sustentados por gradientes');esp.append('geometrico_externo_reta_canto')
 wide=width is not None and width>=3.2 and n>=8
 if wide:evidence.append('largura mediana %.2f px, MTF50 proxy baixa (nao medida optica)'%width);esp.append('deblur_candidato_A_B')
 if eq>=2 and wide and nom>=3840:
  evidence.append('reducao/retorno %.1fx com alta correlacao e pequena perda local; 4K nominal nao prova resolucao efetiva'%eq);esp.append('diagnostico_4k_redundante')
  if candidate_phase is not None:
   evidence.append('cadencia de derivadas em ambos eixos, periodo %s px: compativel com interpolacao ou padrao repetitivo, nao prova de origem'%candidate_phase);esp.append('reconstrucao_generativa_opcional_somente_com_autorizacao');cl='4k_redundante_provavel';conf=.83 if structural else .68
  else:
   evidence.append('sem grade de interpolacao convincente; desfoque e upscale podem ser indistinguiveis');cl='estrutura_desfocada_candidata' if structural else '4k_redundante_indeterminado';conf=.78 if structural else .52;esp.append('referencia_original_se_disponivel')
 elif wide and structural:cl='estrutura_desfocada_candidata';conf=.78
 elif wide:cl='desfoque_indeterminado';conf=.60;esp.append('preservar_se_intencional')
 elif n>=8 and width is not None and width<2.6 and eq<=1.5:cl='detalhe_existente_preservar';conf=.82;esp.append('preservar');evidence.append('bordas isoladas estreitas; nao degradar detalhe mesmo se houver cadencia geometrica')
 elif block>=1.45 and ex>=.004:cl='artefato_periodico_suspeito';conf=.65
 else:cl='abster_textura_indeterminada';conf=.45;esp.append('preservar')
 return res(cl,conf,evidence or ['sem evidencia suficiente de defeito'],esp)

def diagnosticar_regiao(bgr,escala_nominal=None):
 _validar(bgr);nom=max(bgr.shape[:2]) if escala_nominal is None else escala_nominal
 if type(nom) not in (int,float) or not math.isfinite(nom) or nom<=0:raise ValueError('escala_nominal positiva')
 g=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY).astype(np.float32)/255;m=_metricas(g);d=_decidir(m,nom);return {'metricas':m,'decisao':d,'nominal_px':nom,'equivalente_banda_estimado_heuristico_px':int(round(nom/m['fator_redundancia_local'])) if m['fator_redundancia_local']>=2 and d['classe'] in ('4k_redundante_provavel','4k_redundante_indeterminado','estrutura_desfocada_candidata','4k_interpolacao_suspeita') else None}

def diagnosticar(bgr,tile=384,escala_nominal=None):
 _validar(bgr)
 if type(tile)!=int or not 128<=tile<=640:raise ValueError('tile entre 128 e 640')
 H,W=bgr.shape[:2];nom=max(H,W) if escala_nominal is None else escala_nominal;rois=[]
 # cobertura integral, inclusive bordas: dividir eixo em partes quase iguais, sem tiles <24.
 ny=max(1,int(math.ceil(H/tile)));nx=max(1,int(math.ceil(W/tile)));ys=np.linspace(0,H,ny+1,dtype=int);xs=np.linspace(0,W,nx+1,dtype=int)
 for y,Y in zip(ys[:-1],ys[1:]):
  for x,X in zip(xs[:-1],xs[1:]):
   h=int(Y-y);w=int(X-x);r=diagnosticar_regiao(bgr[y:Y,x:X],nom);r['roi_px']=[int(x),int(y),w,h];r['roi_rel']=[_q(x/W),_q(y/H),_q(w/W),_q(h/H)];rois.append(r)
 hist={};weights={};total=sum(r['roi_px'][2]*r['roi_px'][3] for r in rois)
 for r in rois:
  k=r['decisao']['classe'];hist[k]=hist.get(k,0)+1;weights[k]=weights.get(k,0)+r['roi_px'][2]*r['roi_px'][3]/total
 return {'largura':W,'altura':H,'escala_nominal_px':nom,'avaliacao':'diagnostico antes de reduzir/ampliar, sem alterar imagem','cobertura_px':total,'cobertura_rel':_q(total/(W*H)),'regioes':rois,'classes_contagem':hist,'classes_area_rel':{k:_q(v) for k,v in weights.items()},'alerta':'Fator expressa redundancia de banda local, nao resolucao original nem origem de upscale; confianca heuristica. Toda reconstrucao exige confirmacao.'}
