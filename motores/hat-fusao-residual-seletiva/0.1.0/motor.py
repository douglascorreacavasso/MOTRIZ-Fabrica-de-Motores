"""Residual GAN fusion with structural agreement, bounded, preserves base color/geometry. Experimental, not optical restoration."""
import cv2,numpy as np

def fusion(base,gan,intensity=.65):
    if not isinstance(base,np.ndarray) or not isinstance(gan,np.ndarray) or base.shape!=gan.shape or base.dtype!=np.uint8 or gan.dtype!=np.uint8 or base.ndim!=3 or base.shape[2]!=3:raise ValueError("same aligned RGB uint8 shape required")
    if type(intensity) not in (float,int) or not 0<=intensity<=1:raise ValueError("0..1 intensity")
    if intensity==0:return base.copy(),{'eligible_fraction':0.,'changed_fraction':0.}
    a=cv2.cvtColor(base,cv2.COLOR_RGB2GRAY).astype(np.float32);b=cv2.cvtColor(gan,cv2.COLOR_RGB2GRAY).astype(np.float32)
    def grad(x):
        z=cv2.GaussianBlur(x,(0,0),.8);gx=cv2.Sobel(z,cv2.CV_32F,1,0,ksize=3,scale=.125);gy=cv2.Sobel(z,cv2.CV_32F,0,1,ksize=3,scale=.125);return gx,gy,cv2.magnitude(gx,gy)
    ax,ay,am=grad(a);bx,by,bm=grad(b)
    align=(ax*bx+ay*by)/(am*bm+.001);ratio=(bm+.1)/(am+.1)
    support=np.clip((am-1.0)/3,0,1);cosgate=np.clip((align-.72)/.25,0,1)
    ratio_gate=np.minimum(np.clip((ratio-.35)/.4,0,1),np.clip((3.5-ratio)/1.8,0,1))
    low_a=cv2.GaussianBlur(a,(0,0),2.5);low_b=cv2.GaussianBlur(b,(0,0),2.5)
    # Reject changed local illumination and displaced transition; no GAN color changes.
    lowdiff=np.abs(low_a-low_b);tone_gate=np.clip((7-lowdiff)/5,0,1)
    ha=a-low_a;hb=b-low_b;sign_gate=(ha*hb>=0).astype(np.float32)
    gate=support*cosgate*ratio_gate*tone_gate*sign_gate
    # Only high-frequency residual and bounded local range; no global GAN blend.
    delta=(hb-ha)*gate*float(intensity);delta=np.clip(delta,-5,5)
    # high-frequency relation only; prevent mean local color/luma drift
    delta=(delta-cv2.GaussianBlur(delta,(0,0),5))*gate
    lo=cv2.erode(a,np.ones((7,7),np.uint8));hi=cv2.dilate(a,np.ones((7,7),np.uint8));delta=np.clip(delta,lo-a,hi-a)
    delta=np.minimum(np.maximum(delta,-base.min(2).astype(np.float32)),255-base.max(2).astype(np.float32))
    out=np.clip(np.round(base.astype(np.float32)+delta[...,None]),0,255).astype(np.uint8)
    return out,{'eligible_fraction':float(np.mean(gate>.15)),'changed_fraction':float(np.mean(np.any(out!=base,2))),'delta_luma_max':float(np.max(np.abs(delta))),'mean_luma_delta':float(np.mean(delta))}

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("dados objeto obrigatorio")
        d=entrada["dados"]
        if d.get("aceita_experimental") is not True:raise ValueError("aceite experimental explicito obrigatorio")
        def arr(g):
            if not isinstance(g,list) or not 1<=len(g)<=256 or not isinstance(g[0],list) or not 1<=len(g[0])<=256:raise ValueError("grade RGB 1..256 por eixo")
            w=len(g[0]);
            if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError("RGB inteiros 0..255; grade retangular")
            return np.array(g,dtype=np.uint8)
        a=arr(d.get("base"));b=arr(d.get("candidato_gan"));out,info=fusion(a,b,d.get("intensidade",.65))
        return {"resultado":{"largura":out.shape[1],"altura":out.shape[0],"grade":out.tolist(),"info":info,"robustez_aprovada":False,"recuperacao_optica_comprovada":False},"etapas":["validacao_alinhamento_declarado","gradiente_orientacao","residual_limitado","preservacao_croma","auditoria_experimental"]}
    except (ValueError,TypeError,RuntimeError,cv2.error) as e:return {"erro":str(e)}
