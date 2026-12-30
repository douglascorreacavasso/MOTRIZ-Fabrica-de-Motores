"""Geometria evidenciada: detectar segmentos LSD, ajustar centro de borda subpixel,
retificar a transicao sem unsharp, preservar circulos/curvas e cor amostrada.
Cantos so com duas linhas e quadrantes consistentes. Sem inventar formas.
"""
import cv2,numpy as np,math
MAX_PIXELS=20_000_000

def _sample(a,x,y):
    return cv2.remap(a,np.asarray(x,np.float32),np.asarray(y,np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)

def _fit(g,gx,gy,seg,rad,prior=False):
    p=seg[:2].astype(np.float32);q=seg[2:].astype(np.float32);vec=q-p;length=float(np.linalg.norm(vec));u=vec/length;n=np.array([-u[1],u[0]],np.float32)
    t=np.linspace(4,length-4,max(12,int(length/2)),dtype=np.float32);off=np.arange(-rad,rad+.01,.5,dtype=np.float32)
    xx=p[0]+t[:,None]*u[0]+off[None,:]*n[0];yy=p[1]+t[:,None]*u[1]+off[None,:]*n[1]
    # gradient normal derivative, no intensity hallucination
    V=_sample(g,xx,yy);D=np.gradient(V,.5,axis=1);k=np.argmax(abs(D),axis=1);i=np.arange(len(t));peaks=D[i,k];pol=np.sign(np.median(peaks));valid=(k>0)&(k<len(off)-1)&(peaks*pol>1.5)
    if np.mean(valid)<.76:return None
    # quadratic subpixel estimate of gradient maximum
    DD=np.abs(D);km=np.maximum(k-1,0);kp=np.minimum(k+1,len(off)-1);a=DD[i,km];b=DD[i,k];c=DD[i,kp];den=a-2*b+c;cor=np.divide(.5*(a-c),den,out=np.zeros_like(a),where=abs(den)>1e-5);d=off[k]+.5*np.clip(cor,-.6,.6)
    px=p[0]+t*u[0]+d*n[0];py=p[1]+t*u[1]+d*n[1];X=_sample(gx,px[:,None],py[:,None]).ravel();Y=_sample(gy,px[:,None],py[:,None]).ravel();norm=np.sqrt(X*X+Y*Y)+1e-4;cos=(X*n[0]+Y*n[1])*pol/norm;valid&=(cos>.88)
    if np.mean(valid)<.68:return None
    # FWHM of the supported edge derivative (defocus evidence) and angular drift (curve protection).
    ang=np.arctan2(X*u[0]+Y*u[1],(X*n[0]+Y*n[1])*pol+1e-5)
    head=ang[valid&(t<length*.30)];tail=ang[valid&(t>length*.70)]
    if len(head)>3 and len(tail)>3 and abs(float(np.median(head)-np.median(tail)))>math.radians(5.0 if prior else 2.8):return None
    widths=[]
    for ii in np.where(valid)[0]:
        z=DD[ii];kk=k[ii];threshold=.5*z[kk];aa=bb=kk
        while aa>0 and z[aa-1]>threshold:aa-=1
        while bb<len(z)-1 and z[bb+1]>threshold:bb+=1
        widths.append((bb-aa+1)*.5)
    fw=float(np.median(widths))
    # robust fit, reject smooth curvature and discontinuities; local offsets are not used beyond observed samples
    keep=valid.copy();coef=np.polyfit(t[keep],d[keep],1)
    for _ in range(3):
        res=d-np.polyval(coef,t);mad=np.median(np.abs(res[keep]));keep=valid&(abs(res)<max(.65,2.8*mad))
        if np.sum(keep)<max(9,.65*len(t)):return None
        coef=np.polyfit(t[keep],d[keep],1)
    residual=d-np.polyval(coef,t);r=np.abs(residual[keep]);p90=float(np.percentile(r,90));med=float(np.median(r));
    if abs(coef[0])>.055 or p90>1.65 or med>.85:return None
    quad=np.polyfit(t[keep],d[keep],2);curva=abs(quad[0])*(length**2)/4;quaderr=np.median(abs(d[keep]-np.polyval(quad,t[keep])))
    if curva>(.85 if prior else .42) and quaderr<(.65 if prior else .78)*max(med,.05):return None
    # v smooth correction only when position estimate valid, and samples follow line.
    residual=np.interp(t,t[keep],residual[keep]);residual=cv2.GaussianBlur(residual.astype(np.float32).reshape(-1,1),(1,5),1.0).ravel();residual=np.clip(residual,-1.5,1.5)
    strength=float(np.clip(np.median(abs(peaks[keep]))/5,.35,1));conf=float(np.clip(np.mean(keep)*strength*(1-med/2),.25,1))
    return dict(p=p,u=u,n=n,l=length,t=t,offset=coef,res=residual,confidence=conf,pol=int(pol),median=med,p90=p90,width=fw)

def diagnosticar(rgb,proteger=None,max_linhas=600):
    if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or not rgb.size or rgb.shape[0]*rgb.shape[1]>MAX_PIXELS:raise ValueError('imagem RGB8 invalida')
    H,W=rgb.shape[:2]
    if proteger is not None and (not isinstance(proteger,np.ndarray) or proteger.shape!=(H,W) or proteger.dtype.kind not in 'buif' or not np.isfinite(proteger).all() or (proteger<0).any()):raise ValueError('mascara invalida')
    if min(H,W)<12:return {'linhas_detectadas':0,'linhas_observadas':0,'linhas_com_necessidade':0,'abstencao':True,'motivo':'dimensoes insuficientes','mapa':np.zeros((H,W),np.uint8),'regioes':[],'_linhas':[]}
    # Peak channel retains neon edges; luminance preserves surface geometry.
    Y=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32);peak=np.max(rgb,axis=2).astype(np.float32);g=.65*Y+.35*peak
    sm=cv2.GaussianBlur(g,(0,0),.7);gx=cv2.Sobel(sm,cv2.CV_32F,1,0,ksize=3,scale=.125);gy=cv2.Sobel(sm,cv2.CV_32F,0,1,ksize=3,scale=.125)
    # detect on half size for 4K; fit at original scale.
    fac=min(1.,1920/max(H,W));det=cv2.resize(g,(round(W*fac),round(H*fac)),interpolation=cv2.INTER_AREA) if fac<1 else g
    lsd=cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD);raw=lsd.detect(np.clip(det,0,255).astype(np.uint8))[0]
    raw=np.empty((0,4),np.float32) if raw is None else np.asarray(raw,dtype=np.float32).reshape(-1,4)/fac
    # protect circles only when the circumference is evidenced by local radial gradients;
    # no inferred geometry goes into output. This blocks tangent fragments on real curves.
    circles=[]
    cfac=min(1.,640/max(H,W));cd=cv2.resize(np.clip(g,0,255).astype(np.uint8),(round(W*cfac),round(H*cfac)),interpolation=cv2.INTER_AREA) if cfac<1 else np.clip(g,0,255).astype(np.uint8);cd=cv2.GaussianBlur(cd,(0,0),.8)
    candidates=cv2.HoughCircles(cd,cv2.HOUGH_GRADIENT,dp=1.5,minDist=max(12,min(cd.shape)/35),param1=80,param2=25,minRadius=max(8,int(min(cd.shape)*.02)),maxRadius=int(min(cd.shape)*.48))
    if candidates is not None:
        angles=np.linspace(0,2*np.pi,96,endpoint=False);ux=np.cos(angles);uy=np.sin(angles)
        for cx,cy,rr in np.asarray(candidates,dtype=np.float32).reshape(-1,3)[:20]/cfac:
            if rr<10:continue
            off=np.linspace(-min(rad if 'rad' in locals() else 5.,rr*.12),min(rad if 'rad' in locals() else 5.,rr*.12),9)
            xs=cx+(rr+off[None,:])*ux[:,None];ys=cy+(rr+off[None,:])*uy[:,None]
            X=_sample(gx,xs,ys);Y=_sample(gy,xs,ys);M=np.sqrt(X*X+Y*Y);A=np.abs(X*ux[:,None]+Y*uy[:,None])/(M+.001)
            radial=X*ux[:,None]+Y*uy[:,None];kk=np.argmax(np.abs(radial),axis=1);ix=np.arange(len(kk));ok=(M[ix,kk]>2)&(A[ix,kk]>.93);coverage=float(np.mean(ok));signs=np.sign(radial[ix,kk][ok]);polarity=max(float(np.mean(signs>0)),float(np.mean(signs<0))) if len(signs) else 0.
            if coverage>=.73 and polarity>=.78:circles.append((float(cx),float(cy),float(rr)))
    minlen=max(28.,max(H,W)*.010);lens=np.linalg.norm(raw[:,2:]-raw[:,:2],axis=1) if len(raw) else np.array([]);idx=np.argsort(-lens);lines=[];rad=min(8,max(4,max(H,W)/650))
    observed=[]
    for j in idx[:max_linhas*4]:
        if lens[j]<minlen or len(lines)>=max_linhas:continue
        # independent rectilinear prior: long segment and a nearby perpendicular endpoint
        # or a supported parallel paired edge. No relaxed curve test for isolated short arcs.
        prior=False
        if lens[j]>=max(65.,max(H,W)*.018):
            aa=raw[j,:2];bb=raw[j,2:];uu=(bb-aa)/lens[j];nn=np.array([-uu[1],uu[0]]);cand=raw[lens>=max(24.,max(H,W)*.005)];ll=np.linalg.norm(cand[:,2:]-cand[:,:2],axis=1);vv=(cand[:,2:]-cand[:,:2])/ll[:,None];dots=np.abs(vv@uu);dist=np.minimum.reduce([np.linalg.norm(cand[:,:2]-aa,axis=1),np.linalg.norm(cand[:,2:]-aa,axis=1),np.linalg.norm(cand[:,:2]-bb,axis=1),np.linalg.norm(cand[:,2:]-bb,axis=1)])
            ortho=np.any((dots<.24)&(dist<max(14,2.5*rad)))
            d0=(cand[:,:2]-aa)@nn;d1=(cand[:,2:]-aa)@nn;t0=(cand[:,:2]-aa)@uu;t1=(cand[:,2:]-aa)@uu;overl=np.maximum(0.,np.minimum(lens[j],np.maximum(t0,t1))-np.maximum(0.,np.minimum(t0,t1)))
            pair=np.any((dots>.994)&(np.abs(d0)>max(2.,rad*.4))&(np.abs(d0)<12)&(np.abs(d1-d0)<3)&(overl>lens[j]*.55));prior=bool(ortho or pair)
        f=_fit(sm,gx,gy,raw[j],rad,prior)
        if f is not None:
            # reject segments supported by an independently verified circle/arc.
            mid=f['p']+.5*f['l']*f['u'];oncurve=False
            for cx,cy,rr in circles:
                v=mid-np.array([cx,cy]);length=np.linalg.norm(v)
                if abs(length-rr)<max(4.,rad*1.3) and length>0 and abs(np.dot(v/length,f['n']))>.90:oncurve=True;break
            if oncurve:continue
            reasons=[]
            if f['width']>=2.3:reasons.append('blur_perfil_borda')
            if f['median']>.38 or f['p90']>.8:reasons.append('oscilacao_reta_subpixel')
            f['reasons']=reasons;observed.append(f)
            if reasons and f['confidence']>=.32:lines.append(f)
    mask=np.zeros((H,W),np.uint8);regions=[]
    for f in lines:
        p=f['p']+f['n']*f['offset'][1];q=f['p']+f['u']*f['l']+f['n']*(f['offset'][0]*f['l']+f['offset'][1]);kind=3 if len(f['reasons'])>1 else 1 if 'blur_perfil_borda' in f['reasons'] else 2
        cv2.line(mask,tuple(np.rint(p).astype(int)),tuple(np.rint(q).astype(int)),kind,max(2,round(rad)),cv2.LINE_8)
        regions.append({'p':[float(x) for x in p],'q':[float(x) for x in q],'confianca':f['confidence'],'motivos':f['reasons'],'largura_borda_px':f['width'],'erro_mediano_px':f['median'],'especialistas':['perfil_orientado']+(['retificar_reta'] if 'oscilacao_reta_subpixel' in f['reasons'] else [])})
    if proteger is not None:mask[proteger>0]=0
    return {'linhas_detectadas':len(raw),'linhas_observadas':len(observed),'linhas_com_necessidade':len(lines),'abstencao':not bool(lines),'motivo':'sem evidencia suficiente de reta degradada' if not lines else 'evidencia de transicao borrada ou oscilacao de segmento reto','mapa':mask,'regioes':regions,'_linhas':lines,'circulos_protegidos':len(circles),'materiais':'nao inferidos; textura sem reta comprovada abstida','curvas':'protegidas por teste de curvatura e deriva angular','diagnostico_pixel':'avaliado por descontinuidade subpixel suportada; nao remove pixel globalmente'}

