"""HARMONIA CROMÁTICA — núcleo matemático de cor para direção visual.
Métricas sRGB / OKLab e contraste; variantes heurísticas, não certificação
de gosto, visão clínica ou qualidade artística. Não lê arquivos nem escreve estado.
"""
import math
import re
import statistics

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
CATALOGO = {
    "monocromatico": (0, 0, 0, 0, 0),
    "analogo": (-60, -30, 0, 30, 60),
    "complementar": (0, 180),
    "complementar_dividido": (0, 150, 210),
    "triadico": (0, 120, 240),
    "tetradico": (0, 60, 180, 240),
}
MATRIZES = {
    # aproximações lineares de dicromacia; apenas diagnóstico heurístico
    "protanopia": ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
    "deuteranopia": ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881)),
    "tritanopia": ((1.255528, -.076749, -.178779), (-.078411, .930809, .147602), (.004733, .691367, .303900)),
}
def _num(v,nome,lo,hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError(f"{nome} fora de [{lo}, {hi}]")
    return float(v)

def _cor(v):
    if not isinstance(v,str) or not HEX.fullmatch(v):
        raise ValueError("cor deve ser #RRGGBB (sRGB opaco)")
    return v.upper()

def _rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))

def _linear(v):
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def _srgb(v):
    return v*12.92 if v<=.0031308 else 1.055*v**(1/2.4)-.055

def _clip(v):
    return min(1.0,max(0.0,v))

def _hexlin(rgb):
    return "#"+"".join(f"{round(_clip(_srgb(_clip(v)))*255):02X}" for v in rgb)

def luminancia(h):
    r,g,b=map(_linear,_rgb(h))
    return .2126*r+.7152*g+.0722*b

def contraste(a,b):
    x,y=sorted((luminancia(a),luminancia(b)),reverse=True)
    return (x+.05)/(y+.05)

def _cb(x):
    return math.copysign(abs(x)**(1/3),x)

def _lablin(rgb):
    r,g,b=rgb
    l=_cb(.4122214708*r+.5363325363*g+.0514459929*b)
    m=_cb(.2119034982*r+.6806995451*g+.1073969566*b)
    s=_cb(.0883024619*r+.2817188376*g+.6299787005*b)
    return (.2104542553*l+.7936177850*m-.0040720468*s,
            1.9779984951*l-2.4285922050*m+.4505937099*s,
            .0259040371*l+.7827717662*m-.8086757660*s)

def oklab(h):
    return _lablin(tuple(map(_linear,_rgb(h))))

def _lch(lab):
    l,a,b=lab
    c=math.hypot(a,b)
    return l,c,(math.degrees(math.atan2(b,a))%360 if c>=1e-5 else None)

def _linear_from_lab(l,a,b):
    lp=(l+.3963377774*a+.2158037573*b)**3
    mp=(l-.1055613458*a-.0638541728*b)**3
    sp=(l-.0894841775*a-1.2914855480*b)**3
    return (4.0767416621*lp-3.3077115913*mp+.2309699292*sp,
            -1.2684380046*lp+2.6097574011*mp-.3413193965*sp,
            -.0041960863*lp-.7034186147*mp+1.7076147010*sp)

def _gamut(l,c,h):
    # redução de croma a L/h fixos; clipping apenas no arredondamento final
    def rgb(ch):
        return _linear_from_lab(l,ch*math.cos(math.radians(h)),ch*math.sin(math.radians(h)))
    def ok(vals):
        return all(-1e-8<=v<=1+1e-8 for v in vals)
    if ok(rgb(c)): return _hexlin(rgb(c)),False
    lo,hi=0.,c
    for _ in range(24):
        mid=(lo+hi)/2
        if ok(rgb(mid)): lo=mid
        else: hi=mid
    return _hexlin(rgb(lo)),True

def _dist(a,b):
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def _sim(h,mat):
    rgb=tuple(map(_linear,_rgb(h)))
    return tuple(_clip(sum(a*b for a,b in zip(row,rgb))) for row in mat)

def _r(x,n=6):
    return round(x,n)

def _controles(cores):
    if not isinstance(cores,list) or not 1<=len(cores)<=32:
        raise ValueError("cores deve conter de 1 a 32 hex ou objetos cor/peso")
    vals={}
    for c in cores:
        if isinstance(c,dict):
            h=_cor(c.get("cor",c.get("color")))
            p=_num(c.get("peso",c.get("weight",1)),"peso",0,1000000)
        else:
            h,p=_cor(c),1.
        vals[h]=vals.get(h,0)+p
    if not sum(vals.values())>0:
        raise ValueError("a soma dos pesos deve ser positiva")
    s=sum(vals.values())
    return list(vals), {h:w/s for h,w in vals.items()}

