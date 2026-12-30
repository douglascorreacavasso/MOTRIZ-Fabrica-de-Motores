"""SCUNet official Real PSNR, experimental: local fidelity gate failed. No automatic download or apply."""
import os,sys,hashlib
from pathlib import Path
import numpy as np

def _grade(entrada,flag):
    if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("dados objeto obrigatorio")
    d=entrada["dados"];g=d.get("grade")
    if not isinstance(g,list) or not 16<=len(g)<=64 or not isinstance(g[0],list) or not 16<=len(g[0])<=64:raise ValueError("grade RGB 16..64 por eixo")
    w=len(g[0]);
    if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError("RGB inteiros 0..255; grade retangular")
    if d.get(flag) is not True:raise ValueError("aceite explicito requerido para modelo experimental")
    dev=d.get("device","cpu")
    if dev not in ("cpu","cuda") or (dev=="cuda" and d.get("permitir_cuda") is not True):raise ValueError("CPU padrao ou CUDA com permissao explicita")
    return d,np.asarray(g,np.uint8),dev

def _checkpoint(env,bytes_expected,sha):
    p=Path(os.environ.get(env,""));
    if not p.is_file() or p.stat().st_size!=bytes_expected:raise ValueError("checkpoint externo ausente: "+env)
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    if h.hexdigest()!=sha:raise ValueError("checkpoint SHA-256 invalido")
    return p

WEIGHT_SHA="fa78899ba2caec9d235a900e91d96c689da71c42029230c2028b00f09f809c2e"
WEIGHT_BYTES=71982841

def denoise_rgb(a,device="cpu"):
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not(16<=a.shape[0]<=512 and 16<=a.shape[1]<=512):raise ValueError("RGB uint8 16..512 pixels por eixo")
    if device not in ("cpu","cuda"):raise ValueError("dispositivo invalido")
    import torch
    if device=="cuda" and (not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<2**31):raise ValueError("CUDA indisponivel ou menos de 2GB livres")
    dep=os.environ.get("MOTRIZ_EINOPS_PATH");
    if dep:sys.path.append(dep)
    from network_scunet_inference import SCUNet
    torch.set_num_threads(1);path=_checkpoint("MOTRIZ_SCUNET_WEIGHTS",WEIGHT_BYTES,WEIGHT_SHA)
    m=SCUNet(in_nc=3,config=[4]*7,dim=64,drop_path_rate=0,input_resolution=256);m.load_state_dict(torch.load(path,map_location="cpu",weights_only=True),strict=True);m.eval().requires_grad_(False).to(device);x=torch.from_numpy(a.copy()).permute(2,0,1)[None].float().div(255.).to(device)
    with torch.inference_mode():z=m(x)[0].permute(1,2,0).clamp(0,1).mul(255).round().byte().cpu().numpy()
    del m,x
    if device=="cuda":torch.cuda.empty_cache()
    if z.shape!=a.shape:raise ValueError("resultado forma invalida")
    return z

def executar(entrada,parametros=None):
    try:
        d,a,device=_grade(entrada,"aceita_fidelidade_nao_homologada");o=denoise_rgb(a,device)
        return {"resultado":{"largura":a.shape[1],"altura":a.shape[0],"grade":o.tolist(),"fidelidade_gate":"REPROVADO","recuperacao_optica_comprovada":False,"aplicado_fundo":False},"etapas":["peso_sha256","strict_load","SCUNetRealPSNR","denoise_estimado"]}
    except (ValueError,TypeError,RuntimeError,OSError,ImportError) as e:return {"erro":str(e)}
