"""UltraSharp x4 private noncommercial only: Kim2091 CC-BY-NC-SA-4.0, weights external, fidelity failed."""
import re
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


WEIGHT_SHA="a5812231fc936b42af08a5edba784195495d303d5b3248c24489ef0c4021fe01"
WEIGHT_BYTES=66961958

def _mapped(old):
    special={"model.0":"conv_first","model.1.sub.23":"trunk_conv","model.3":"upconv1","model.6":"upconv2","model.8":"HRconv","model.10":"conv_last"};new={}
    for k,v in old.items():
        match=re.fullmatch(r"model\.1\.sub\.(\d+)\.(RDB[123])\.(conv[1-5])\.0\.(weight|bias)",k)
        if match:
            i,r,c,q=match.groups()
            if int(i)>=23:raise ValueError("chave RRDB invalida")
            name=f"RRDB_trunk.{i}.{r}.{c}.{q}"
        else:
            stem,q=k.rsplit(".",1)
            if stem not in special or q not in ("weight","bias"):raise ValueError("chave checkpoint invalida")
            name=special[stem]+"."+q
        if name in new:raise ValueError("duplicata checkpoint")
        new[name]=v
    if len(new)!=702 or len(old)!=702:raise ValueError("702 chaves esperadas")
    return new

def upscale_rgb(a,device="cpu"):
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not(16<=a.shape[0]<=128 and 16<=a.shape[1]<=128):raise ValueError("RGB uint8 16..128 por eixo, x4; use recorte pequeno")
    if device not in ("cpu","cuda"):raise ValueError("dispositivo invalido")
    import torch
    if device=="cuda" and (not torch.cuda.is_available() or torch.cuda.mem_get_info()[0]<2**31):raise ValueError("CUDA indisponivel ou menos de 2GB livres")
    from RRDBNet_arch_original import RRDBNet
    torch.set_num_threads(1);path=_checkpoint("MOTRIZ_ULTRASHARP_WEIGHTS",WEIGHT_BYTES,WEIGHT_SHA)
    old=torch.load(path,map_location="cpu",weights_only=True);m=RRDBNet(3,3,64,23,32);m.load_state_dict(_mapped(old),strict=True);del old;m.eval().requires_grad_(False).to(device);x=torch.from_numpy(a.copy()).permute(2,0,1)[None].float().div(255).to(device)
    with torch.inference_mode():raw=m(x)[0].permute(1,2,0).cpu().numpy()
    del m,x
    if device=="cuda":torch.cuda.empty_cache()
    if raw.shape!=(a.shape[0]*4,a.shape[1]*4,3) or not np.isfinite(raw).all():raise ValueError("saida invalida")
    mn,mx=float(raw.min()),float(raw.max());bad=float(np.mean((raw<-.15)|(raw>1.15)))
    if mn<=-2 or mx>=2 or bad>=.001:raise ValueError("gate de faixa UltraSharp reprovado; nao aplicar")
    return np.rint(np.clip(raw,0,1)*255).astype(np.uint8),{"raw_min":mn,"raw_max":mx,"raw_outside_fraction":bad}

def executar(entrada,parametros=None):
    try:
        d,a,device=_grade(entrada,"aceita_estimativa_gan")
        if d.get("aceita_uso_privado_nao_comercial_cc_by_nc_sa") is not True:raise ValueError("CC-BY-NC-SA-4.0: somente uso privado nao comercial autorizado")
        o,info=upscale_rgb(a,device)
        return {"resultado":{"largura":o.shape[1],"altura":o.shape[0],"grade":o.tolist(),"info":info,"licenca_pesos":"CC-BY-NC-SA-4.0","autor_pesos":"Kim2091","fidelidade_gate":"REPROVADO","estimativa_gan":True,"recuperacao_optica_comprovada":False,"aplicado_fundo":False},"etapas":["licenca_opt_in","peso_sha256","strict_load","UltraSharpRRDBNetx4","raw_range_gate"]}
    except (ValueError,TypeError,RuntimeError,OSError,ImportError,KeyError) as e:return {"erro":str(e)}
