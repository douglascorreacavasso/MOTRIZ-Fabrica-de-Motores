"""ResShift v3: explicit noncommercial CPU diffusion experiment, fidelity gate REJECTED."""
import os,sys,json,hashlib,subprocess,tempfile,math
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parent
WEIGHTS={'resshift_realsrx4_s4_v3.pth':(477917058,'878da888bbbe10b8b0d4ff179c2de3059fd8a4cf2c705942a77a7f3b23ea1efd'),'autoencoder_vq_f4.pth':(221364711,'e967eaa2c380152811c53e312990d6967a8a957c4f7590f19490ec72110b2889')}

def _sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def _path(env,kind):
 raw=os.environ.get(env)
 if not raw:raise ValueError('configure '+env)
 p=Path(raw).resolve()
 if kind=='dir' and not p.is_dir():raise ValueError('diretorio externo ausente: '+env)
 if kind=='file' and not p.is_file():raise ValueError('arquivo externo ausente: '+env)
 return p

def _verify_config():
 root=_path('MOTRIZ_RESSHIFT_SOURCE','dir');w=_path('MOTRIZ_RESSHIFT_WEIGHTS_DIR','dir');deps=_path('MOTRIZ_RESSHIFT_DEPS','dir');ein=_path('MOTRIZ_RESSHIFT_EINOPS','dir');pil=_path('MOTRIZ_RESSHIFT_PIL_SITE','dir')
 prov=json.loads((BASE/'source-provenance.json').read_text(encoding='utf8'))
 for n,sha in prov['source_files_sha256'].items():
  f=(root/n).resolve()
  if not f.is_relative_to(root) or not f.is_file() or _sha(f)!=sha:raise ValueError('fonte externa diverge: '+n)
 expected_py={n for n in prov['source_files_sha256'] if n.endswith('.py')}
 actual_py={p.relative_to(root).as_posix() for p in root.rglob('*.py')}
 if actual_py!=expected_py:raise ValueError('arquivo Python inesperado na fonte externa')
 for folder,key in ((deps,'deps_files_sha256'),(ein,'einops_files_sha256')):
  expected=prov[key];actual={p.relative_to(folder).as_posix() for p in folder.rglob('*.py')}
  if actual!=set(expected):raise ValueError('arquivo Python inesperado em dependencia externa')
  for n,sha in expected.items():
   path=(folder/n).resolve()
   if not path.is_relative_to(folder) or _sha(path)!=sha:raise ValueError('dependencia externa diverge: '+n)
 for n,(size,sha) in WEIGHTS.items():
  f=(w/n).resolve()
  if not f.is_relative_to(w) or not f.is_file() or f.stat().st_size!=size or _sha(f)!=sha:raise ValueError('checkpoint externo invalido: '+n)
 if not (deps/'loralib'/'__init__.py').is_file() or not (ein/'einops'/'__init__.py').is_file() or not (pil/'PIL'/'__init__.py').is_file():raise ValueError('dependencias locais loralib/einops/PIL ausentes')
 return root,w,deps,ein,pil

def _raw_guard(raw):
 if raw.dtype.kind!='f' or not np.isfinite(raw).all():raise ValueError('saida bruta nao finita: recriacao recusada')
 lo,hi=float(raw.min()),float(raw.max());frac=float(np.mean((raw < -1)|(raw > 1)))
 if frac>.005 or lo<-1.25 or hi>1.25:raise ValueError(f'saida bruta fora gate: {frac:.3%}, intervalo {lo:.3f}..{hi:.3f}; recusada sem clamp silencioso')
 return {'raw_min':lo,'raw_max':hi,'raw_outside_fraction':frac,'raw_gate_fraction':.005,'clamp_oficial_apenas_apos_gate':True}