def _papeis(cores,fundo,texto,limiar,pesos=None):
    pesos=pesos or {c:0 for c in cores}
    bg=fundo if fundo is not None else max(cores,key=lambda c:(pesos.get(c,0),-luminancia(c),c))
    fg=texto if texto is not None else max(cores+["#FFFFFF","#000000"],key=lambda c:(contraste(c,bg),c))
    l0=oklab(bg)
    can=[c for c in cores if c!=bg and c!=fg] or [c for c in cores if c!=bg] or [fg]
    a=max(can,key=lambda c:(.5*min(contraste(c,bg)/4.5,1)+_dist(oklab(c),l0)+math.hypot(*oklab(c)[1:]),c))
    rest=[c for c in cores if c not in (bg,fg,a)]
    sec=max(rest,key=lambda c:(_dist(oklab(a),oklab(c)),c)) if rest else a
    sup=min([c for c in cores if c!=bg] or [bg],key=lambda c:(_dist(oklab(c),l0),c))
    ak=max(("#000000","#FFFFFF"),key=lambda c:contraste(c,a))
    sk=max(("#000000","#FFFFFF"),key=lambda c:contraste(c,sup))
    return {"fundo":bg,"texto":fg,"acento":a,"secundaria":sec,"superficie":sup,
            "texto_sobre_acento":ak,"texto_sobre_superficie":sk,
            "contraste_texto_fundo":_r(contraste(fg,bg)),
            "legivel_limiar":contraste(fg,bg)+1e-9>=limiar,
            "fonte_fundo":"solicitado" if fundo else "heuristica_peso_luminancia",
            "fonte_texto":"solicitado" if texto else "maximo_contraste",
            "contraste_texto_superficie":_r(contraste(sk,sup)),
            "contraste_acento_fundo":_r(contraste(a,bg)),
            "contraste_texto_acento":_r(contraste(ak,a))}

def _cvd(cores):
    combos=[(i,j) for i in range(len(cores)) for j in range(i+1,len(cores))]
    orig=list(map(oklab,cores))
    baseline=[_dist(orig[i],orig[j]) for i,j in combos]
    out={}
    for nome,mat in MATRIZES.items():
        sim=[_sim(c,mat) for c in cores]
        labs=list(map(_lablin,sim))
        ds=[_dist(labs[i],labs[j]) for i,j in combos]
        # limiar heurístico de proximidade .05, não norma clínica
        alertas=[{"a":cores[i],"b":cores[j],"delta_oklab":_r(d),
                   "delta_original":_r(base)} for (i,j),d,base in zip(combos,ds,baseline)
                   if d<.05 and base>=.05]
        out[nome]={"cores_simuladas":[_hexlin(s) for s in sim],
                   "delta_minimo":_r(min(ds)) if ds else None,
                   "pares_colapsados":alertas[:12],"quantidade_alertas":len(alertas)}
    return out

def _metricas(cores,papeis):
    labs=list(map(oklab,cores))
    ds=[_dist(a,b) for i,a in enumerate(labs) for b in labs[i+1:]]
    return {"cores_unicas":len(set(cores)),
            "amplitude_luminancia":_r(max(map(luminancia,cores))-min(map(luminancia,cores))),
            "amplitude_oklab_l":_r(max(l[0] for l in labs)-min(l[0] for l in labs)),
            "croma_medio":_r(statistics.fmean(math.hypot(a,b) for _,a,b in labs)),
            "delta_oklab_minimo":_r(min(ds)) if ds else None,
            "delta_oklab_medio":_r(statistics.fmean(ds)) if ds else None,
            "contraste_texto_fundo":papeis["contraste_texto_fundo"],
            "contraste_acento_fundo":papeis["contraste_acento_fundo"]}

