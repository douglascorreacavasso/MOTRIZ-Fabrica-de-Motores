"""DiffIR x1 experimental recreation preview, official architecture/weights; fidelity gate failed."""
import hashlib,os,sys,types
from pathlib import Path
import numpy as np
SOURCE_HASHES={'DiffIR/archs/S2_arch.py': 'f317e123fd6be70b4aa40189307b42cf9a417286b4c4966c65d731c4a1061e3b', 'DiffIR/archs/common.py': 'a5ed2f676e826b2380bae75cb8d1d484c84276d627e228578d195eccd8d5c30c', 'DiffIR/archs/attention.py': 'b820ce59b1247d608e21d7fd9ed985af6e8ef99817a34ada8c9c8033b8ff308d', 'ldm/ddpm.py': 'b37720d5962f4ecb288814c13d374286f7f1f499b36e23c4832a972319cb4567', 'ldm/ddim.py': 'fc4d16cf5bf8d6d877417868819b476085d45f82c52d7cc4be7ccf962ec04ce1', 'ldm/util.py': '5ed0d2cf71ecb6e8c2b8db0d275e11a9767d937bbcc745d754b36593d11eed05', 'ldm/util2.py': '5dd19ed7536cc9095ab5d3ca4c09bde5283c0779207a1aa019c05565a2502dca'}
WEIGHTS={"v1":(212969739,"7dfcc36186bf1b4cd24e0b7d30927f4c2e5a61fb70a73eb7e11f581a34183536"),"v2":(212976539,"f27aeb8461fff8f04bf1a14d59290329daaf93cd1eff721ae0c31393ae36650f")}

def _sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()

def _model(variant,device):
 if variant not in WEIGHTS or device not in ("cpu","cuda"):raise ValueError("variante v1/v2 e CPU/CUDA")
 root=Path(os.environ.get("MOTRIZ_DIFFIR_SOURCE", "")).resolve();w=Path(os.environ.get("MOTRIZ_DIFFIR_"+variant.upper(), "")).resolve();size,sha=WEIGHTS[variant]
 if not w.is_file() or w.stat().st_size!=size or _sha(w)!=sha:raise ValueError("checkpoint oficial ausente ou SHA invalido")
 for name,want in SOURCE_HASHES.items():
  p=(root/name).resolve()
  if not p.is_relative_to(root) or not p.is_file() or _sha(p)!=want:raise ValueError("fonte oficial diverge: "+name)
 if os.environ.get("MOTRIZ_DIFFIR_EINOPS"):sys.path.insert(0,os.environ["MOTRIZ_DIFFIR_EINOPS"])
 if os.environ.get("MOTRIZ_DIFFIR_CIS_SITE"):sys.path.append(os.environ["MOTRIZ_DIFFIR_CIS_SITE"])
 import torch
 if device=="cuda" and (not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<3*2**30):raise ValueError("CUDA indisponivel ou VRAM livre <3GB")
 torch.set_num_threads(1)
 # Bypass package auto-discovery of training-only modules. No network/forward change.
 for name,p in [("DiffIR",root/"DiffIR"),("DiffIR.archs",root/"DiffIR"/"archs"),("ldm",root/"ldm")]:
  if name not in sys.modules:
   m=types.ModuleType(name);m.__path__=[str(p)];sys.modules[name]=m
 if "basicsr.utils.registry" not in sys.modules:
  for name in ("basicsr","basicsr.utils","basicsr.utils.registry"):
   if name not in sys.modules:sys.modules[name]=types.ModuleType(name)
  class Registry:
   def register(self):return lambda cls:cls
  sys.modules["basicsr.utils.registry"].ARCH_REGISTRY=Registry()
 from DiffIR.archs.S2_arch import DiffIRS2
 raw=torch.load(w,map_location="cpu",weights_only=True)
 net=DiffIRS2(n_encoder_res=9,dim=64,scale=1,num_blocks=[13,1,1,1],num_refinement_blocks=13,heads=[1,2,4,8],ffn_expansion_factor=2.2,LayerNorm_type="BiasFree")
 net.load_state_dict(raw["params_ema"],strict=True);return net.eval().requires_grad_(False).to(device)

def infer_rgb(a,variant="v1",device="cpu",seed=20261230):
 if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not(32<=a.shape[0]<=512 and 32<=a.shape[1]<=512):raise ValueError("RGB uint8 32..512 por eixo")
 if type(seed)!=int or not 0<=seed<=2**31-1:raise ValueError("seed fora da faixa")
 import torch
 import torch.nn.functional as F
 m=_model(variant,device);h,w=a.shape[:2];x=torch.from_numpy(a.copy()).permute(2,0,1)[None].float().div(255).to(device);x=F.pad(x,(0,(-w)%32,0,(-h)%32),"reflect");torch.manual_seed(seed)
 if device=="cuda":torch.cuda.manual_seed_all(seed)
 with torch.inference_mode():z=m(x)[0,:,:h,:w].permute(1,2,0).float().cpu().numpy()
 del m,x
 if device=="cuda":torch.cuda.empty_cache()
 if z.shape!=a.shape or not np.isfinite(z).all():raise ValueError("resultado bruto invalido")
 raw_min,raw_max=float(z.min()),float(z.max());out_range=float(np.mean((z<0)|(z>1)));extreme=float(np.mean((z<-.1)|(z>1.1)))
 if raw_min<-.3 or raw_max>1.3 or extreme>.005:raise ValueError("resultado bruto saturado/rejeitado antes de converter")
 out=np.clip(np.rint(z*255),0,255).astype(np.uint8)
 return out,dict(variant=variant,raw_min=raw_min,raw_max=raw_max,raw_outside_0_1=out_range,raw_outside_minus01_11=extreme,estimated_recreation=True,fidelity_gate_passed=False,optical_recovery=False,scale=1)

def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("dados objeto obrigatorio")
  d=entrada["dados"];g=d.get("grade")
  if d.get("aceita_recriacao") is not True:raise ValueError("aceite explicito de recriacao estimada requerido; fidelidade reprovada")
  if not isinstance(g,list) or not 32<=len(g)<=64 or not isinstance(g[0],list) or not 32<=len(g[0])<=64:raise ValueError("grade RGB 32..64 por eixo")
  w=len(g[0])
  if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError("RGB inteiro grade retangular")
  dev=d.get("dispositivo","cpu")
  if dev=="cuda" and d.get("permitir_cuda") is not True:raise ValueError("CUDA exige permissao explicita")
  out,meta=infer_rgb(np.asarray(g,np.uint8),d.get("variant","v1"),dev,d.get("seed",20261230));return {"resultado":{"largura":out.shape[1],"altura":out.shape[0],"grade":out.tolist(),**meta},"etapas":["peso_sha","strict_load","prior_difusao_4_passos","estimativa_recriacao_x1","auditoria_faixa_bruta"]}
 except (ValueError,TypeError,RuntimeError,OSError,ImportError) as e:return {"erro":str(e)}