def _infer_cpu(a,seed):
 root,w,deps,ein,pil=_verify_config();sys.path[:0]=[str(root),str(deps),str(ein)];sys.path.append(str(pil))
 import torch,yaml
 from models.unet import UNetModelSwin
 from models.script_util import create_gaussian_diffusion
 from ldm.models.autoencoder import VQModelTorch
 torch.set_num_threads(1);torch.manual_seed(seed)
 cfg=yaml.safe_load((root/'configs/realsr_swinunet_realesrgan256_journal.yaml').read_text(encoding='utf8'));m=dict(cfg['model']['params']);m['out_channels']=cfg['autoencoder']['params']['embed_dim'];net=UNetModelSwin(**m);vq=VQModelTorch(**cfg['autoencoder']['params']);diff=create_gaussian_diffusion(**cfg['diffusion']['params'])
 def load(model,name):
  raw=torch.load(w/name,map_location='cpu',weights_only=True);state=raw.get('state_dict',raw);clean={}
  for k,v in state.items():
   while k.startswith(('module.','_orig_mod.')):k=k.split('.',1)[1]
   if k in clean:raise ValueError('chave normalizada duplicada')
   clean[k]=v
  model.load_state_dict(clean,strict=True);return len(clean)
 nk=load(net,'resshift_realsrx4_s4_v3.pth');vk=load(vq,'autoencoder_vq_f4.pth');net.eval().requires_grad_(False);vq.eval().requires_grad_(False)
 torch.manual_seed(seed)  # reset after random initialization; exact sampling seed
 x=torch.from_numpy(a.copy()).permute(2,0,1)[None].float()/127.5-1;h,wid=a.shape[:2];ph=(-h)%64;pw=(-wid)%64
 if ph or pw:x=torch.nn.functional.pad(x,(0,pw,0,ph),mode='reflect')
 with torch.inference_mode():z=diff.p_sample_loop(y=x,model=net,first_stage_model=vq,noise=None,noise_repeat=False,clip_denoised=False,denoised_fn=None,model_kwargs={'lq':x},device=torch.device('cpu'),progress=False)
 z=z[:,:,:h*4,:wid*4].float();meta=_raw_guard(z.numpy());out=((z.clamp(-1,1)+1)*127.5).round().byte()[0].permute(1,2,0).numpy().copy();meta.update(strict=True,net_keys=nk,vq_keys=vk,steps=4,cpu=True,seed=seed)
 return out,meta

def upscale(a,seed=12345):
 if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not all(33<=n<=64 for n in a.shape[:2]):raise ValueError('RGB8 retangular 33..64 px por eixo (reflexao oficial)')
 if type(seed)!=int or not 0<=seed<=2**31-1:raise ValueError('seed inteiro 0..2^31-1')
 py=_path('MOTRIZ_RESSHIFT_PYTHON','file');scratch=_path('MOTRIZ_RESSHIFT_SCRATCH','dir')
 if py.name.lower()!='python.exe':raise ValueError('runtime externo deve ser python.exe')
 env=dict(os.environ,CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
 flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
 with tempfile.TemporaryDirectory(prefix='resshift-',dir=scratch) as tmp:
  root=Path(tmp);src=root/'input.npy';dst=root/'output.npy';receipt=root/'receipt.json';np.save(src,a,allow_pickle=False)
  q=subprocess.run([str(py),'-B','-I',str(BASE/'motor.py'),'--worker',str(src),str(dst),str(receipt),str(seed)],cwd=tmp,env=env,capture_output=True,timeout=180,creationflags=flags)
  if q.returncode or not dst.is_file() or not receipt.is_file():raise ValueError('ensaio ResShift recusado: '+q.stderr.decode(errors='replace')[-1000:])
  out=np.load(dst,allow_pickle=False);meta=json.loads(receipt.read_text(encoding='utf8'))
  if out.dtype!=np.uint8 or out.shape!=(a.shape[0]*4,a.shape[1]*4,3) or not meta.get('strict'):raise ValueError('resultado local invalido')
  return out,meta

def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados objeto obrigatorio')
  d=entrada['dados'];g=d.get('grade')
  if d.get('aceita_recriacao_experimental') is not True or d.get('aceita_uso_nao_comercial') is not True:raise ValueError('aceite explicito duplo: recriacao experimental e uso nao comercial S-Lab')
  if d.get('device','cpu')!='cpu' or d.get('dispositivo','cpu')!='cpu':raise ValueError('somente CPU neste adaptador candidato')
  if not isinstance(g,list) or not 33<=len(g)<=64 or not isinstance(g[0],list) or not 33<=len(g[0])<=64:raise ValueError('grade RGB 33..64 por eixo')
  width=len(g[0]);
  if any(not isinstance(row,list) or len(row)!=width or any(not isinstance(px,list) or len(px)!=3 or any(type(v)!=int or not 0<=v<=255 for v in px) for px in row) for row in g):raise ValueError('grade retangular RGB inteiros 0..255')
  out,meta=upscale(np.array(g,dtype=np.uint8),d.get('seed',12345));return {'resultado':{'largura':out.shape[1],'altura':out.shape[0],'grade':out.tolist(),'recriacao_experimental':True,'fidelidade_comprovada':False,'gate_fidelidade_controles':'REPROVADO','licenca':'S-Lab License 1.0 nao comercial','auditoria':meta},'etapas':['licenca_e_opt_in','peso_sha256','strict_load','ResShift_4_passos_CPU','raw_gate','recriacao_condicional_nao_aplicada']}
 except (ValueError,TypeError,OSError,RuntimeError,ImportError,subprocess.TimeoutExpired) as e:return {'erro':str(e)}

if __name__=='__main__' and len(sys.argv)==6 and sys.argv[1]=='--worker':
 try:
  a=np.load(sys.argv[2],allow_pickle=False);out,meta=_infer_cpu(a,int(sys.argv[5]));np.save(sys.argv[3],out,allow_pickle=False);Path(sys.argv[4]).write_text(json.dumps(meta,indent=2),encoding='utf8')
 except Exception as e:
  print(str(e),file=sys.stderr);sys.exit(1)
