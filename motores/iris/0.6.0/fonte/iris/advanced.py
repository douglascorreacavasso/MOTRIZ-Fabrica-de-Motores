"""CPU tools with explicit provenance: alpha approximation, depth statistics and exchange."""
import hashlib
import cv2
import numpy as np
from .core import rgb, Region


def alpha_matte(image, trimap):
    """Nearest foreground/background RGB projection; unknown pixels only.

    This is a local color-model approximation, not a learned matting model.
    Trimap values are exactly 0 (background), 128 (unknown), 255 (foreground).
    """
    a=rgb(image); t=np.asarray(trimap)
    if t.shape!=a.shape[:2] or not np.isin(t,[0,128,255]).all():
        raise ValueError('Trimap deve ter a mesma dimensão e valores 0, 128 e 255')
    fg,bg,unknown=t==255,t==0,t==128
    if not fg.any() or not bg.any(): raise ValueError('Trimap requer sementes de figura e fundo')
    def nearest(seed):
        _, labels=cv2.distanceTransformWithLabels((~seed).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        lut=np.zeros((int(labels.max())+1,3),np.float32)
        lut[labels[seed]]=a[seed]
        return lut[labels[unknown]]
    out=fg.astype(np.float32)
    if unknown.any():
        f,b=nearest(fg),nearest(bg); delta=f-b
        denom=(delta*delta).sum(1)
        values=np.divide(((a[unknown].astype(np.float32)-b)*delta).sum(1),denom,out=np.full(len(denom),.5,np.float32),where=denom>1e-6)
        out[unknown]=np.clip(values,0,1)
    return out


def mask_trimap(mask,radius=3):
    m=np.asarray(mask,dtype=np.uint8)
    if m.ndim!=2 or not 1<=radius<=32: raise ValueError('Máscara ou raio inválido')
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1))
    inner=cv2.erode(m,k,borderType=cv2.BORDER_CONSTANT,borderValue=0)>0
    outer=cv2.dilate(m,k,borderType=cv2.BORDER_CONSTANT,borderValue=0)>0
    t=np.full(m.shape,128,np.uint8); t[inner]=255;t[~outer]=0
    return t


def depth_stats(depth,regions):
    """Imported normalized map; no metric-depth or camera calibration claim."""
    a=np.asarray(depth)
    if a.ndim!=2 or not a.size or not np.isfinite(a).all() or a.min()<0 or a.max()>1:
        raise ValueError('Mapa de profundidade relativo deve estar entre 0 e 1')
    rows=[]
    for r in regions:
        if r.mask.shape!=a.shape: raise ValueError('Mapa e máscara com dimensões diferentes')
        v=a[r.mask]; rows.append({'object_id':r.object_id,'samples':int(v.size),'median':float(np.median(v)) if v.size else None,'min':float(v.min()) if v.size else None,'max':float(v.max()) if v.size else None})
    return rows


def exchange(image,regions,operation):
    a=rgb(image); h,w=a.shape[:2]; rows=[]
    for r in regions:
        if r.mask.shape!=(h,w): raise ValueError('Dimensões divergentes')
        flat=r.mask.ravel().astype(np.uint8); changes=np.flatnonzero(np.diff(flat))+1
        if len(changes)>250_000: raise ValueError('Máscara muito fragmentada para RLE; exporte PNG individual')
        lengths=np.diff(np.r_[0,changes,flat.size]).astype(int).tolist()
        if flat[0]: lengths.insert(0,0)
        rows.append({**r.metadata(),'mask_rle':lengths,'mask_sha256':hashlib.sha256(flat.tobytes()).hexdigest()})
    return {'schema':'iris.regions/1','image_sha256':hashlib.sha256(a.tobytes()).hexdigest(),'image_encoding':'RGB uint8 row-major','width':w,'height':h,'coordinate_system':'xyxy half-open original pixels','mask_encoding':'row-major alternating 0/1 run lengths starting at 0','operation':operation,'regions':rows}


def appearance(image,region):
    a=rgb(image)
    if region.mask.shape!=a.shape[:2] or not region.mask.any(): raise ValueError('Região inválida')
    # Joint HSV histogram is a simple visual descriptor, not a learned identity.
    hsv=cv2.cvtColor(a,cv2.COLOR_RGB2HSV)
    hist=cv2.calcHist([hsv],[0,1,2],region.mask.astype(np.uint8),[12,4,4],[0,180,0,256,0,256]).ravel()
    return hist/hist.sum()