def _variante(nome,h,base_c,estilo,giro):
    ofs=CATALOGO[nome]
    ls=(.20,.40,.58,.78,.94) if estilo=="claro" else (.15,.31,.48,.67,.86)
    reqc=max(.035,min(.27,base_c*1.13))
    usados=[]; mapeadas=0
    for i,l in enumerate(ls):
        ch=reqc*(.38 if i in (0,4) else 1.15 if i==2 else .9)
        cor,clamp=_gamut(l,ch,h+ofs[i%len(ofs)]+giro)
        usados.append(cor); mapeadas+=int(clamp)
    return usados,mapeadas

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):
            raise ValueError("entrada exige objeto dados")
        d=entrada["dados"]; parametros=parametros or {}
        cores,pesos=_controles(d.get("cores"))
        fundo=_cor(d["fundo"]) if d.get("fundo") is not None else None
        texto=_cor(d["texto"]) if d.get("texto") is not None else None
        limiar=_num(d.get("limiar",parametros.get("limiar",4.5)),"limiar",1,21)
        modo=d.get("modo","auto")
        if modo not in ("auto",*CATALOGO): raise ValueError("modo de harmonia desconhecido")
        estilo=d.get("estilo","auto")
        if estilo not in ("auto","claro","escuro"): raise ValueError("estilo deve ser auto, claro ou escuro")
        seed=d.get("semente",0)
        if type(seed) is not int or not 0<=seed<=2**31-1: raise ValueError("semente deve ser inteiro de 0..2147483647")
        giro=((seed*2654435761)%21)-10 if seed else 0
        labs={h:oklab(h) for h in cores}
        lchs={h:_lch(labs[h]) for h in cores}
        base=d.get("base")
        if base is not None:
            base=_cor(base); lbase,cbase,hbase=_lch(oklab(base))
        else:
            base=max(cores,key=lambda c:(lchs[c][1]*math.sqrt(pesos[c]),lchs[c][1],c))
            lbase,cbase,hbase=lchs[base]
        # Cinza não tem matiz. 0° é escolha de projeto, não inferência da entrada.
        achromatico=hbase is None or cbase<.02
        hbase=0.0 if achromatico else hbase
        roles=_papeis(cores,fundo,texto,limiar,pesos)
        if estilo=="auto": estilo="escuro" if luminancia(roles["fundo"])<.25 else "claro"
        info=[{"cor":c,"peso":_r(pesos[c]),"luminancia":_r(luminancia(c)),
               "oklab":[_r(v) for v in labs[c]],
               "oklch":[_r(lchs[c][0]),_r(lchs[c][1]),
                        _r(lchs[c][2],3) if lchs[c][2] is not None and lchs[c][1]>=.02 else None],
               "texto_preto":_r(contraste(c,"#000000")),"texto_branco":_r(contraste(c,"#FFFFFF"))} for c in cores]
        pairs=[{"a":a,"b":b,"razao":_r(contraste(a,b)),
                "normal_4_5":contraste(a,b)>=4.5,"grande_3":contraste(a,b)>=3,
                "limiar_solicitado":contraste(a,b)>=limiar,
                "delta_oklab":_r(_dist(labs[a],labs[b]))} for i,a in enumerate(cores) for b in cores[i+1:]]
        cvd=_cvd(cores); vars=[]
        mods=list(CATALOGO) if modo=="auto" else [modo]
        for name in mods:
            cols,clamp=_variante(name,hbase,cbase,estilo,giro)
            rp=_papeis(cols,cols[0] if estilo=="escuro" else cols[-1],texto,limiar)
            m=_metricas(cols,rp)
            ncvd=sum(c["quantidade_alertas"] for c in _cvd(cols).values())
            score=(.50*min(1,rp["contraste_texto_fundo"]/limiar)+
                   .22*min(1,m["amplitude_oklab_l"]/.65)+
                   .18*min(1,(m["delta_oklab_minimo"] or 0)/.12)+
                   .10*max(0,1-ncvd/10))
            vars.append({"modo":name,"cores":cols,"papeis":rp,"gamut_mapeadas":clamp,
                         "metricas":m,"cvd_alertas":ncvd,"score_heuristico":_r(score),
                         "limites":"sRGB opaco; preferências estéticas exigem avaliação humana"})
        vars.sort(key=lambda v:(-v["score_heuristico"],v["modo"]))
        recom=[]
        if not roles["legivel_limiar"]:
            recom.append({"tipo":"contraste","acao":"ajustar texto ou fundo","responsavel":"humano"})
        if any(v["quantidade_alertas"] for v in cvd.values()):
            recom.append({"tipo":"cvd","acao":"reforçar distinções por formas, padrões ou rótulos; não confiar só em cor"})
        if achromatico:
            recom.append({"tipo":"matiz_indefinido","acao":"selecionar matiz de projeto se desejar variante cromática"})
        if max(pesos.values())>.85 and len(cores)>1:
            recom.append({"tipo":"peso_dominante","acao":"testar proporções visuais em composição real"})
        return {"resultado":{"schema":"motriz.harmonia-cromatica/v1","cores":cores,
                "cores_info":info,"papeis":roles,"contrastes":pairs,"cvd":cvd,
                "base":{"cor":base,"matiz":None if achromatico else _r(hbase,3),
                        "croma":_r(cbase),"matiz_de_projeto":_r((hbase+giro)%360,3)},
                "harmonias":{m:list(CATALOGO[m]) for m in mods},"variantes":vars,
                "metricas":_metricas(cores,roles),"recomendacoes":recom,
                "escopo":"harmonia heurística e métricas objetivas; sem inferência clínica, sem juízo artístico"},
                "etapas":["validacao","srgb_linear_oklab","contraste","diagnostico_cvd",
                          "harmonias_gamut_mapping","papeis_variantes_recomendacoes"]}
    except (ValueError,TypeError,OverflowError,AttributeError) as exc:
        return {"erro":str(exc)}
