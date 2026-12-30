"""Adapter to authors' HAT-L PSNR x4. No automatic downloads. Not optical restoration."""
import os,hashlib,torch,numpy as np
from pathlib import Path
from hat_arch_inference import HAT
WEIGHT_SHA="5992bd38522f2b8faf11ea4bd8ee08de92465bb66892166576999afc36d60043"
WEIGHT_BYTES=165774123
_MODELS={}

def _load(device):
    if device in _MODELS:return _MODELS[device]
    if device not in ("cpu","cuda"):raise ValueError("device cpu ou cuda")
    path=Path(os.environ.get("MOTRIZ_HATL_WEIGHTS", ""));
    if not path.is_file() or path.stat().st_size!=WEIGHT_BYTES:raise ValueError("checkpoint oficial ausente; configure MOTRIZ_HATL_WEIGHTS")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    if h.hexdigest()!=WEIGHT_SHA:raise ValueError("checkpoint SHA-256 invalido")
    if device=="cuda" and not torch.cuda.is_available():raise ValueError("CUDA nao disponivel neste runtime")
    torch.set_num_threads(1)
    w=torch.load(path,map_location="cpu",weights_only=True);st=w["params_ema"] if "params_ema" in w else w["params"] if "params" in w else w
    model=HAT(upscale=4,in_chans=3,img_size=64,window_size=16,compress_ratio=3,squeeze_factor=30,conv_scale=.01,overlap_ratio=.5,img_range=1.,depths=[6]*12,embed_dim=180,num_heads=[6]*12,mlp_ratio=2,upsampler="pixelshuffle",resi_connection="1conv")
    model.load_state_dict(st,strict=True);model.eval().to(device);_MODELS[device]=model
    return model

def upscale(a,tile=64,pad=16,device="cpu"):
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or not (16<=a.shape[0]<=2048 and 16<=a.shape[1]<=2048):raise ValueError("RGB uint8, 16..2048 pixels por eixo")
    if type(tile)!=int or tile not in (32,64,96,128) or pad!=16:raise ValueError("tile permitido 32/64/96/128; pad 16")
    if a.shape[0]*a.shape[1]*16>20_000_000:raise ValueError("saida acima de 20MP; recorte a entrada")
    model=_load(device);H,W=a.shape[:2];x=torch.from_numpy(a.copy()).permute(2,0,1)[None].float().div(255);out=np.zeros((H*4,W*4,3),np.uint8)
    for y in range(0,H,tile):
        for j in range(0,W,tile):
            y0=max(0,y-pad);x0=max(0,j-pad);y1=min(H,y+tile+pad);x1=min(W,j+tile+pad);z=x[:,:,y0:y1,x0:x1];hh,ww=z.shape[-2:];ph=(-hh)%16;pw=(-ww)%16
            z=torch.nn.functional.pad(z,(0,pw,0,ph),mode="reflect").to(device)
            with torch.inference_mode():res=model(z).float().clamp(0,1)
            del z
            b=res[0,:,:hh*4,:ww*4].permute(1,2,0).mul(255).round().byte().cpu().numpy();rows=min(tile,H-y);cols=min(tile,W-j)
            out[y*4:(y+rows)*4,j*4:(j+cols)*4]=b[(y-y0)*4:(y-y0+rows)*4,(j-x0)*4:(j-x0+cols)*4]
    return out

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("dados objeto obrigatorio")
        d=entrada["dados"];g=d.get("grade")
        if not isinstance(g,list) or not 16<=len(g)<=64 or not isinstance(g[0],list) or not 16<=len(g[0])<=64:raise ValueError("grade RGB 16..64 por eixo")
        w=len(g[0]);
        if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError("RGB inteiros 0..255; grade retangular")
        if d.get("aceita_ampliacao") is not True:raise ValueError("aceite explicitamente ampliacao x4 (estimativa de novos pixels)")
        out=upscale(np.array(g,np.uint8),tile=d.get("tile",64),device=d.get("dispositivo","cpu"));return {"resultado":{"largura":out.shape[1],"altura":out.shape[0],"grade":out.tolist(),"estimativa_super_resolucao":True,"estimativa_gan":False,"recuperacao_optica_comprovada":False},"etapas":["peso_sha256","strict_load","HAT_L_PSNR_tile","estimativa_super_resolucao"]}
    except (ValueError,TypeError,RuntimeError,OSError) as e:return {"erro":str(e)}
