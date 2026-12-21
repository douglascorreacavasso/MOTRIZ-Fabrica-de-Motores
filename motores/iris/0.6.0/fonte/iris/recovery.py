"""Conservative single-template recovery: fixed scale, no semantic identity claim."""
import time
import cv2
import numpy as np
from .core import rgb, box_checked, Region, grabcut, overlay

class RecoveryTracker:
    def __init__(self, image, box, *, threshold=.80, margin=.08, max_gap=24):
        a=rgb(image); x0,y0,x1,y1=box_checked(a,box)
        if not (0<threshold<=1 and 0<=margin<=1 and 1<=max_gap<=120):
            raise ValueError('Parâmetros de recuperação inválidos')
        self.template=cv2.cvtColor(a[y0:y1,x0:x1],cv2.COLOR_RGB2GRAY)
        if min(self.template.shape)<8 or self.template.std()<5:
            raise ValueError('Selecione região texturizada de pelo menos 8×8 pixels')
        self.initial=grabcut(a,box).mask[y0:y1,x0:x1].copy()
        if not self.initial.any(): raise ValueError('Máscara inicial vazia')
        self.shape=a.shape; self.threshold=threshold; self.margin=margin; self.max_gap=max_gap; self.gap=0; self.expired=False
    def update(self,image):
        a=rgb(image)
        if a.shape!=self.shape: raise ValueError('Dimensões divergentes')
        start=time.perf_counter(); h,w=self.template.shape
        mask=np.zeros(a.shape[:2],bool); score=None; separation=None; state='expired' if self.expired else 'lost'
        if not self.expired:
            g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
            m=cv2.matchTemplate(g,self.template,cv2.TM_CCOEFF_NORMED)
            _,score,_,(x,y)=cv2.minMaxLoc(m); score=float(score)
            other=m.copy(); other[max(0,y-h//2):y+h//2+1,max(0,x-w//2):x+w//2+1]=-np.inf
            second=float(other.max()); separation=score-second if np.isfinite(second) else 2.
            if score>=self.threshold and separation>=self.margin:
                mask[y:y+h,x:x+w]=self.initial
                state='recovered_candidate' if self.gap else 'tracked_candidate';self.gap=0
            else:
                self.gap+=1
                if self.gap>=self.max_gap:self.expired=True;state='expired'
        r=Region(mask,'opencv-template-recovery',object_id=1)
        return r,{'state':state,'similarity':score,'margin':separation,'gap':self.gap,'ms':round((time.perf_counter()-start)*1000,3)}

def recover_clip(path,box,*,max_frames=24,threshold=.80,margin=.08,max_gap=24):
    if not 1<=max_frames<=48: raise ValueError('Limite de 1 a 48 quadros')
    cap=cv2.VideoCapture(str(path)); tracker=None
    try:
        if not cap.isOpened(): raise ValueError('Vídeo inválido ou codec indisponível')
        for i in range(max_frames):
            ok,bgr=cap.read()
            if not ok:break
            if bgr.shape[0]*bgr.shape[1]>2_100_000: raise ValueError('Vídeo excede 2,1 MP')
            a=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
            if tracker is None:tracker=RecoveryTracker(a,box,threshold=threshold,margin=margin,max_gap=max_gap)
            r,d=tracker.update(a)
            yield {'index':i,'original':a,'result':overlay(a,[r]),'regions':[r.metadata()],'mask':r.mask,'recovery':d}
        if tracker is None:raise ValueError('Nenhum quadro decodificado')
    finally:cap.release()
