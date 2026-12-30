"""Depth Anything V2 Small relative estimate, not physical distance. External official weights, no downloads."""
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

WEIGHT_SHA="715fade13be8f229f8a70cc02066f656f2423a59effd0579197bbf57860e1378"
WEIGHT_BYTES=99218434

def infer_rgb(a,device="cpu",input_size=196):
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not(16<=a.shape[0]<=512 and 16<=a.shape[1]<=512) or max(a.shape[:2])/min(a.shape[:2])>3:raise ValueError("RGB uint8 16..512, aspecto <=3")
    if type(input_size)!=int or input_size not in (196,280):raise ValueError("tamanho 196 ou 280")
    if device not in ("cpu","cuda"):raise ValueError("dispositivo invalido")
    root=Path(os.environ.get("MOTRIZ_DEPTH_V2_SOURCE", ""));
    if not (root/"depth_anything_v2"/"dpt.py").is_file():raise ValueError("configure MOTRIZ_DEPTH_V2_SOURCE")
    sys.path.insert(0,str(root));cvsite=os.environ.get("MOTRIZ_CV2_SITE_PACKAGES");
    if cvsite:sys.path.append(cvsite)
    import torch,cv2
    import torch.nn.functional as F
    from depth_anything_v2.dpt import DepthAnythingV2,Compose,Resize,NormalizeImage,PrepareForNet
    if device=="cuda" and (not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<2**31):raise ValueError("CUDA indisponivel ou menos de 2GB livres")
    torch.set_num_threads(1);path=_checkpoint("MOTRIZ_DEPTH_V2_WEIGHTS",WEIGHT_BYTES,WEIGHT_SHA)
    m=DepthAnythingV2(encoder="vits",features=64,out_channels=[48,96,192,384]);m.load_state_dict(torch.load(path,map_location="cpu",weights_only=True),strict=True);m.eval().requires_grad_(False).to(device)
    h,w=a.shape[:2];tr=Compose([Resize(width=input_size,height=input_size,resize_target=False,keep_aspect_ratio=True,ensure_multiple_of=14,resize_method="lower_bound",image_interpolation_method=cv2.INTER_CUBIC),NormalizeImage(mean=[.485,.456,.406],std=[.229,.224,.225]),PrepareForNet()]);x=torch.from_numpy(tr({"image":a/255.0})["image"]).unsqueeze(0).to(device)
    with torch.inference_mode():z=F.interpolate(m(x)[:,None],(h,w),mode="bilinear",align_corners=True)[0,0].cpu().numpy()
    del m,x
    if device=="cuda":torch.cuda.empty_cache()
    if z.shape!=(h,w) or not np.isfinite(z).all():raise ValueError("mapa invalido")
    return z

def executar(entrada,parametros=None):
    try:
        d,a,device=_grade(entrada,"aceita_estimativa_relativa");z=infer_rgb(a,device,d.get("input_size",196));lo,hi=float(z.min()),float(z.max());norm=(z-lo)/max(hi-lo,1e-8)
        return {"resultado":{"largura":a.shape[1],"altura":a.shape[0],"mapa_relativo":z.round(6).tolist(),"normalizado_0_1":norm.round(6).tolist(),"tipo":"profundidade inversa relativa estimada","metrica":False,"arte_abstrata_incerteza_alta":True,"aplicado_fundo":False},"etapas":["peso_sha256","strict_load","DepthAnythingV2Small","mapa_relativo"]}
    except (ValueError,TypeError,RuntimeError,OSError,ImportError) as e:return {"erro":str(e)}
