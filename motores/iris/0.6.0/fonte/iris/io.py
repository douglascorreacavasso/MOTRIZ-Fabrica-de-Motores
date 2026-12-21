from pathlib import Path
from PIL import Image, ImageOps
import hashlib,json,datetime
import numpy as np
from .core import rgb,overlay

def load_image(path):
    with Image.open(path) as im:
        if im.width*im.height>40_000_000: raise ValueError('Imagem acima do limite de 40 MP')
        return np.array(ImageOps.exif_transpose(im).convert('RGB'))

def export(image,regions,directory):
    a=rgb(image); dest=Path(directory); dest.mkdir(parents=True,exist_ok=False)
    records=[]
    for i,r in enumerate(regions):
        if r.mask.shape!=a.shape[:2]: raise ValueError('Dimensões divergentes')
        name=f'mask_{i+1:03}.png'; Image.fromarray(r.mask.astype(np.uint8)*255).save(dest/name)
        cut=np.dstack((a,r.mask.astype(np.uint8)*255)); Image.fromarray(cut).save(dest/f'cut_{i+1:03}.png')
        records.append({**r.metadata(),'mask':name,'cutout':f'cut_{i+1:03}.png'})
    Image.fromarray(overlay(a,regions)).save(dest/'overlay.png')
    result={'schema':'iris.region-set/1','width':a.shape[1],'height':a.shape[0],'image_rgb_sha256':hashlib.sha256(a.tobytes()).hexdigest(),'coordinate_system':'original image pixels; xyxy half-open','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'regions':records}
    (dest/'regions.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    return result
