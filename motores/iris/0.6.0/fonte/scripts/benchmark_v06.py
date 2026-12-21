"""Offline evidence: photographs and controlled motion/occlusion, not real filmed video."""
import json,time,statistics,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
from skimage import data
from iris.core import grabcut,overlay,metrics
from iris.recovery import recover_clip

out=Path('evidencias/v06');out.mkdir(parents=True,exist_ok=True)
cv2.setNumThreads(2);cv2.setRNGSeed(6)
photo=cv2.resize(data.coffee(),(500,334));Image.fromarray(photo).save(out/'foto_cafe.png')
# Manually drawn approximate outline from the photo, not official ground truth.
poly=np.array([(151,13),(221,6),(283,16),(324,48),(352,74),(378,104),(397,153),(402,203),(387,241),(362,269),(328,294),(286,316),(227,328),(172,324),(125,306),(88,277),(64,240),(54,196),(62,148),(80,112),(106,81),(140,61)],np.int32)
ref=np.zeros(photo.shape[:2],np.uint8);cv2.fillPoly(ref,[poly],1)
box=[48,3,409,331];t=time.perf_counter();r=grabcut(photo,box);ms=(time.perf_counter()-t)*1000
Image.fromarray(r.mask.astype(np.uint8)*255).save(out/'foto_mascara.png');Image.fromarray(ref*255).save(out/'foto_referencia_aproximada.png');Image.fromarray(overlay(photo,[r])).save(out/'foto_resultado.png')
report={'photograph':{'source':'skimage.data.coffee (real photo)','box':box,'ms':ms,'area':int(r.mask.sum()),'approx_reference':metrics(r.mask,ref)},'video_type':'controlled simulation from real photograph; NOT filmed video','frames':[]}
# Photograph translated onto a larger canvas; opaque occlusion is deliberately artificial.
base=np.zeros((440,640,3),np.uint8);base[50:384,50:550]=photo
box=[x+50 for x in box]; truth=np.zeros(base.shape[:2],np.uint8);truth[50:384,50:550]=ref
path=out/'oclusao_controlada.avi';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(640,440));assert writer.isOpened();truths=[]
for i in range(24):
 dx=i*2;dy=0;m=np.float32([[1,0,dx],[0,1,dy]]);a=cv2.warpAffine(base,m,(640,440));g=cv2.warpAffine(truth,m,(640,440),flags=cv2.INTER_NEAREST)>0
 if 8<=i<=13:
  a[45:390,45:620]=[35,35,35];g[:]=False
 truths.append(g);writer.write(cv2.cvtColor(a,cv2.COLOR_RGB2BGR))
writer.release();writer=cv2.VideoWriter(str(out/'oclusao_resultado.avi'),cv2.VideoWriter_fourcc(*'MJPG'),10,(640,440));assert writer.isOpened()
for f in recover_clip(path,box,max_frames=24):
 i=f['index'];m=f['mask'];q=f['recovery'];report['frames'].append({'index':i,**q,**metrics(m,truths[i]),'expected_visible':bool(truths[i].any())});a=f['result'].copy();cv2.putText(a,f"{i:02d} {q['state']} {q['ms']:.1f} ms",(10,25),cv2.FONT_HERSHEY_SIMPLEX,.6,(80,230,220),2);writer.write(cv2.cvtColor(a,cv2.COLOR_RGB2BGR))
 if i in [0,7,8,13,14,23]:Image.fromarray(a).save(out/f'quadro_{i:02}.png')
writer.release();rows=report['frames'];visible=[x for x in rows if x['expected_visible']];hidden=[x for x in rows if not x['expected_visible']];report['summary']={'frames':len(rows),'visible_iou_mean_approx':statistics.mean(x['iou'] for x in visible),'occluded_false_mask_frames':sum(x['iou']<1 for x in hidden),'mean_ms':statistics.mean(x['ms'] for x in rows),'median_ms':statistics.median(x['ms'] for x in rows),'recovery_frames':[x['index'] for x in rows if x['state']=='recovered_candidate'],'video_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};(out/'metricas.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='frames'},indent=2))
