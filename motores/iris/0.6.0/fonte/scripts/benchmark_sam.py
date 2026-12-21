"""Real SAM only; writes masks and per-frame wall time, never emulates inference."""
import argparse,json,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from iris.runtime import segment,status
from iris.core import overlay,metrics

def main():
 p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--box',nargs=4,type=int,required=True);p.add_argument('--out',required=True);p.add_argument('--frames',type=int,default=24);p.add_argument('--truth-dir');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 if not 1<=a.frames<=48:raise ValueError('1–48 quadros')
 st=status()
 if not(st['package'] and st['checkpoint']):raise SystemExit('SAM indisponível: '+json.dumps(st))
 cap=None
 try:
  try:
   with Image.open(a.input) as im: frames=[np.array(im.convert('RGB'))]
  except OSError:
   cap=cv2.VideoCapture(a.input);frames=[]
   for _ in range(a.frames):
    ok,b=cap.read()
    if not ok:break
    frames.append(cv2.cvtColor(b,cv2.COLOR_BGR2RGB))
  if not frames:raise ValueError('Entrada sem quadros')
  report=[]
  for i,im in enumerate(frames):
   t=time.perf_counter();r=segment(im,'sam2.1',box=a.box)[0];ms=(time.perf_counter()-t)*1000
   Image.fromarray(r.mask.astype('uint8')*255).save(out/f'mask_{i:04}.png');Image.fromarray(overlay(im,[r])).save(out/f'overlay_{i:04}.png');row={'frame':i,'ms':ms,'engine':r.engine,'cold_start':i==0,**r.metadata()}
   if a.truth_dir:
    ref=Path(a.truth_dir)/f'mask_{i:04}.png'
    if ref.is_file():row.update(metrics(r.mask,np.array(Image.open(ref).convert('L'))>127))
   report.append(row)
  (out/'metrics.json').write_text(json.dumps({'mode':'independent image inference, fixed prompt, not video propagation','frames':report},indent=2))
 finally:
  if cap is not None:cap.release()
if __name__=='__main__':main()
