"""Local, model-independent visual segmentation contracts (RGB, original pixels)."""
from dataclasses import dataclass
import cv2
import numpy as np

@dataclass
class Region:
    mask: np.ndarray
    engine: str
    score: float | None = None
    object_id: int = 1
    def __post_init__(self):
        self.mask = np.asarray(self.mask, dtype=bool)
        if self.mask.ndim != 2 or not self.mask.size: raise ValueError('Máscara deve ser 2D não vazia')
    def metadata(self):
        ys,xs=np.where(self.mask)
        bbox=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)] if xs.size else None
        return dict(object_id=self.object_id, engine=self.engine, model_score=self.score, area=int(xs.size), bbox_xyxy=bbox, visible=bool(xs.size))

def rgb(image):
    a=np.asarray(image)
    if a.ndim!=3 or a.shape[2]!=3 or a.dtype!=np.uint8 or min(a.shape[:2])<2: raise ValueError('Esperado RGB uint8 H×W×3')
    return np.ascontiguousarray(a)

def box_checked(image, box):
    h,w=image.shape[:2]
    if len(box)!=4: raise ValueError('Retângulo inválido')
    x0,y0,x1,y1=map(int,box)
    if not (0<=x0<x1<=w and 0<=y0<y1<=h): raise ValueError('Retângulo fora da imagem')
    return x0,y0,x1,y1

def grabcut(image, box, positive=(), negative=(), iterations=4):
    a=rgb(image); x0,y0,x1,y1=box_checked(a,box); h,w=a.shape[:2]
    if (x0,y0,x1,y1)==(0,0,w,h): raise ValueError('Deixe fundo fora do retângulo')
    if not 1<=iterations<=20: raise ValueError('Iterações: 1–20')
    mask=np.zeros((h,w),np.uint8); mask[y0:y1,x0:x1]=cv2.GC_PR_FGD
    for points,label in [(positive,cv2.GC_FGD),(negative,cv2.GC_BGD)]:
        for x,y in points:
            if not (0<=x<w and 0<=y<h): raise ValueError('Ponto fora da imagem')
            cv2.circle(mask,(int(x),int(y)),3,label,-1)
    cv2.grabCut(a,mask,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),iterations,cv2.GC_INIT_WITH_MASK)
    return Region((mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD),'opencv-grabcut')

def automatic(image, min_area=64, max_regions=32):
    """Baseline luminance components, NOT semantic object discovery."""
    a=rgb(image); h,w=a.shape[:2]
    if min_area<1 or not 1<=max_regions<=256: raise ValueError('Limites inválidos')
    gray=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    if gray.min()==gray.max(): return []
    _,th=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    found=[]
    for layer in (th,255-th):
        n,labels,stats,_=cv2.connectedComponentsWithStats(layer,8)
        for i in range(1,n):
            area=int(stats[i,cv2.CC_STAT_AREA]); x,y,bw,bh=stats[i,:4]
            if area<min_area or area>=.95*h*w: continue
            if x==0 and y==0 and bw==w and bh==h: continue # likely background
            found.append((area,labels,i))
    found.sort(key=lambda t:-t[0]); return [Region(labels==label,'opencv-otsu-components',object_id=i+1) for i,(_,labels,label) in enumerate(found[:max_regions])]

def attention(image):
    """Non-semantic, normalized local contrast heatmap."""
    gray=cv2.cvtColor(rgb(image),cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    local=np.abs(gray-cv2.GaussianBlur(gray,(0,0),5))
    return (local/local.max()) if local.max()>1e-7 else np.zeros_like(local)

def propagate(previous, current, region):
    """Backward dense optical flow warp; not reliable re-identification."""
    p,c=rgb(previous),rgb(current)
    if p.shape!=c.shape or region.mask.shape!=p.shape[:2]: raise ValueError('Dimensões divergentes')
    g=lambda im: cv2.cvtColor(im,cv2.COLOR_RGB2GRAY)
    flow=cv2.calcOpticalFlowFarneback(g(c),g(p),None,.5,3,21,3,5,1.2,0)
    h,w=c.shape[:2]; x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    m=cv2.remap(region.mask.astype(np.uint8),x+flow[:,:,0],y+flow[:,:,1],cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT)
    return Region(m>0,'opencv-flow-unverified',object_id=region.object_id)

def overlay(image, regions, alpha=.42):
    out=rgb(image).copy(); colors=[(85,230,240),(184,110,255),(255,177,75),(100,240,135)]
    if not 0<=alpha<=1: raise ValueError('Alpha inválido')
    for i,r in enumerate(regions):
        if r.mask.shape!=out.shape[:2]: raise ValueError('Dimensões divergentes')
        color=np.array(colors[i%len(colors)]); out[r.mask]=(out[r.mask]*(1-alpha)+color*alpha).astype(np.uint8)
        contours,_=cv2.findContours(r.mask.astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(out,contours,-1,tuple(map(int,color)),1)
    return out

def metrics(pred, truth):
    a,b=np.asarray(pred,bool),np.asarray(truth,bool)
    if a.shape!=b.shape: raise ValueError('Dimensões divergentes')
    i=np.count_nonzero(a&b); u=np.count_nonzero(a|b); s=np.count_nonzero(a)+np.count_nonzero(b)
    return {'iou':i/u if u else 1., 'dice':2*i/s if s else 1.}
