"""NAFNetLocal GoPro width32, experimental. Reject raw excursions, never silently clamp catastrophic output."""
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


WEIGHT_SHA="19394e6155d12ef6371d1d57496f87f0ec88f92bdffa27c0792690722d5d1a5c"
WEIGHT_BYTES=68671121

def deblur_rgb(a,device="cpu"):
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not (16<=a.shape[0]<=512 and 16<=a.shape[1]<=512):raise ValueError("RGB uint8 16..512 pixels por eixo")
    if device not in ("cpu","cuda"):raise ValueError("dispositivo invalido")
    import torch
    if device=="cuda" and (not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<2**31):raise ValueError("CUDA indisponivel ou menos de 2GB livres")
    from nafnet_inference import NAFNetLocal
    torch.set_num_threads(1);path=_checkpoint("MOTRIZ_NAFNET_WEIGHTS",WEIGHT_BYTES,WEIGHT_SHA)
    m=NAFNetLocal(img_channel=3,width=32,middle_blk_num=1,enc_blk_nums=[1,1,1,28],dec_blk_nums=[1,1,1,1]);state=torch.load(path,map_location="cpu",weights_only=True);m.load_state_dict(state["params"],strict=True);del state;m.eval().requires_grad_(False).to(device);x=torch.from_numpy(a.copy()).permute(2,0,1)[None].float().div(255).to(device)
    with torch.inference_mode():raw=m(x)[0].permute(1,2,0).cpu().numpy()
    del m,x
    if device=="cuda":torch.cuda.empty_cache()
    if raw.shape!=a.shape or not np.isfinite(raw).all():raise ValueError("saida bruta invalida ou nao finita")
    mn,mx=float(raw.min()),float(raw.max());bad=float(np.mean((raw<-.15)|(raw>1.15)))
    if mn<=-2 or mx>=2 or bad>=.001:raise ValueError("gate de faixa bruta NAFNet reprovado; nao gerar imagem saturada")
    out=np.rint(np.clip(raw,0,1)*255).astype(np.uint8);delta=float(np.mean(np.abs(out.astype(np.float32)-a.astype(np.float32))))
    if delta>12:raise ValueError("gate de mudanca visual reprovado; MAE > 12")
    return out,{"raw_min":mn,"raw_max":mx,"raw_outside_fraction":bad,"mae_vs_input":delta,"fidelidade_gate":"REPROVADO no benchmark completo"}

def executar(entrada,parametros=None):
    try:
        d,a,device=_grade(entrada,"aceita_fidelidade_nao_homologada");o,info=deblur_rgb(a,device)
        return {"resultado":{"largura":a.shape[1],"altura":a.shape[0],"grade":o.tolist(),"info":info,"fidelidade_gate":"REPROVADO","recuperacao_optica_comprovada":False,"aplicado_fundo":False},"etapas":["peso_sha256","strict_load","NAFNetLocalGoPro","raw_range_gate","deblur_estimado"]}
    except (ValueError,TypeError,RuntimeError,OSError,ImportError,KeyError) as e:return {"erro":str(e)}
