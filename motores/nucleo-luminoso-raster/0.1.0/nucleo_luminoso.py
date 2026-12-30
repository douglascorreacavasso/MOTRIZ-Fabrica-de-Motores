"""Motor experimental de nucleo luminoso; protege halo e extremidades. RGB8.
Nao afirma recuperacao optica. Apenas linhas brilhantes com evidencia forte.
"""
import cv2,numpy as np

def process(a):
 if a.ndim!=3 or a.shape[-1]!=3 or a.dtype!=np.uint8:raise ValueError('RGB8')
 H,W=a.shape[:2];g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(np.float32);thr=max(130,float(np.percentile(g,98)));n,labels,stats,_=cv2.connectedComponentsWithStats((g>=thr).astype(np.uint8));original=a.astype(np.float32);out=original.copy();mask=np.zeros((H,W),bool);recs=[]
 def sample(img,O,u,v,t,s):
  xy=O[None,None,:]+t[:,None,None]*u+s[None,:,None]*v
  return cv2.remap(img,xy[...,0].astype(np.float32),xy[...,1].astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
 for lab in range(1,n):
  x,y,w,h,npx=map(int,stats[lab]);
  if npx<80 or npx>250000 or x==0 or y==0 or x+w>=W or y+h>=H:continue
  yy,xx=np.where(labels[y:y+h,x:x+w]==lab);yy+=y;xx+=x;P=np.column_stack((xx,yy)).astype(float);O=P.mean(0);_,_,V=np.linalg.svd(P-O,full_matrices=False);u=V[0];v=np.array([-u[1],u[0]]);T=(P-O)@u;S=(P-O)@v;lo,hi=np.percentile(T,[1,99]);length=hi-lo;width=np.percentile(S,95)-np.percentile(S,5)+1
  if length<35 or not 2.5<=width<=24 or length/width<5:continue
  t=np.arange(lo+max(4,width),hi-max(4,width),2.);ss=np.arange(-max(12,width*1.5),max(12,width*1.5)+.25,.25)
  if len(t)<12:continue
  G=sample(g,O,u,v,t,ss);RGB=sample(original,O,u,v,t,ss);mid=np.abs(ss)<width*.20;side=np.abs(ss)>width*1.05
  if np.sum(side)<4:continue
  peak=np.median(G[:,mid],axis=1);bg=np.median(G[:,side],axis=1);contrast=peak-bg
  if np.median(contrast)<65 or np.percentile(contrast,10)<45:continue
  Pnorm=(G-bg[:,None])/np.maximum(contrast[:,None],1)
  centers=[];widths=[];lows=[];highs=[];trans=[];valid=[]
  for i,row in enumerate(Pnorm):
   home=np.argmax(row);inside=np.where(row>=.5)[0]
   if len(inside)<5 or inside[0]==0 or inside[-1]==len(ss)-1 or np.any(np.diff(inside)>1):continue
   j,k=inside[0],inside[-1];left=ss[j-1]+.25*(.5-row[j-1])/max(1e-5,row[j]-row[j-1]);right=ss[k]+.25*(row[k]-.5)/max(1e-5,row[k]-row[k+1]);
   if right-left<2.5 or right-left>27:continue
   leftseg=row[:home+1];rightseg=row[home:];idxL=np.where(leftseg>=.1)[0];idxL9=np.where(leftseg>=.9)[0];idxR=np.where(rightseg>=.1)[0];idxR9=np.where(rightseg>=.9)[0]
   if not(len(idxL) and len(idxL9) and len(idxR) and len(idxR9)):continue
   tw=.125*((idxL9[0]-idxL[0])+(idxR[-1]-idxR9[-1]));
   centers.append((left+right)/2);widths.append(right-left);lows.append(left);highs.append(right);trans.append(tw);valid.append(i)
  if len(valid)<.85*len(t):continue
  ts=t[valid];cs=np.array(centers);ws=np.array(widths);coef=np.polyfit(ts,cs,1);err=cs-np.polyval(coef,ts);inliers=np.abs(err)<max(.75,width*.10)
  if np.mean(inliers)<.85 or np.std(ws)>max(.9,.14*np.median(ws)):continue
  coef=np.polyfit(ts[inliers],cs[inliers],1);wd=float(np.median(ws[inliers]));tr=float(np.median(np.array(trans)[inliers]));
  if tr<1.3 or tr>wd*1.15 or abs(coef[0])>.08:continue
  # observed core minus halo-only endpoints. Color comes from the original profile.
  A=np.median(RGB[valid][:,mid],axis=(0,1));Bleft=np.median(RGB[valid][:,ss<-wd*0.8],axis=(0,1));Bright=np.median(RGB[valid][:,ss>wd*.8],axis=(0,1));B=(Bleft+Bright)/2;amplitude=A-B
  # Strong consistent chromatic contrast; reject neutral unrelated metal highlights.
  if np.max(A)-np.min(A)<25 or np.max(amplitude)-np.min(amplitude)<14:continue
  near=max(4,wd*1.15);pad=int(np.ceil(near+2));x0=max(0,x-pad);x1=min(W,x+w+pad);y0=max(0,y-pad);y1=min(H,y+h+pad);Y,X=np.mgrid[y0:y1,x0:x1];Q=np.stack((X,Y),axis=2)-O;TT=Q@u;SS=Q@v-np.polyval(coef,TT);edge=np.abs(SS)-wd/2
  # Original profile measured relative to center. Crisp anti-aliased replacement of ONLY core transition.
  # Logistic 10-90 width is 4.394 scale; match observed width, preserve integrated energy approximately.
  orig=1/(1+np.exp(np.clip(edge/(tr/4.394),-60,60)));sharp=np.zeros_like(orig)
  for ox in [-.375,-.125,.125,.375]:
   for oy in [-.375,-.125,.125,.375]:
    sub=edge+np.sign(SS)*(ox*v[0]+oy*v[1]-coef[0]*(ox*u[0]+oy*u[1]));sharp+=1/(1+np.exp(np.clip(sub/(.65/4.394),-60,60)))/16
  fade=np.minimum(np.clip((TT-(lo+wd))/max(2,wd*.3),0,1),np.clip(((hi-wd)-TT)/max(2,wd*.3),0,1));bound=np.clip((near-np.abs(SS))/max(2,wd*.3),0,1);delta=(sharp-orig)*fade*bound;delta[np.abs(delta)<.004]=0
  # residual only, source halo and endpoints untouched, gradual local gain.
  deltaRGB=(delta[...,None]*amplitude[None,None,:]*.88).astype(np.float32);roi=out[y0:y1,x0:x1];head=np.where(deltaRGB>0,np.maximum(0,254-roi),np.maximum(0,roi-1));lim=np.min(np.divide(head,np.maximum(np.abs(deltaRGB),1e-5)),axis=2);candidate=np.clip(roi+deltaRGB*np.clip(lim,0,1)[...,None],0,255);new=np.any(np.abs(candidate-roi)>.5,axis=2);roi[new]=candidate[new];mask[y0:y1,x0:x1]|=new
  # Measure real before/after median transverse transition and fitted center error from output.
  recs.append(dict(component=lab,center=O.tolist(),direction=u.tolist(),length=float(length),width=wd,transition_before=tr,line_center_std=float(np.std(err[inliers])),width_std=float(np.std(ws[inliers])),pixels=int(new.sum()),t=ts.tolist(),s=ss.tolist(),coef=coef.tolist(),core_rgb=A.tolist(),halo_rgb=B.tolist()))
 return np.rint(out).astype(np.uint8),mask,recs

