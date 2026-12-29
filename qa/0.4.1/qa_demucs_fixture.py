import pathlib,os,sys,time,json,hashlib,shutil,psutil,argparse
import numpy as np,soundfile as sf
args=argparse.ArgumentParser();args.add_argument('--out',required=True);args.add_argument('--adapter',required=True);args.add_argument('--runtime',required=True);o=args.parse_args();R=pathlib.Path(o.out).resolve(strict=True)
src_root=R/'demucs-fixture';src_root.mkdir(exist_ok=False)
jobs=R/'demucs-jobs';jobs.mkdir(exist_ok=False)
source=pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs'/'ORFEU'/'separation_worker_src'
adapter_src=pathlib.Path(o.adapter).resolve(strict=True)
shutil.copy2(adapter_src,R/'demucs_external_adapter.py')
sys.path.insert(0,str(source))
from hybrid_dsp_registry import SourceRegistry
from demucs_external_adapter import Adapter,sha
p=psutil.Process();p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);p.cpu_affinity(p.cpu_affinity()[:1]);assert psutil.cpu_percent(1)<65 and psutil.virtual_memory().available>=8*2**30
os.environ['ORFEU_HYBRID_SEPARATION']='1'
# Independent non-musical synthetic diagnostic: irregular pulsed harmonic excitation mixed with filtered noise.
rng=np.random.default_rng(20261227);sr=44100;t=np.arange(int(sr*1.8))/sr
phase=np.cumsum(2*np.pi*(135+20*np.sin(2*np.pi*2.7*t))/sr)
env=np.maximum(0,np.sin(2*np.pi*3.3*t))**2
a=(.3*np.sin(phase)+.07*np.sin(2*phase)+.035*np.sin(3*phase))*env
b=.1*rng.normal(0,1,len(t));b=np.convolve(b,np.ones(5)/5,mode='same')
x=np.stack([a+b,a+b],axis=1).astype(np.float32)
f=src_root/'fixture-synthetic-no-music.wav';sf.write(f,x,sr,subtype='FLOAT')
h=sha(f);reg=SourceRegistry(src_root);reg.register('diagnostico-r1',f,h,True)
worker=Adapter(reg,jobs,source,o.runtime)
assert worker.status()['demucs_local'],worker.status()
print('PRECHECK',worker.status(),flush=True)
try:
 key=worker.submit('diagnostico-r1','demucs',True);print('JOB',key,flush=True)
 states=[]
 while not worker.futures[key].done():
  state=worker.state(key)
  if not states or states[-1]['state']!=state['state']:states.append(state);print(state,flush=True)
  time.sleep(.4)
 worker.futures[key].result();terminal=worker.state(key);states.append(terminal);print('TERMINAL',terminal,flush=True)
 r=worker.run('diagnostico-r1','demucs',True)
 assert r['reused'] is True and len(r['files'])==6 and sha(f)==h
 dest=jobs/key/'result'/('separation-'+r['id'])
 v,sr2=sf.read(dest/'vocals.wav',always_2d=True);assert sr2==sr and len(v)==len(a)
 def si_sdr(est,target):
  alpha=np.dot(est,target)/np.dot(target,target);p=alpha*target
  return float(10*np.log10((np.dot(p,p)+1e-15)/(np.dot(est-p,est-p)+1e-15)))
 mixture=si_sdr(x[:,0],a);estimated=si_sdr(v.mean(1),a)
 receipt={'schema':'motriz-demucs-real-fixture/1','native_worker_executed':True,'fixture':'procedural non-musical harmonic excitation and random filtered noise, not human speech','source_sha256':h,'native_worker_sha256':sha(source/'separation_worker.py'),'adapter_sha256':sha(R/'demucs_external_adapter.py'),'native_receipt_sha256':r['receipt_sha256'],'source_preserved':True,'estimate_hashes':r['files'],'state_history':states,'mixture_si_sdr_db':mixture,'vocals_estimate_si_sdr_db':estimated,'gain_si_sdr_db':estimated-mixture,'synthetic_gate_3db_pass':estimated-mixture>=3,'source_identity_certified':False,'real_speech_or_music_quality_certified':False,'reused_no_new_worker':True}
 (R/'PROOF-DEMUCS-NATIVE.json').write_text(json.dumps(receipt,indent=2),encoding='utf8');print(json.dumps(receipt),flush=True)
finally:worker.pool.shutdown(wait=True)

