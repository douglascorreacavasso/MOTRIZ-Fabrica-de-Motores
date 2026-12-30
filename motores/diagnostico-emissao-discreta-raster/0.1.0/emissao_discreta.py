"""Axial blue emission evidence: separate bright masses from continuous line.
RGB8; user-confirmed axis only; no proof of plasma or tube material.
Detect local emission peaks and valleys, compare only aligned same-ROI candidates.
"""
import cv2,numpy as np

def analisar_emissao(rgb,a,b,radius):
 if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3:raise ValueError('RGB8')
 h,w=rgb.shape[:2];a=np.array(a,float)*[w,h];b=np.array(b,float)*[w,h];d=b-a;L=np.linalg.norm(d)
 if not np.isfinite(L) or L<24 or L>2*np.hypot(w,h) or not np.isfinite(radius) or not .005<=radius<=.10:raise ValueError('axis/radius')
 u=d/L;v=np.array([-u[1],u[0]]);r=radius*min(h,w);t=np.arange(0,L,1.);s=np.arange(-max(5,r*2.2),max(5,r*2.2)+1,.75);xy=a+t[:,None,None]*u+s[None,:,None]*v;valid=((xy[...,0]>=0)&(xy[...,0]<w-1)&(xy[...,1]>=0)&(xy[...,1]<h-1));z=cv2.remap(rgb.astype(np.float32),xy[...,0].astype(np.float32),xy[...,1].astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
 # Hue-aware emission: blue/cyan evidence above neighboring halo, not absolute brightness.
 chroma=np.maximum(z[...,2]-.55*z[...,0]-.45*z[...,1],0)+.35*np.maximum(z[...,1]-z[...,0],0);core=np.abs(s)<=max(2,r*.65);side=np.abs(s)>=r*1.50;profile=np.percentile(chroma[:,core],65,axis=1)-np.median(chroma[:,side],axis=1);validt=np.mean(valid[:,core],1)>.9;profile=np.maximum(profile,0);profile=cv2.GaussianBlur(profile[None,:].astype(np.float32),(0,0),1.65).ravel();profile[~validt]=0
 if not np.any(validt):return {'status':'abster','picos':[],'motivo':'sem perfil na ROI','perfil':profile.tolist(),'validos':validt.tolist(),'gaps':[]}
 high=float(np.percentile(profile[validt],95));floor=float(np.percentile(profile[validt],20));dynamic=high-floor;minimal=max(8,dynamic*.20);neighborhood=max(8,int(r*1.7));positions=np.where((profile[1:-1]>=profile[:-2])&(profile[1:-1]>profile[2:])&validt[1:-1])[0]+1;candidates=[]
 for i in positions:
  left=profile[max(0,i-neighborhood):i];right=profile[i+1:min(len(profile),i+neighborhood+1)];
  if not len(left) or not len(right):continue
  prominence=float(profile[i]-max(float(left.min()),float(right.min())))
  if prominence<minimal or profile[i]<floor+.30*dynamic or profile[i]<12:continue
  candidates.append((int(i),prominence,float(profile[i])))
 selected=[]
 for i,p,height in sorted(candidates,key=lambda q:-q[1]):
  if all(abs(i-j[0])>=max(12,r*1.3) for j in selected):selected.append((i,p,height))
 selected.sort();peaks=[]
 for i,p,height in selected:
  # Quadratic subpixel estimate along axis, transverse center within confirmed tube.
  den=float(profile[i-1]-2*profile[i]+profile[i+1]);sub=float(np.clip(.5*(profile[i-1]-profile[i+1])/den,-.5,.5)) if abs(den)>1e-4 else 0.;row=chroma[i,core];ww=np.maximum(row-np.percentile(row,25),0);offset=float(np.sum(s[core]*ww)/max(np.sum(ww),1e-6));center=a+(i+sub)*u+offset*v
  half=height-p/2;j=i;k=i
  while j>0 and profile[j]>half:j-=1
  while k<len(profile)-1 and profile[k]>half:k+=1
  peaks.append({'t_px':i+sub,'center_xy_px':center.tolist(),'center_xy_norm':(center/[w,h]).tolist(),'width_axial_px':float(k-j),'prominencia':p,'pico':height})
 gaps=[]
 for x,y in zip(peaks,peaks[1:]):
  i=int(round(x['t_px']));j=int(round(y['t_px']));v0=i+max(2,int(x['width_axial_px']*.4));v1=j-max(2,int(y['width_axial_px']*.4));
  if v1>v0:
   local=profile[v0:v1];ratio=float(np.median(local)/max(min(x['pico'],y['pico']),1e-6));gaps.append({'inicio_px':v0,'fim_px':v1,'valley_ratio':ratio,'evidencia_separacao':ratio<.67})
 active=float(np.mean(profile[validt]>floor+max(5,.25*dynamic)));separated=sum(z['evidencia_separacao'] for z in gaps)
 status='massas_emissivas_discretas_candidatas' if len(peaks)>=2 and separated>=1 else 'emissao_continua_candidata' if high>12 and float(np.median(profile[validt]))>.55*high and len(peaks)<2 else 'massa_emissiva_isolada_candidata' if len(peaks)==1 else 'abster'
 return {'status':status,'picos':peaks,'gaps':gaps,'perfil':profile.tolist(),'validos':validt.tolist(),'active_fraction':active,'pico_p95':high,'floor_p20':floor,'nota':'Forma emissiva observada, não identifica matéria. Hipótese semântica depende de confirmação.'}

def avaliar_recriacao_emissiva(original,recriado,a,b,radius,tolerancia_px=7):
 if original.shape!=recriado.shape:raise ValueError('mesma ROI')
 ref=analisar_emissao(original,a,b,radius);out=analisar_emissao(recriado,a,b,radius);P=ref['picos'];Q=out['picos'];used=set();dist=[]
 for p in P:
  candidates=[(abs(p['t_px']-q['t_px']),i) for i,q in enumerate(Q) if i not in used]
  if candidates:
   d,i=min(candidates)
   if d<=tolerancia_px:used.add(i);dist.append(float(d))
 gp=[g for g in ref['gaps'] if g['evidencia_separacao']];po=np.array(out['perfil']);pr=np.array(ref['perfil']);gap_ratios=[]
 for g in gp:
  i,j=g['inicio_px'],g['fim_px'];p0=float(np.median(pr[i:j]));p1=float(np.median(po[i:j]));near=[z['pico'] for z in Q if abs(z['t_px']-.5*(i+j))<max(30,j-i+10)];r1=p1/max(min(near) if near else float(out['pico_p95']),1e-6);gap_ratios.append({'inicio_px':i,'fim_px':j,'original_ratio':g['valley_ratio'],'recriado_ratio':r1,'preservado':r1<=min(.72,g['valley_ratio']+.20)})
 recall=len(used)/max(1,len(P));precision=len(used)/max(1,len(Q));pres=sum(z['preservado'] for z in gap_ratios)/max(1,len(gap_ratios));gate=ref['status'] in ('massas_emissivas_discretas_candidatas','massa_emissiva_isolada_candidata') and out['status']==ref['status'] and recall>=.80 and precision>=.75 and (not gp or pres>=.80)
 return {'origem':ref,'resultado':out,'recall_picos':recall,'precisao_picos':precision,'distancias_axiais_px':dist,'gaps':gap_ratios,'gate':gate,'nota':'Gate de emissão discreta apenas; aparência fotográfica não certificada.'}
