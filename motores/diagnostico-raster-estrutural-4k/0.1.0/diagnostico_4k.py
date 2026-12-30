"""Diagnostico amostral de alta redundancia de 4K, sem inferir detalhe optico ou origem.
Compara reducao por area/reconstrucao bicubica na MESMA geometria. Nunca grava imagem.
"""
import cv2,numpy as np

def diagnosticar(bgr):
    if not isinstance(bgr,np.ndarray) or bgr.dtype!=np.uint8 or bgr.ndim!=3 or bgr.shape[2]!=3 or not bgr.size or bgr.shape[0]*bgr.shape[1]>20_000_000:raise ValueError("imagem BGR8 invalida ou acima de 20 MP")
    h,w=bgr.shape[:2];g=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY);base=cv2.Laplacian(g,cv2.CV_32F);base_energy=float(np.mean(np.abs(base)));itens=[]
    for f in (.5,.25):
        ww,hh=max(1,round(w*f)),max(1,round(h*f));down=cv2.resize(bgr,(ww,hh),interpolation=cv2.INTER_AREA);up=cv2.resize(down,(w,h),interpolation=cv2.INTER_CUBIC)
        mae=float(np.mean(cv2.absdiff(bgr,up)));psnr=float(cv2.PSNR(bgr,up));gu=cv2.cvtColor(up,cv2.COLOR_BGR2GRAY);energy=float(np.mean(np.abs(cv2.Laplacian(gu,cv2.CV_32F))))
        itens.append(dict(fracao=f,temporario=[ww,hh],comparado=[w,h],mae=mae,psnr=psnr,energia_bordas_relativa=energy/max(.001,base_energy),candidato=psnr>=38 and mae<=2.8))
    reduz=next((x["fracao"] for x in reversed(itens) if x["candidato"]),None)
    return dict(dimensoes=[w,h],energia_bordas=base_energy,comparacoes=itens,redundancia=reduz is not None,fracao_ensaio=reduz,nota="redundancia de amostras, nao prova fonte optica; desfoque intencional tambem pode passar. Somente ensaio, nao reduzir arquivo final automaticamente")
