"""Bounded offline video preview; optical flow is not re-identification."""
import cv2, numpy as np
from .core import automatic, grabcut, overlay, Region

def track_clip(path, *, max_frames=24, min_area=64, box=None):
    if not 1<=max_frames<=48: raise ValueError('Limite de 1 a 48 quadros')
    cap=cv2.VideoCapture(str(path)); prev=None; rs=[]
    try:
        if not cap.isOpened(): raise ValueError('Vídeo inválido ou codec indisponível')
        fps=float(cap.get(cv2.CAP_PROP_FPS)); total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for index in range(max_frames):
            ok,bgr=cap.read()
            if not ok: break
            h,w=bgr.shape[:2]
            if h*w>2_100_000: raise ValueError('Vídeo excede 2,1 MP por quadro; reduza a resolução')
            a=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
            if prev is None:
                rs=[grabcut(a,box)] if box is not None else automatic(a,min_area,8)
            else:
                if a.shape!=prev.shape: raise ValueError('Mudança de resolução durante vídeo')
                gray=lambda x:cv2.cvtColor(x,cv2.COLOR_RGB2GRAY)
                gp,gc=gray(prev),gray(a)
                flow=cv2.calcOpticalFlowFarneback(gc,gp,None,.5,3,21,3,5,1.2,0)
                forward=cv2.calcOpticalFlowFarneback(gp,gc,None,.5,3,21,3,5,1.2,0)
                edges=cv2.Canny(gp,40,120)>0
                y,x=np.indices((h,w),dtype=np.float32); tracked=[]
                for r in rs:
                    m=r.mask.astype(np.uint8); nearby=cv2.dilate(m,np.ones((3,3),np.uint8))>0
                    vectors=forward[edges&nearby]
                    # Uniform interiors lack reliable dense flow. Use robust boundary translation
                    # when enough edges agree; otherwise retain dense backward warp.
                    if len(vectors)>=12:
                        dx,dy=np.median(vectors,axis=0); residual=np.linalg.norm(vectors-[dx,dy],axis=1)
                    else: residual=np.array([np.inf]); dx=dy=0.
                    if np.median(residual)<1.5 and np.hypot(dx,dy)>=.5:
                        moved=cv2.warpAffine(m,np.float32([[1,0,dx],[0,1,dy]]),(w,h),flags=cv2.INTER_NEAREST)
                    else: moved=cv2.remap(m,x+flow[:,:,0],y+flow[:,:,1],cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT)
                    tracked.append(Region(moved>0,'opencv-flow-unverified',object_id=r.object_id))
                rs=tracked
            prev=a
            yield {'index':index,'fps':fps if np.isfinite(fps) and fps>0 else None,'reported_total':total if total>0 else None,'original':a,'result':overlay(a,rs),'regions':[r.metadata() for r in rs]}
        if prev is None: raise ValueError('Nenhum quadro decodificado')
    finally: cap.release()
