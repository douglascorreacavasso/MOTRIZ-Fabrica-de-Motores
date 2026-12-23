"""Predeclared heldouts, synthetic geometry, CPU scalar chromatic evidence."""
from pathlib import Path
import sys,json,subprocess,hashlib,types,os
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
r=Path(os.environ.get("OCROTA_REPO", D.parent))
motriz_motor=Path(os.environ.get("MOTRIZ_MOTOR_DIR",D.parent/"motor012"))
sys.path.insert(0,str(r))
if os.environ.get("MOTRIZ_CONTRACT_SRC"):sys.path.insert(0,os.environ["MOTRIZ_CONTRACT_SRC"])
from programa.motores import contour_v13 as B
p=r/"programa/motores/contour_v13_prev.py"
prev=p.read_bytes() if p.exists() else subprocess.check_output(["git","-C",str(r),"show","dee9417d726ebe0970658779b3f1a7a8f3766996:programa/motores/contour_v13.py"])
Prev=types.ModuleType("programa.motores.contour_v13_prev");Prev.__package__="programa.motores";exec(compile(prev,"baseline-pin.py","exec"),Prev.__dict__)
from programa.motores.motriz_heat_chromatic import motor
pal=[([200,20,40],[20,110,48]),([40,40,240],[150,20,16]),([10,150,20],[235,28,50])]
def fixture(f,i,kind):
 y,x=np.indices((84,88));X=x-43-(i%3-1)*3;Y=y-41-(i%4-1)*2
 if f==0:m=(abs(X)*.72+abs(Y)*1.15<24)&(X+Y<24)
 elif f==1:m=(abs(Y-(X*X/80-6))<7)&(abs(X)<28)
 else:m=(abs(Y-(abs(X)*.64-8))<6)&(abs(X)<28)
 if kind=='iso':a,b=pal[(f+i)%3]
 else:a,b=[10+i*5,23,40],[185,210-i*5,230]
 if i%2:a,b=b,a
 a=np.asarray(a);b=np.asarray(b)
 rgb=np.where(m[:,:,None],a[None,None,:],b[None,None,:])
 if kind=='iso':assert abs(float((a-b)@np.array([.299,.587,.114])))<8
 rng=np.random.default_rng(7210+f*10+i+(100 if kind=='contrast' else 0))
 rgb=np.clip(rgb+rng.integers(-2,3,rgb.shape),0,255).astype(np.uint8)
 return rgb,m
