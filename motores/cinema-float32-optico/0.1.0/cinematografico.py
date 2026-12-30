"""CINEMA float32: tratamento estético óptico SDR, não restauração de detalhe ausente.
Linearização sRGB real, bloom multiescala a partir dos brilhos existentes, halation
suave e compressão de altas luzes; preservação de resolução e máscara.
A compressão é curva de joelho suave própria (não ACES/AgX). Sem rede/modelos.
"""
import math
import cv2
import numpy as np
MAX_PIXELS=20_000_000

def linearizar(s):
    s=np.asarray(s,dtype=np.float32)
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4).astype(np.float32)

def codificar(x):
    x=np.maximum(np.asarray(x,dtype=np.float32),0)
    return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055).astype(np.float32)

def luminancia(bgr):
    return .0722*bgr[...,0]+.7152*bgr[...,1]+.2126*bgr[...,2]

def tratar(bgr,intensidade=.55,proteger=None,dither=False,perfil="suave"):
    if not isinstance(bgr,np.ndarray) or bgr.dtype!=np.uint8 or bgr.ndim!=3 or bgr.shape[2]!=3 or not bgr.size or bgr.shape[0]*bgr.shape[1]>MAX_PIXELS:raise ValueError("imagem BGR8 invalida ou acima de 20 MP")
    if type(intensidade) not in (int,float) or not math.isfinite(intensidade) or not 0<=intensidade<=1:raise ValueError("intensidade deve estar entre zero e um")
    if perfil not in ("suave","neon"):raise ValueError("perfil cinema deve ser suave ou neon")
    limite,ganho_bloom,ganho_halation=(.030,.065,.014) if perfil=="suave" else (.065,.18,.035)
    H,W=bgr.shape[:2];
    if proteger is not None:
        if not isinstance(proteger,np.ndarray) or proteger.shape!=(H,W) or proteger.dtype.kind not in "buif" or not np.isfinite(proteger).all() or (proteger<0).any():raise ValueError("mascara de protecao invalida")
        proteger=proteger>0
    if intensidade==0:return bgr.copy(),{"metodo":"cinema linear float32","ampliacao":False,"recuperacao_optica":False,"pixels_alterados":0,"perfil":perfil,"tone_map":"joelho suave próprio, não ACES/AgX"}
    # Processar tiles com bordas de contexto > 4 sigma, para não produzir costuras.
    escala=min(1.5,max(.35,max(H,W)/3840));sigmas=(2.2*escala,7*escala,20*escala);pad=int(math.ceil(4*max(sigmas)))+4;lado=640;out=np.empty_like(bgr)
    for y in range(0,H,lado):
      for x in range(0,W,lado):
        y0=max(0,y-pad);x0=max(0,x-pad);y1=min(H,y+lado+pad);x1=min(W,x+lado+pad);a=bgr[y0:y1,x0:x1];lin=linearizar(a.astype(np.float32)/255.)
        L=luminancia(lin);peak=np.max(lin,axis=2)
        # Foco em emissores realmente presentes: luminância e canal máximo. Sem halo artificial no preto distante.
        gate=np.clip((.65*peak+.35*L-.40)/.45,0,1);gate=gate*gate*(3-2*gate);hot=lin*gate[...,None];
        if proteger is not None:hot[proteger[y0:y1,x0:x1]]=0
        glow=sum(wt*cv2.GaussianBlur(hot,(0,0),sg) for wt,sg in zip((.52,.33,.15),sigmas))
        # Halation discreta de altas luzes quentes; o matiz do brilho vem do pixel de origem.
        warm=hot.copy();warm[...,0]*=.82;warm[...,1]*=.94;warm[...,2]*=1.08;halation=cv2.GaussianBlur(warm,(0,0),12*escala)
        # Só adição limitada em torno de brilhos. Protege o núcleo emissivo de perder contraste.
        bloom=np.minimum(limite, ganho_bloom*glow+ganho_halation*halation)*(1-.80*np.clip(L/.65,0,1))[...,None]
        candidate=lin+float(intensidade)*bloom
        # Joelho suave: se a adição ultrapassar branco, comprimir SOMENTE o acréscimo restante
        # mantendo cor por razão de canais. Não retoneia as sombras SDR já desenvolvidas.
        avail=np.maximum(1-lin,0); inc=np.maximum(candidate-lin,0); candidate=lin+avail*(-np.expm1(-inc/(avail+1e-6)))
        s=codificar(candidate)*255
        if dither:
            yy,xx=np.indices(s.shape[:2]);bayer=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32);noise=((bayer[(yy+y0)%4,(xx+x0)%4]+.5)/16-.5)*.65
            # Não pontilhar os pixels que não receberam brilho.
            s+=noise[...,None]*(np.max(candidate-lin,axis=2)>1e-5)[...,None]
        b=np.clip(np.rint(s),0,255).astype(np.uint8);h=min(lado,H-y);w=min(lado,W-x);out[y:y+h,x:x+w]=b[y-y0:y-y0+h,x-x0:x-x0+w]
    if proteger is not None:out[proteger]=bgr[proteger]
    return out,{"metodo":"linear sRGB float32; bloom 3 escalas; halation discreta","tone_map":"compressão exponencial suave do incremento SDR, não ACES/AgX","ampliacao":False,"recuperacao_optica":False,"pixels_alterados":int(np.any(out!=bgr,axis=2).sum()),"perfil":perfil,"intensidade":float(intensidade),"dither":bool(dither)}


def cinema(bgr, intensidade=0.5, proteger=None, perfil="suave"):
    """Adaptador CIS/FOTON: imagem BGR uint8, dimensoes preservadas."""
    return tratar(bgr,intensidade,proteger,perfil=perfil)[0]