def reconstruir(rgb,intensidade=1,proteger=None,max_linhas=600,_diagnostico=None):
    if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or not rgb.size or rgb.shape[0]*rgb.shape[1]>MAX_PIXELS:raise ValueError('imagem RGB8 invalida ou acima de 20MP')
    if type(intensidade) not in (float,int) or not math.isfinite(intensidade) or not 0<=intensidade<=1:raise ValueError('intensidade 0..1')
    if type(max_linhas)!=int or not 1<=max_linhas<=800:raise ValueError('max linhas 1..800')
    H,W=rgb.shape[:2]
    if proteger is not None:
        if not isinstance(proteger,np.ndarray) or proteger.shape!=(H,W) or proteger.dtype.kind not in 'buif' or not np.isfinite(proteger).all() or (proteger<0).any():raise ValueError('mascara invalida')
        proteger=proteger>0
    if intensidade==0:return rgb.copy(),{'linhas_detectadas':0,'linhas_aceitas':0,'cantos':0,'pixels_alterados':0}
    if min(H,W)<12:return rgb.copy(),{'linhas_detectadas':0,'linhas_aceitas':0,'cantos':0,'pixels_alterados':0}
    diag=_diagnostico if _diagnostico is not None else diagnosticar(rgb,proteger,max_linhas)
    lines=diag['_linhas'];linhas_detectadas=diag['linhas_detectadas']
    if not lines:return rgb.copy(),{'linhas_detectadas':linhas_detectadas,'linhas_aceitas':0,'cantos':0,'pixels_alterados':0,'abstencao':True,'motivo':diag['motivo']}
    linhas_gate=[];reprovadas=0
    # Local patches only; profile remapping across normal instead of detail injection.
    delta=np.zeros((H,W,3),np.float32);weights=np.zeros((H,W),np.float32);band=min(8,max(4,max(H,W)/700));unchanged=rgb.astype(np.float32)
    for f in lines:
        p,u,n,l=f['p'],f['u'],f['n'],f['l'];fit=f['offset'];q=p+l*u+n*(fit[0]*l+fit[1]);p2=p+n*fit[1];pad=int(band*2+4);x0=max(0,int(min(p2[0],q[0]))-pad);x1=min(W,int(max(p2[0],q[0]))+pad+1);y0=max(0,int(min(p2[1],q[1]))-pad);y1=min(H,int(max(p2[1],q[1]))+pad+1)
        yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32);T=(xx-p[0])*u[0]+(yy-p[1])*u[1];D=(xx-p[0])*n[0]+(yy-p[1])*n[1]-(fit[0]*T+fit[1]);res=np.interp(T,f['t'],f['res']).astype(np.float32)
        # Compression toward one antialiased edge; exterior stays identical, including glow.
        taper=np.clip(1-abs(D)/band,0,1);end=np.clip(np.minimum(T,l-T)/5,0,1);w=(taper**.85)*end*f['confidence']*intensidade
        if proteger is not None:w[proteger[y0:y1,x0:x1]]=0
        shift=(D*1.45*taper+res)*intensidade;tx=xx+shift*n[0];ty=yy+shift*n[1];new=_sample(rgb,tx,ty).astype(np.float32)
        # Separate edge specialist: reconstruct a thin antialiased transition from colors
        # actually sampled on each flank; gate by sign and measured contrast. Outer halo unchanged.
        side=min(band,max(2.2,f['width']*.95));core=np.clip(1-abs(D)/(side+.01),0,1);center_shift=res-D
        left=_sample(rgb,xx+(center_shift-side)*n[0],yy+(center_shift-side)*n[1]).astype(np.float32);right=_sample(rgb,xx+(center_shift+side)*n[0],yy+(center_shift+side)*n[1]).astype(np.float32)
        lc=.299*left[...,0]+.587*left[...,1]+.114*left[...,2];rc=.299*right[...,0]+.587*right[...,1]+.114*right[...,2];evidence=np.clip((f['pol']*(rc-lc)-5)/25,0,1);alpha=np.clip(.5+D/1.65,0,1);step=left*(1-alpha[...,None])+right*alpha[...,None];mix=core**.55*evidence*.85*intensidade;new=new*(1-mix[...,None])+step*mix[...,None]
        d=(new-unchanged[y0:y1,x0:x1]);preview=np.clip(unchanged[y0:y1,x0:x1]+d*w[...,None],0,255).astype(np.uint8)
        # A/B local, evaluate the actual rendered edge (not gradient amplification alone).
        tt=f['t'];offs=np.arange(-band,band+.01,.5,dtype=np.float32);cent=f['offset'][0]*tt+f['offset'][1];xs=p[0]+u[0]*tt[:,None]+n[0]*(cent[:,None]+offs[None,:])-x0;ys=p[1]+u[1]*tt[:,None]+n[1]*(cent[:,None]+offs[None,:])-y0
        def measure(patch):
            yy=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY).astype(np.float32);gg=.65*yy+.35*patch.max(2).astype(np.float32);Q=_sample(cv2.GaussianBlur(gg,(0,0),.7),xs,ys);R=abs(np.gradient(Q,.5,axis=1));ks=np.argmax(R,axis=1);ws=[]
            for ii,k in enumerate(ks):
                row=R[ii];thr=.5*row[k];aa=bb=k
                while aa>0 and row[aa-1]>thr:aa-=1
                while bb<len(row)-1 and row[bb+1]>thr:bb+=1
                ws.append(.5*(bb-aa+1))
            err=float(np.median(np.abs(offs[ks]-np.median(offs[ks]))));return float(np.median(ws)),err
        wb,eb=measure(rgb[y0:y1,x0:x1]);wa,ea=measure(preview)
        if not (wa<=wb-.20 or (eb>=.4 and ea<=eb-.20)) or wa>wb+.10 or ea>eb+.25:
            reprovadas+=1;continue
        f['gate_local']={'largura_antes_px':wb,'largura_depois_px':wa,'oscilacao_antes_px':eb,'oscilacao_depois_px':ea};linhas_gate.append(f)
        delta[y0:y1,x0:x1]+=d*w[...,None];weights[y0:y1,x0:x1]+=w
    out=np.clip(unchanged+delta/np.maximum(1.,weights)[...,None],0,255)
    # Local corner reconstruction only where orthogonal segment ends and quadrant colors support a planar corner.
    corners=[]
    lines=linhas_gate
    for i,a in enumerate(lines):
      if len(corners)>=100:break
      pa=a['p']+a['n']*a['offset'][1];ua=a['u']+a['n']*a['offset'][0]
      for b in lines[i+1:]:
        if abs(np.dot(a['u'],b['u']))>.22:continue
        pb=b['p']+b['n']*b['offset'][1];ub=b['u']+b['n']*b['offset'][0];mat=np.column_stack((ua,-ub))
        try:ta,tb=np.linalg.solve(mat,pb-pa)
        except np.linalg.LinAlgError:continue
        near=min(abs(ta),abs(ta-a['l']))<band*2 and min(abs(tb),abs(tb-b['l']))<band*2
        if not near:continue
        pt=pa+ta*ua;cx,cy=pt
        if cx<band*2 or cy<band*2 or cx>=W-band*2 or cy>=H-band*2 or any(np.linalg.norm(pt-z)<band*2 for z in corners):continue
        na=a['n'];nb=b['n'];r0=min(5.5,band*.9);samples=[]
        # use observed quadrants, not invented surface colors
        for sa,sb in ((-1,-1),(-1,1),(1,-1),(1,1)):
            xy=pt+r0*(sa*na+sb*nb);samples.append(_sample(rgb,np.array([[xy[0]]],np.float32),np.array([[xy[1]]],np.float32))[0,0].astype(np.float32))
        C=np.array(samples);dist=np.linalg.norm(C[:,None]-C[None,:],axis=2);k=int(np.argmax(dist.mean(1)));other=np.delete(C,k,0);common=other.mean(0);contrast=np.linalg.norm(C[k]-common);spread=np.max(np.linalg.norm(other-common,axis=1));
        if contrast<35 or spread>min(18.,contrast*.32):continue
        # extra confirmation: the original quadrant support is substantial, and at least two segments reach it.
        rr=min(4,band*.7);x0=int(cx-rr);x1=int(cx+rr)+1;y0=int(cy-rr);y1=int(cy+rr)+1;yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32);da=(xx-cx)*na[0]+(yy-cy)*na[1];db=(xx-cx)*nb[0]+(yy-cy)*nb[1];wa=.5+.5*np.tanh(da/.85);wb=.5+.5*np.tanh(db/.85);wq=np.stack([(1-wa)*(1-wb),(1-wa)*wb,wa*(1-wb),wa*wb],axis=2);new=wq@C;blend=np.clip(1-np.sqrt((xx-cx)**2+(yy-cy)**2)/(rr+.1),0,1)*.85*intensidade
        if proteger is not None:blend[proteger[y0:y1,x0:x1]]=0
        out[y0:y1,x0:x1]=out[y0:y1,x0:x1]*(1-blend[...,None])+new*blend[...,None];corners.append(pt)
    out=np.clip(np.rint(out),0,255).astype(np.uint8)
    if proteger is not None:out[proteger]=rgb[proteger]
    return out,{'linhas_detectadas':linhas_detectadas,'linhas_aceitas':len(lines),'linhas_reprovadas_gate':reprovadas,'cantos':len(corners),'cantos_pontos':[[float(v) for v in pt] for pt in corners],'linhas_auditadas':[{'p':[float(v) for v in f['p']],'q':[float(v) for v in f['p']+f['u']*f['l']],**f['gate_local']} for f in lines],'pixels_alterados':int(np.any(out!=rgb,axis=2).sum()),'mediana_erro_linha_px':float(np.median([z['median'] for z in lines])) if lines else None,'preserva_resolucao':True,'geometria_evidenciada':True,'recuperacao_optica':False}


def corrigir(rgb,intensidade=1,proteger=None,max_linhas=600):
    diag=diagnosticar(rgb,proteger,max_linhas);out,info=reconstruir(rgb,intensidade,proteger,max_linhas,_diagnostico=diag)
    diag.pop('_linhas',None);info['diagnostico']={k:v for k,v in diag.items() if k!='mapa'};info['mapa_diagnostico']=diag['mapa'];info['mapa_aplicado']=np.any(out!=rgb,axis=2).astype(np.uint8)*255;return out,info
