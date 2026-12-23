"""L2-09 independent frequency-band fixture, NOT ORFEU stem separation.
No music file, voice or model weights."""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'deps-numpy-audit'))
import numpy as np
# Two disjoint exactly bin-aligned synthetic sinusoids.
sr=16000;t=np.arange(sr)/sr;a=.4*np.sin(2*np.pi*200*t);b=.3*np.sin(2*np.pi*1200*t)
mix=a+b;f=np.fft.rfftfreq(len(t),1/sr);s=np.fft.rfft(mix)
low=np.fft.irfft(np.where(f<500,s,0),len(t));high=np.fft.irfft(np.where(f>=500,s,0),len(t))
r={'scope':'pure known-band FFT fixture only; not ORFEU/Demucs, not source separation of overlapping musical spectra',
   'rmse_low':float(np.sqrt(np.mean((low-a)**2))),'rmse_high':float(np.sqrt(np.mean((high-b)**2))),'recombination_error':float(np.max(np.abs(low+high-mix))),'origin':'synthetic two tones'}
r['fixture_gate']=max(r['rmse_low'],r['rmse_high'],r['recombination_error'])<1e-9
(ROOT/'receipt-l2-09-fixture.json').write_text(json.dumps(r,indent=2),encoding='utf8');print(json.dumps(r))

