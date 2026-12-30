"""Realce seletivo de detalhes existentes, sem reconstruir reflexos nem redimensionar.
Receita experimental validada por regressao sintetica e comparacao de fundos.
"""
import math
import cv2
import numpy as np
MAX_PIXELS=20_000_000

def realcar(bgr, intensidade=1.0, proteger=None):
    if not isinstance(bgr,np.ndarray) or bgr.dtype!=np.uint8 or bgr.ndim!=3 or bgr.shape[2]!=3 or not bgr.size or bgr.shape[0]*bgr.shape[1]>MAX_PIXELS:
        raise ValueError("imagem BGR invalida ou acima de 20 MP")
    if type(intensidade) not in (int,float) or not math.isfinite(intensidade) or not 0<=intensidade<=1.5:raise ValueError("intensidade deve estar entre 0 e 1,5")
    H,W=bgr.shape[:2]
    if proteger is not None:
        if not isinstance(proteger,np.ndarray) or proteger.shape!=(H,W) or proteger.dtype.kind not in "buif" or not np.isfinite(proteger).all() or (proteger<0).any():raise ValueError("mascara de protecao invalida")
        proteger=proteger>0
    if intensidade==0:return bgr.copy()
    out=np.empty_like(bgr); margem=32; lado=768
    # Mesma formula nativa CIS realce: sigma dependente da resolucao, coeficiente nitidez=6.
    sig=min(5.,.8+1.2*max(H,W)/2400.)
    for y in range(0,H,lado):
        for x in range(0,W,lado):
            y0=max(0,y-margem);x0=max(0,x-margem);y1=min(H,y+lado+margem);x1=min(W,x+lado+margem)
            a=bgr[y0:y1,x0:x1]; native=cv2.addWeighted(a,1.54,cv2.GaussianBlur(a,(0,0),sig),-.54,0)
            L=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32);N=cv2.cvtColor(native,cv2.COLOR_BGR2GRAY).astype(np.float32)
            smooth=cv2.GaussianBlur(L,(0,0),1.15);dx=cv2.Sobel(smooth,cv2.CV_32F,1,0,ksize=3,scale=.125);dy=cv2.Sobel(smooth,cv2.CV_32F,0,1,ksize=3,scale=.125)
            edge=cv2.GaussianBlur(cv2.magnitude(dx,dy),(0,0),1.4);gate=np.clip((edge-.4)/3,0,1);coarse=cv2.GaussianBlur(L,(0,0),4.5)
            d=(.75*(N-L)+.7*(L-smooth)+.25*(L-coarse))*gate*intensidade
            lo=cv2.erode(L,np.ones((7,7),np.uint8));hi=cv2.dilate(L,np.ones((7,7),np.uint8));d=np.clip(d,np.maximum(lo-L,-12),np.minimum(hi-L,12))
            d=np.minimum(np.maximum(d,-a.min(2).astype(np.float32)),255-a.max(2).astype(np.float32))
            b=np.round(a.astype(np.float32)+d[...,None]).clip(0,255).astype(np.uint8)
            h=min(lado,H-y);w=min(lado,W-x);out[y:y+h,x:x+w]=b[y-y0:y-y0+h,x-x0:x-x0+w]
    if proteger is not None:out[proteger]=bgr[proteger]
    return out


def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("dados deve ser objeto")
        d=entrada["dados"];g=d.get("grade");v=d.get("intensidade",1.0)
        if not isinstance(g,list) or not 1<=len(g)<=256 or not isinstance(g[0],list) or not 1<=len(g[0])<=256:raise ValueError("grade RGB retangular de 1 a 256 por eixo")
        h,w=len(g),len(g[0]);
        if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError("pixels RGB inteiros de 0 a 255; grade retangular")
        a=np.asarray(g,dtype=np.uint8);prot=d.get("proteger");
        if prot is not None:
            if not isinstance(prot,list) or len(prot)!=h or any(not isinstance(row,list) or len(row)!=w or any(type(z)!=bool for z in row) for row in prot):raise ValueError("proteger deve ser grade booleana da mesma dimensao")
            prot=np.asarray(prot,dtype=bool)
        cv2.setNumThreads(1);b=cv2.cvtColor(realcar(cv2.cvtColor(a,cv2.COLOR_RGB2BGR),v,prot),cv2.COLOR_BGR2RGB)
        return {"resultado":{"largura":w,"altura":h,"grade":b.tolist(),"pixels_realce_detalhes":int(np.any(b!=a,axis=2).sum()),"detalhe_optico_recuperado":False},"etapas":["validacao","realce_seletivo","protecao","auditoria"]}
    except (ValueError, TypeError, OverflowError, cv2.error) as e:return {"erro":str(e)}