def similarity(image,regions,reference,reference_regions):
    refs=[(r.object_id,appearance(reference,r)) for r in reference_regions if r.mask.any()]; rows=[]
    for r in regions:
        if not r.mask.any(): continue
        desc=appearance(image,r)
        scores=[(rid,float(np.minimum(desc,d).sum())) for rid,d in refs]
        scores.sort(key=lambda x:(-x[1],x[0]))
        rows.append({'object_id':r.object_id,'matches':[{'reference_id':rid,'similarity':round(score,6)} for rid,score in scores[:3]]})
    return rows


def associate(previous, current, old, new):
    """Conservative one-to-one visual association; reject ambiguous candidates.

    IDs are local to two frames. Missing detection is not proof of occlusion.
    """
    p,c=rgb(previous),rgb(current)
    if p.shape!=c.shape: raise ValueError('Quadros com dimensões divergentes')
    old=[r for r in old if r.mask.any()]; new=[r for r in new if r.mask.any()]
    def center(r):
        x0,y0,x1,y1=r.metadata()['bbox_xyxy']; return np.array([(x0+x1)/2,(y0+y1)/2])
    diag=np.hypot(*p.shape[:2]); scores=np.zeros((len(old),len(new)))
    old_features=[(appearance(p,r),center(r),int(r.mask.sum())) for r in old]
    new_features=[(appearance(c,r),center(r),int(r.mask.sum())) for r in new]
    for i,(h,cp,ap) in enumerate(old_features):
        for j,(h2,cc,ac) in enumerate(new_features):
            color=float(np.minimum(h,h2).sum()); dist=np.linalg.norm(cp-cc)/diag
            ar=min(ap,ac)/max(ap,ac)
            if color>=.65 and dist<=.30 and ar>=.4: scores[i,j]=.65*color+.2*ar+.15*(1-dist/.30)
    rows=[]; tracked=[]; used=set()
    for i,r in enumerate(old):
        candidates=np.argsort(-scores[i]); j=int(candidates[0]) if len(candidates) else -1
        ok=False
        if j>=0 and scores[i,j]>=.70:
            row_margin=scores[i,j]-(scores[i,candidates[1]] if len(candidates)>1 else 0)
            col=np.sort(scores[:,j]); col_margin=col[-1]-(col[-2] if len(col)>1 else 0)
            ok=row_margin>=.08 and col_margin>=.08 and int(np.argmax(scores[:,j]))==i and j not in used
        if ok:
            used.add(j); tracked.append(Region(new[j].mask,'opencv-association',object_id=r.object_id));rows.append({'object_id':r.object_id,'state':'matched_candidate','score':round(float(scores[i,j]),6)})
        else: rows.append({'object_id':r.object_id,'state':'not_confirmed','score':None})
    return tracked,rows


def descriptors(image, regions):
    return [{'object_id':r.object_id,'histogram':appearance(image,r).tolist()} for r in regions if r.mask.any()]


def recall(image,regions,records):
    """Compare explicit local descriptor records; no biometric identity or neural training."""
    if not isinstance(records,list) or len(records)>100: raise ValueError('Memória: limite de 100 registros')
    ref=[]
    for row in records:
        h=np.asarray(row['histogram'],dtype=np.float32)
        if h.shape!=(192,) or not np.isfinite(h).all() or (h<0).any() or not np.isclose(h.sum(),1,atol=1e-4): raise ValueError('Descritor inválido')
        label=row['label']; rid=row['id']
        if not isinstance(label,str) or len(label)>80 or not isinstance(rid,str) or len(rid)>100: raise ValueError('Identificador inválido')
        ref.append((rid,label,h))
    out=[]
    for r in regions:
        if not r.mask.any():continue
        h=appearance(image,r)
        matches=[{'id':rid,'label':label,'similarity':round(float(np.minimum(h,v).sum()),6)} for rid,label,v in ref]
        matches.sort(key=lambda x:(-x['similarity'],x['id']))
        out.append({'object_id':r.object_id,'matches':matches[:3]})
    return out