def negative(f,i):
 y,x=np.indices((84,88));rng=np.random.default_rng(48301+7*f+i)
 if f==0:return np.full((84,88,3),80+i*10,np.uint8)
 if f==1:return rng.integers(60,73,(84,88,3),dtype=np.uint8)
 if f==2:return np.where((((x//2+y//2+i)%2)==0)[:,:,None],[220,40,20],[20,140,40]).astype(np.uint8)
 if f==3:return np.where((((x//3+i)%2)==0)[:,:,None],[240,20,20],[20,200,240]).astype(np.uint8)
 a=np.full((84,88,3),60,np.uint8)
 for yy in (12+i,31+i,55+i,70+i):
  for xx in (15+i,52+i):a[yy,xx]=[240,10,245]
 return a
def dilate(m):
 p=np.pad(m,1);h,w=m.shape
 return np.logical_or.reduce([p[i:i+h,j:j+w] for i in range(3) for j in range(3)])
def boundary(m):
 p=np.pad(m,1);h,w=m.shape
 return np.logical_or.reduce([m!=p[i:i+h,j:j+w] for i,j in ((0,1),(2,1),(1,0),(1,2))])
def score(out,t):
 if out.get('edge') is None:return {'recall':0.,'precision':0.,'f1':0.,'status':out['status']}
 p=np.asarray(out['edge'])>=.35
 q=(p&dilate(t)).sum()/max(1,p.sum());rec=(t&dilate(p)).sum()/t.sum()
 return {'recall':float(rec),'precision':float(q),'f1':float(2*q*rec/max(1e-12,q+rec)),'status':out['status']}
def equal(a,b):
 return set(a)==set(b) and all(np.array_equal(a[k],b[k]) if isinstance(a[k],np.ndarray) else a[k]==b[k] for k in a)
def reviews(rgb):
 return {k:B.review_evidence(rgb,synthetic=True,backend=b) for k,b in [('A','motriz_heat'),('N','native'),('B','motriz_chromatic')]}
rows=[];neg=[];parity=0
for kind in ('iso','contrast'):
 for f in range(3):
  for i in range(6):
   rgb,m=fixture(f,i,kind);truth=boundary(m);out=reviews(rgb)
   for k,b in [('A','motriz_heat'),('N','native')]:
    assert equal(out[k],Prev.review_evidence(rgb,synthetic=True,backend=b));parity+=1
   rows.append(dict(kind=kind,family=f,i=i,split='holdout' if i>=2 else 'calib',**{k:score(v,truth) for k,v in out.items()}))
for f in range(5):
 for i in range(4):
  a=negative(f,i);o=reviews(a)
  neg.append(dict(family=f,i=i,split='holdout' if i>=2 else 'calib',**{k:v['status'] for k,v in o.items()}))
metrics={}
for name in ('iso','contrast'):
 h=[v for v in rows if v['split']=='holdout' and v['kind']==name]
 metrics[name]={k:{m:float(np.mean([v[k][m] for v in h])) for m in ('recall','precision','f1')}|{'accepted':sum(v[k]['status']=='edge_candidate' for v in h)} for k in ('A','N','B')}
metrics['negative_holdout_accepts']={k:sum(v[k]=='edge_candidate' for v in neg if v['split']=='holdout') for k in ('A','N','B')}
# Counterexample: sparse artificial texture with one coherent colored line, no class meaning.
a=np.full((84,88,3),80,np.uint8);a[12:70,44:47]=[200,30,30];counter=reviews(a)['B']['status']
# Explicit guard requests.
rgb,m=fixture(1,4,'iso');guards={}
def guard(n,arr,**kw):
 try:guards[n]=B.review_evidence(arr,backend='motriz_chromatic',**kw)['status']
 except ValueError as e:guards[n]=str(e)
guard('origin',rgb,synthetic=False);guard('depth',rgb,synthetic=True,depth=np.ones(m.shape));guard('orientation',rgb,synthetic=True,orientation=True);guard('dtype',rgb.astype(float),synthetic=True);guard('size',np.zeros((10,16,3),np.uint8),synthetic=True)
guards['mode']=motor.executar({'imagem':rgb.tolist(),'synthetic':True})['reason']
assert all(v!='edge_candidate' for v in guards.values())
# Actual isolated native contract (original guard; no overrides).
from motriz import contrato as C
con=C.ler(str(motriz_motor));assert not C.validar(con)
lote=[{'entrada':{'imagem':v.tolist(),'synthetic':True,'modo':'chromatic_scalar'},'parametros':{}} for v in [rgb,np.full_like(rgb,80),negative(3,0)]]
gate=C.rodar(str(motriz_motor),lote,limite_s=25)
native_contract=[{'ok':v.get('ok'),'state':v.get('saida',{}).get('estado'),'reason':v.get('saida',{}).get('reason'),'ms':v.get('ms')} for v in gate.get('resultados',[])]
# CLI process with OpenCV import blocked, exact pixel output parity.
Image.fromarray(rgb).save(D/'input.png')
code="""import sys,importlib.abc,runpy
class NoCV(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=='cv2' or fullname.startswith('cv2.'):raise ImportError('blocked cv2')
sys.meta_path.insert(0,NoCV());sys.path.insert(0,sys.argv.pop(1));sys.path.insert(0,sys.argv.pop(1))
sys.argv=['programa.motores.revisao_bordas_virtual',*sys.argv[1:]]
runpy.run_module('programa.motores.revisao_bordas_virtual',run_name='__main__')
"""
dep=str(Path(np.__file__).resolve().parent.parent)
q=subprocess.run([sys.executable,'-B','-I','-c',code,str(r),dep,str(D/'input.png'),'--synthetic','--backend','motriz_chromatic','--out',str(D/'cli')],capture_output=True,text=True)
out=reviews(rgb)['B']
cli_equal=q.returncode==0 and all(np.array_equal(np.asarray(Image.open(D/'cli'/f'{k}.png')),np.rint(out[k]*255).astype(np.uint8)) for k in ('heat','edge'))
checks={'iso_recall':metrics['iso']['B']['recall']>=.95 and metrics['iso']['B']['recall']-metrics['iso']['A']['recall']>=.8,'iso_f1':metrics['iso']['B']['f1']>=.9 and metrics['iso']['B']['f1']>=metrics['iso']['N']['f1']-.05,'contrast':all(metrics['contrast']['B'][k]>=.95 and metrics['contrast']['B'][k]>=metrics['contrast']['A'][k]-.03 for k in ('recall','f1')),'negative_holdout':metrics['negative_holdout_accepts']['B']==0,'native_contract':len(native_contract)==3 and all(v['ok'] for v in native_contract) and [v['state'] for v in native_contract]==['edge_candidate','abster','abster'],'cli':cli_equal,'source_identity':(motriz_motor/'motor.py').read_bytes()==(r/'programa/motores/motriz_heat_chromatic/motor.py').read_bytes()}
rec={'metrics':metrics,'rows':rows,'negatives':neg,'checks':checks,'default_parities':parity,'guards':guards,'sparse_texture_counterexample':counter,'native_contract':native_contract,'native_error':gate.get('erro_carga'),'cli_exit':q.returncode,'cli_api_equal':cli_equal,'motor_sha256':hashlib.sha256((motriz_motor/'motor.py').read_bytes()).hexdigest()}
(D/'receipt.json').write_text(json.dumps(rec,indent=2));print(json.dumps({k:v for k,v in rec.items() if k not in ('rows','negatives')},indent=2))
assert all(checks.values()),checks
