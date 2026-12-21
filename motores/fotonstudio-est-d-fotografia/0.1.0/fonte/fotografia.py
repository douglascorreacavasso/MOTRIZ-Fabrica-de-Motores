"""FOTON: processamento clássico RGB de 8 bits, receitas LUT congeladas."""
import hashlib
import io
import json
import math
from pathlib import Path
from PIL import Image, ImageChops, ImageStat, ImageFilter, ImageDraw
from .effects import MAX_PIXELS, abrir

def _rgba(im):
    if im.width*im.height>MAX_PIXELS:
        raise ValueError("Imagem acima de 20 MP.")
    return im.convert("RGBA")

def histograma(im):
    a=_rgba(im)
    mask=a.getchannel("A").point([0]+[255]*255)
    h=a.convert("RGB").histogram(mask=mask)
    if not sum(h[:256]): raise ValueError("Imagem sem pixels visíveis.")
    return [h[i:i+256] for i in (0,256,512)]

def _lut_validar(lut):
    if not isinstance(lut,list) or len(lut)!=3 or any(not isinstance(c,list) or len(c)!=256 or any(type(v) is not int or not 0<=v<=255 for v in c) for c in lut):
        raise ValueError("LUT RGB inválida: três canais de 256 inteiros.")
    return lut

def curva(pontos):
    if not isinstance(pontos,(list,tuple)) or len(pontos)!=3 or any(type(v) is not int or not 0<=v<=255 for v in pontos) or list(pontos)!=sorted(pontos):
        raise ValueError("Os três pontos da curva devem ser crescentes, entre 0 e 255.")
    xs=(0,64,128,192,255);ys=(0,*pontos,255)
    out=[]
    for i in range(4):
        for x in range(xs[i],xs[i+1]):
            out.append(round(ys[i]+(ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])))
    out.append(255)
    return [out.copy() for _ in range(3)]

def quantis(original,referencia):
    """Correspondência de CDF marginal; não exige alinhamento espacial."""
    result=[]
    for a,b in zip(histograma(original),histograma(referencia)):
        na,nb=sum(a),sum(b);j=0;cb=b[0];ca=0;lut=[]
        for v in a:
            ca+=v
            while j<255 and (cb*na<ca*nb or (ca==0 and b[j]==0)):
                j+=1;cb+=b[j]
            lut.append(j)
        result.append(lut)
    return result

def compor(a,b):
    _lut_validar(a);_lut_validar(b)
    return [[b[i][v] for v in a[i]] for i in range(3)]

def receita(lut,intensidade=100):
    if type(intensidade) is not int or not 0<=intensidade<=100: raise ValueError("Intensidade inválida.")
    return {"formato":"foton-lut","versao":1,"lut":[c.copy() for c in _lut_validar(lut)],"intensidade":intensidade}

def validar_receita(r):
    if not isinstance(r,dict) or set(r)!={"formato","versao","lut","intensidade"} or r["formato"]!="foton-lut" or type(r["versao"]) is not int or r["versao"]!=1:
        raise ValueError("Receita LUT incompatível.")
    return receita(r["lut"],r["intensidade"])

def aplicar_lut(im,r,mascara=None):
    r=validar_receita(r);a=_rgba(im);rgb=a.convert("RGB")
    out=rgb.point(sum(r["lut"],[]))
    if r["intensidade"]!=100:out=Image.blend(rgb,out,r["intensidade"]/100)
    if mascara is not None:
        if not isinstance(mascara,Image.Image) or mascara.size!=a.size: raise ValueError("Máscara com dimensões incompatíveis.")
        out=Image.composite(out,rgb,mascara.convert("L"))
    out.putalpha(a.getchannel("A"))
    return out

def mascara_elipse(tamanho,feather=0,inverter=False):
    w,h=tamanho
    if w<1 or h<1 or w*h>MAX_PIXELS or type(feather) is not int or not 0<=feather<=100:
        raise ValueError("Máscara inválida.")
    m=Image.new("L",tamanho)
    ImageDraw.Draw(m).ellipse((w//4,h//4,max(w//4,3*w//4-1),max(h//4,3*h//4-1)),fill=255)
    if feather:m=m.filter(ImageFilter.GaussianBlur(feather))
    return ImageChops.invert(m) if inverter else m

def distancia_cdf(a,b):
    """Média da distância absoluta entre CDFs RGB, intervalo 0–1."""
    values=[]
    for x,y in zip(histograma(a),histograma(b)):
        sx,sy=sum(x),sum(y);cx=cy=0;d=0
        for u,v in zip(x,y):
            cx+=u;cy+=v;d+=abs(cx/sx-cy/sy)
        values.append(d/256)
    return sum(values)/3

def comparar_alinhadas(a,b):
    a,b=_rgba(a),_rgba(b)
    if a.size!=b.size:raise ValueError("Comparação espacial exige dimensões iguais e alinhamento confirmado.")
    if ImageChops.difference(a.getchannel("A"),b.getchannel("A")).getbbox():
        raise ValueError("Alphas diferentes: comparação RGB espacial indisponível.")
    mask=a.getchannel("A").point([0]+[255]*255)
    if not mask.getbbox():raise ValueError("Não há pixels visíveis.")
    diff=ImageChops.difference(a.convert("RGB"),b.convert("RGB"))
    s=ImageStat.Stat(diff,mask=mask)
    mae=sum(s.mean)/3/255
    mse=sum(v*v for v in s.rms)/3
    psnr=None if mse==0 else 10*math.log10(255**2/mse)
    visual=Image.composite(diff.point([min(255,v*4) for v in range(256)]*3),Image.new("RGB",a.size),mask)
    return {"mae_rgb":mae,"psnr_db":psnr,"identicas_rgb_visivel":mse==0},visual

def carregar_receita(path):
    p=Path(path)
    if p.stat().st_size>65536:raise ValueError("Receita muito grande.")
    return validar_receita(json.loads(p.read_text(encoding="utf-8")))

def _exclusivo(destino,dados):
    p=Path(destino)
    f=p.open("xb")
    try:
        with f:f.write(dados)
    except BaseException:
        p.unlink(missing_ok=True);raise

def salvar_receita(path,r):
    _exclusivo(path,json.dumps(validar_receita(r),ensure_ascii=False,indent=2).encode("utf-8"))

def exportar_png(path,im):
    p=Path(path)
    if p.suffix.lower()!=".png":raise ValueError("Escolha saída PNG.")
    buf=io.BytesIO();_rgba(im).save(buf,format="PNG");_exclusivo(p,buf.getvalue())

def lote(paths,pasta,r,progresso=None,cancelado=None):
    """Receita global congelada; sem máscara espacial. Saídas exclusivas e manifesto por item."""
    r=validar_receita(r);pasta=Path(pasta)
    if not pasta.is_dir():raise ValueError("Diretório de saída inválido.")
    paths=list(paths)
    if not 1<=len(paths)<=1000:raise ValueError("Selecione entre 1 e 1000 imagens.")
    digest=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    report={"receita_sha256":digest,"itens":[],"cancelado":False}
    for i,path in enumerate(paths):
        if cancelado and cancelado():report["cancelado"]=True;break
        p=Path(path)
        item={"origem":str(p)}
        dest=pasta/(p.stem+"_foton.png")
        try:
            im=abrir(p);out=aplicar_lut(im,r);exportar_png(dest,out)
            item.update(estado="exportado",saida=str(dest))
        except Exception as exc:item.update(estado="falha",erro=str(exc))
        report["itens"].append(item)
        if progresso:progresso(i+1,len(paths))
    return report
