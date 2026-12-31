"""ESPELHO ANGULAR: hipóteses de orientação e recorte de miniaturas declaradas."""
import math
N=8
def ler(x):
    if not isinstance(x,dict):raise ValueError("imagem precisa ser objeto")
    p=x.get("pixels_rgb");d=x.get("dimensoes_origem")
    if not isinstance(p,list) or len(p)!=N or any(not isinstance(r,list) or len(r)!=N for r in p):
        raise ValueError("miniatura precisa ser RGB 8x8")
    if any(not isinstance(c,list) or len(c)!=3 or any(type(v) is not int or not 0<=v<=255 for v in c) for r in p for c in r):
        raise ValueError("pixel RGB inválido")
    if not isinstance(d,list) or len(d)!=2 or any(type(v) is not int or not 1<=v<=100000 for v in d):
        raise ValueError("dimensões de origem inválidas")
    return p,d
def rot(p):
    return [list(r) for r in zip(*p[::-1])]
def esp(p):
    return [r[::-1] for r in p]
def mae(a,b):
    return sum(abs(x-y) for ra,rb in zip(a,b) for ca,cb in zip(ra,rb) for x,y in zip(ca,cb))/(N*N*3*255)
def aspecto(a,b):
    x,y=a[0]/a[1],b[0]/b[1]
    return min(x,y)/max(x,y)
def reamostrar_recorte(p,x,y,k):
    return [[p[y+min(k-1,((2*i+1)*k)//(2*N))][x+min(k-1,((2*j+1)*k)//(2*N))] for j in range(N)] for i in range(N)]
def limite(p,k,d):
    v=p.get(k,d)
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1:raise ValueError("parâmetro inválido: "+k)
    return v
def calcular(e,p):
    a,da=ler(e.get("imagem_a"));b,db=ler(e.get("imagem_b"))
    max_mae=limite(p,"distancia_max",.08); margem=limite(p,"margem_ambiguidade",.025); asp=limite(p,"aspecto_min",.9)
    scores=[]
    for prefix,original in (("rotacao",a),("espelho_horizontal_rotacao",esp(a))):
        q=original
        for graus in (0,90,180,270):
            dims=da[::-1] if graus in (90,270) else da
            ar=aspecto(dims,db)
            scores.append({"transformacao":prefix+"_"+str(graus),"distancia":mae(q,b),"aspecto_compativel":ar>=asp})
            q=rot(q)
    elegiveis=sorted((x for x in scores if x["aspecto_compativel"]),key=lambda x:(x["distancia"],x["transformacao"]))
    boas=[x for x in elegiveis if x["distancia"]<=max_mae]
    crop=[]; estado="sem_hipotese_compativel"; destaque=None
    if boas:
        melhores=[x for x in boas if x["distancia"]-boas[0]["distancia"]<=margem]
        if len(melhores)>1:estado="orientacao_ambigua"
        else:
            destaque=melhores[0]["transformacao"]
            estado="candidato_espelhamento" if destaque.startswith("espelho") else ("candidato_sem_rotacao" if destaque=="rotacao_0" else "candidato_rotacao")
    elif aspecto(da,db)>=asp:
        # Detecta somente recortes quadrados da grade, sem transformação combinada nem reconstrução.
        for nome,orig,alvo in (("A_para_B",a,b),("B_para_A",b,a)):
            for k in (4,6):
                for y in range(N-k+1):
                    for x in range(N-k+1):
                        m=mae(reamostrar_recorte(orig,x,y,k),alvo)
                        if m<=max_mae:crop.append({"sentido":nome,"janela_grade":[x,y,k,k],"distancia":m})
        crop.sort(key=lambda x:(x["distancia"],x["sentido"],x["janela_grade"]))
        if crop:
            fortes=[x for x in crop if x["distancia"]-crop[0]["distancia"]<=margem]
            estado="recorte_ambiguo" if len(fortes)>1 else "candidato_recorte"
            destaque=crop[0] if len(fortes)==1 else None
    # Reportar números arredondados somente depois da decisão.
    for x in scores+crop:x["distancia"]=round(x["distancia"],6)
    return {"estado":estado,"destaque":destaque,"orientacoes":scores,"recortes_compativeis":crop,"autoriza_exclusao":False,"equivalencia_integral_comprovada":False}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada,parametros or {})
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
