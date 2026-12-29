"""DIREÇÃO DE ESTILO CRIATIVO — seletor de alternativas cromáticas.
Métricas e perfis pré-registrados (não aprendidos), contraste como porta dura.
Nenhum candidato é gerado, nenhum original alterado, nenhum julgamento artístico.
"""
import json
import math
import re
import statistics
import colorsys

PERFIS = json.loads(r'''{"neon_futuro":{"pesos":{"contraste":0.2,"fundo":0.16,"croma":0.23,"matiz":0.18,"diversidade":0.14,"luz":0.09},"fundo":[0.12,0.28],"croma":[0.13,0.26],"luz":[0.55,0.85],"matiz":[195,328]},"luxo_real":{"pesos":{"contraste":0.22,"fundo":0.18,"croma":0.16,"matiz":0.2,"diversidade":0.1,"luz":0.14},"fundo":[0.12,0.36],"croma":[0.06,0.15],"luz":[0.5,0.85],"matiz":[90,295]},"natureza":{"pesos":{"contraste":0.2,"fundo":0.1,"croma":0.2,"matiz":0.23,"diversidade":0.12,"luz":0.15},"fundo":[0.3,0.9],"croma":[0.045,0.16],"luz":[0.35,0.8],"matiz":[135,80]},"pastel":{"pesos":{"contraste":0.2,"fundo":0.18,"croma":0.18,"matiz":0.12,"diversidade":0.12,"luz":0.2},"fundo":[0.78,0.99],"croma":[0.03,0.14],"luz":[0.72,0.95],"matiz":[340,80,160,250]},"retro":{"pesos":{"contraste":0.2,"fundo":0.1,"croma":0.18,"matiz":0.24,"diversidade":0.14,"luz":0.14},"fundo":[0.25,0.9],"croma":[0.06,0.23],"luz":[0.48,0.85],"matiz":[55,190,10]},"glitch":{"pesos":{"contraste":0.19,"fundo":0.15,"croma":0.25,"matiz":0.17,"diversidade":0.17,"luz":0.07},"fundo":[0.08,0.27],"croma":[0.14,0.28],"luz":[0.5,0.82],"matiz":[25,195,325]},"livre":{"pesos":{"contraste":0.28,"fundo":0.06,"croma":0.12,"matiz":0,"diversidade":0.36,"luz":0.18},"fundo":[0,1],"croma":[0.04,0.25],"luz":[0,1],"matiz":[]}}''')
PRE_REGISTRO_SHA256="a87a339cf1ca49202798cceb24d476b36efd574ed8e019d19d4d4e6d02da6afc"
HEX=re.compile(r"^#[0-9a-fA-F]{6}$")
EPS=1e-10

def _num(v,n,lo,hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError(f"{n} deve ser número finito entre {lo} e {hi}")
    return float(v)

def _id(v):
    if not isinstance(v,str) or not 1<=len(v)<=96 or not v.strip() or v!=v.strip():
        raise ValueError("id deve ser texto não vazio, 1..96 caracteres, sem espaço de borda")
    if any(ord(c)<32 or ord(c)==127 for c in v):raise ValueError("id com caracteres de controle")
    return v

def _cor(v):
    if not isinstance(v,str) or not HEX.fullmatch(v):
        raise ValueError("cor deve ser #RRGGBB (sRGB opaco)")
    return v.upper()

def _rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))

