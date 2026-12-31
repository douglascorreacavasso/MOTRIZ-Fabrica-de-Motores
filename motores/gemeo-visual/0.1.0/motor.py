"""GÊMEO VISUAL: comparação conservadora de miniaturas RGB, somente candidatos."""
import hashlib, math, re
DIM=8
def num(x):return type(x) is int and 0<=x<=255
def limiar(p,k,d):
    v=p.get(k,d)
    if not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or not 0<=v<=1:
        raise ValueError("limiar inválido: "+k)
    return float(v)
def ler(im):
    if not isinstance(im,dict):raise ValueError("imagem precisa ser objeto")
    px=im.get("pixels_rgb")
    if not isinstance(px,list) or len(px)!=DIM or any(not isinstance(row,list) or len(row)!=DIM for row in px):
        raise ValueError("miniatura RGB precisa ter exatamente 8x8 pixels")
    if any(not isinstance(c,list) or len(c)!=3 or not all(num(x) for x in c) for row in px for c in row):
        raise ValueError("cada pixel: tríplice RGB inteira 0–255")
    sha=im.get("sha256_arquivo")
    if sha is not None and (not isinstance(sha,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",sha)):
        raise ValueError("SHA256 declarado inválido")
    dims=im.get("dimensoes_origem")
    if not isinstance(dims,list) or len(dims)!=2 or any(type(x) is not int or not 1<=x<=100000 for x in dims):raise ValueError("dimensoes_origem: dois inteiros positivos")
    rgb=[c for row in px for c in row]
    g=[(299*c[0]+587*c[1]+114*c[2])/1000 for c in rgb]
    h=[g[r*DIM+c]>g[r*DIM+c+1] for r in range(DIM) for c in range(DIM-1)]
    v=[g[r*DIM+c]>g[(r+1)*DIM+c] for r in range(DIM-1) for c in range(DIM)]
    hist=[[0]*16 for _ in range(3)]
    for rgb0 in rgb:
        for c in range(3):hist[c][rgb0[c]//16]+=1
    return {"rgb":rgb,"greys":g,"bits":h+v,"hist":hist,"sha_declarado":sha.lower() if sha else None,"dim":dims,"hash_miniatura":hashlib.sha256(bytes(x for c in rgb for x in c)).hexdigest()}
def qualidade(x):
    g=x["greys"]
    m=sum(g)/len(g)
    contrast=math.sqrt(sum((v-m)**2 for v in g)/len(g))
    return {"pixels_origem":x["dim"][0]*x["dim"][1],"contraste_miniatura":round(contrast,4),"luminosidade_media_miniatura":round(m,4)}
def calcular(e,p):
    a,b=ler(e.get("imagem_a")),ler(e.get("imagem_b"))
    mae=sum(abs(x-y) for z,w in zip(a["rgb"],b["rgb"]) for x,y in zip(z,w))/(DIM*DIM*3*255)
    estrutural=sum(x!=y for x,y in zip(a["bits"],b["bits"]))/len(a["bits"])
    cdf=0
    for i in range(3):
        x=y=0
        for v,w in zip(a["hist"][i],b["hist"][i]):
            x+=v;y+=w;cdf+=abs(x-y)/(DIM*DIM)
    cdf/=48
    da,db=a["dim"],b["dim"]
    ra,rb=da[0]/da[1],db[0]/db[1]
    aspecto=min(ra,rb)/max(ra,rb)
    estrutural_max=limiar(p,"estrutural_max",.15)
    mae_max=limiar(p,"mae_max",.10)
    cdf_max=limiar(p,"cdf_max",.12)
    aspecto_min=limiar(p,"aspecto_min",.9)
    sha_igual=a["sha_declarado"] is not None and a["sha_declarado"]==b["sha_declarado"]
    mini_igual=a["hash_miniatura"]==b["hash_miniatura"]
    visual=estrutural<=estrutural_max and mae<=mae_max and cdf<=cdf_max and aspecto>=aspecto_min
    # Mesmo SHA declarado não substitui hash do arquivo independente no chamador.
    if sha_igual and not visual:estado="conflito_metadados"
    elif mini_igual and aspecto>=aspecto_min:estado="miniatura_igual"
    elif visual:estado="candidato_visual"
    else:estado="diferente_nesta_comparacao"
    return {"estado":estado,"sha256_declarado_igual":sha_igual,"miniatura_igual":mini_igual,"candidato_visual":visual,"distancia_estrutural":round(estrutural,6),"mae_normalizado":round(mae,6),"distancia_cdf":round(cdf,6),"razao_aspectos":round(aspecto,6),"qualidade_a":qualidade(a),"qualidade_b":qualidade(b),"exige_revisao_humana":True,"autoriza_exclusao":False}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada,parametros or {})
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