def _lin(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def _y(h):
    r,g,b=map(_lin,_rgb(h))
    return .2126*r+.7152*g+.0722*b

def _contraste(a,b):
    x,y=sorted((_y(a),_y(b)),reverse=True)
    return (x+.05)/(y+.05)

def _lab(h):
    r,g,b=map(_lin,_rgb(h))
    l=(.4122214708*r+.5363325363*g+.0514459929*b)**(1/3)
    m=(.2119034982*r+.6806995451*g+.1073969566*b)**(1/3)
    s=(.0883024619*r+.2817188376*g+.6299787005*b)**(1/3)
    return (.2104542553*l+.7936177850*m-.0040720468*s,
            1.9779984951*l-2.4285922050*m+.4505937099*s,
            .0259040371*l+.7827717662*m-.8086757660*s)

def _croma(lab):return math.hypot(lab[1],lab[2])

def _hue(lab):
    return math.degrees(math.atan2(lab[2],lab[1]))%360 if _croma(lab)>=.025 else None

def _distance(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def _dist_h(a,b):return abs(((a-b+180)%360)-180)

def _aderencia(a,b):return math.exp(-(_dist_h(a,b)/50)**2)

def _band(v,interval,tol):
    if v is None:return 0.0
    lo,hi=interval
    dist=max(0,lo-v,v-hi)
    return max(0.,1-dist/tol)

def _arr(x,n=6):return round(x,n) if x is not None else None

def _hue_scores(hues,alvos):
    if not hues or not alvos:return 0.0,0.0,0.0
    ader=statistics.fmean(max(_aderencia(a,b) for b in alvos) for a in hues)
    cob=statistics.fmean(max(_aderencia(a,b) for a in hues) for b in alvos)
    return .60*ader+.40*cob,ader,cob

def _describe(h,lab):
    return {"cor":h,"oklab":[_arr(v) for v in lab],"oklch":[_arr(lab[0]),_arr(_croma(lab)),_arr(_hue(lab),3)],
            "luminancia_srgb":_arr(_y(h)),"saturacao_hsl":_arr(colorsys.rgb_to_hls(*_rgb(h))[2])}

def _score_candidate(c,profile,threshold,require_text):
    rid=c["id"]
    try:
        raw=c.get("cores")
        if not isinstance(raw,list) or not 1<=len(raw)<=32:
            raise ValueError("cores deve ter entre 1 e 32 hex")
        raw=[_cor(h) for h in raw]
        cores=list(dict.fromkeys(raw))
        fundo=_cor(c.get("fundo"))
        texto=_cor(c["texto"]) if c.get("texto") is not None else None
    except (ValueError,TypeError) as exc:
        return {"id":rid,"estado":"rejeitado_invalido","elegivel":False,
                "motivo":str(exc),"score":None,"score_heuristico":None},None
    ratio=_contraste(texto,fundo) if texto is not None else None
    accents=[v for v in cores if v not in (fundo,texto)]
    labs=[_lab(v) for v in accents]
    bg_l=_lab(fundo)[0]
    hue=[v for lab in labs if (v:=_hue(lab)) is not None]
    chroma_mean=statistics.fmean(map(_croma,labs)) if labs else None
    l_mean=statistics.fmean(lab[0] for lab in labs) if labs else None
    sat_mean=statistics.fmean(colorsys.rgb_to_hls(*_rgb(c))[2] for c in accents) if accents else None
    ds=[_distance(a,b) for i,a in enumerate(labs) for b in labs[i+1:]]
    dist_med=statistics.median(ds) if ds else 0.0
    hs,prox_h,cob_h=_hue_scores(hue,profile["matiz"])
    div=.4*min(1,len(accents)/3)+.6*min(1,dist_med/.22)
    val={"contraste":min(1,ratio/7) if ratio is not None else None,
         "fundo":_band(bg_l,profile["fundo"],.25),
         "croma":_band(chroma_mean,profile["croma"],.12),
         "matiz":hs,
         "diversidade":div,
         "luz":_band(l_mean,profile["luz"],.25)}
    pesos=dict(profile["pesos"]); removido=0.
    if ratio is None and not require_text:
        removido=pesos["contraste"];pesos["contraste"]=0.
        total=sum(pesos.values())
        pesos={k:w/total for k,w in pesos.items()}
    motivo=None
    if require_text and texto is None:motivo="texto obrigatório ausente"
    elif require_text and ratio+EPS<threshold:motivo="contraste texto/fundo abaixo do limite obrigatório"
    elegivel=motivo is None
    # Nunca calcula score elegível para uma combinação proibida. Diagnóstico
    # parcial permanece para explicar a decisão, sem alterar texto ou paleta.
    contrib={k:pesos[k]*float(v or 0.) for k,v in val.items()} if elegivel else None
    score=sum(contrib.values()) if contrib is not None else None
    rec={"id":rid,"estado":"elegivel" if elegivel else "rejeitado_contraste",
         "elegivel":elegivel,"motivo":motivo,"score":_arr(score),"score_heuristico":_arr(score),
         "cores":cores,"fundo":fundo,"texto":texto,
         "metricas":{"contraste":_arr(ratio),"luminancia_fundo":_arr(_y(fundo)),
                     "luminancia_texto":_arr(_y(texto)) if texto is not None else None,
                     "oklab_l_fundo":_arr(bg_l),"croma_medio_acentos":_arr(chroma_mean),
                     "oklab_l_medio_acentos":_arr(l_mean),"saturacao_hsl_media_acentos":_arr(sat_mean),
                     "n_cores_distintas":len(cores),"n_cores_duplicadas":len(raw)-len(cores),
                     "n_acentos":len(accents),"n_acentos_cromaticos":len(hue),
                     "matizes_acentos":[_arr(h,3) for h in hue],
                     "matiz_aderencia_media":_arr(prox_h),"matiz_cobertura_alvos":_arr(cob_h),
                     "mediana_delta_oklab":_arr(dist_med),
                     "acento_detalhes":[_describe(h,l) for h,l in zip(accents,labs)]},
         "pontuacoes":{k:_arr(v) for k,v in val.items()},
         "pesos_efetivos":{k:_arr(w) for k,w in pesos.items()},
         "peso_contraste_redistribuido":_arr(removido),
         "contribuicoes":{k:_arr(v) for k,v in contrib.items()} if contrib is not None else None,
         "porta_contraste":{"obrigatoria":require_text,"min_contraste":threshold,
                             "razao":_arr(ratio),"passa":bool(ratio is not None and ratio+EPS>=threshold),
                             "estado":"indeterminado_texto_opcional" if texto is None and not require_text else
                                      "informativo" if not require_text else "obrigatorio"}}
    return rec,score

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):
            raise ValueError("entrada exige objeto dados")
        d=entrada["dados"];parametros=parametros or {}
        estilo=d.get("estilo","livre")
        if estilo not in PERFIS:raise ValueError("perfil de estilo desconhecido")
        profile=PERFIS[estilo]
        require_text=d.get("exigir_texto",True)
        if type(require_text) is not bool:raise ValueError("exigir_texto deve ser booleano")
        threshold=_num(d.get("min_contraste",parametros.get("min_contraste",4.5)),"min_contraste",1,21)
        can=d.get("candidatos")
        if not isinstance(can,list) or not 1<=len(can)<=64:
            raise ValueError("candidatos deve conter 1..64 objetos")
        ids=set()
        for c in can:
            if not isinstance(c,dict):raise ValueError("candidato deve ser objeto")
            rid=_id(c.get("id"))
            if rid.casefold() in ids:raise ValueError("IDs de candidatos duplicados (casefold)")
            ids.add(rid.casefold())
        allscores=[];eligible=[]
        for c in can:
            rec,score=_score_candidate(c,profile,threshold,require_text)
            allscores.append(rec)
            if rec["elegivel"]:eligible.append((score,rec))
        eligible.sort(key=lambda x:(-x[0],x[1]["id"]))
        ranking=[{"id":r["id"],"score":r["score"],"score_heuristico":r["score_heuristico"],
                  "contraste":r["metricas"]["contraste"],"ordem":i+1}
                 for i,(_,r) in enumerate(eligible)]
        sel=eligible[0][1] if eligible else None
        return {"resultado":{"schema":"motriz.direcao-estilo-criativo/v1",
             "estilo":estilo,"estado":"selecionado" if sel else "abstencao",
             "id_escolhido":sel["id"] if sel else None,"score_escolhido":sel["score"] if sel else None,
             "perfil":profile,"pre_registro_sha256":PRE_REGISTRO_SHA256,
             "candidatos_recebidos":len(can),"candidatos_elegiveis":len(eligible),
             "candidatos_rejeitados":len(can)-len(eligible),
             "ranking":ranking,"avaliacoes":allscores,"selecionado":sel,
             "motivo_abstencao":None if sel else "nenhum candidato elegível nas restrições declaradas",
             "desempate":"score real decrescente; id lexicográfico",
             "escopo":"aderência a perfil heurístico com métricas objetivas de cor; não gera, não aprende, não garante estética ou acessibilidade integral"},
             "etapas":["validar_requisicao","validar_candidatos","porta_contraste",
                       "medir_oklab_oklch","pontuar_aderencia_pre_registrada","ordenar_ou_abster"]}
    except (ValueError,TypeError,AttributeError,OverflowError) as exc:
        return {"erro":str(exc)}
