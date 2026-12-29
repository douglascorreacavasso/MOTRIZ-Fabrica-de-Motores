"""COMPOSIÇÃO VISUAL — análise geométrica de regiões declaradas.
Não extrai objetos de pixels e não mede qualidade artística subjetiva.
Variantes são propostas estruturais reversíveis; nenhuma edição de imagem.
"""
import math
import re
import statistics

HEX=re.compile(r"^#[0-9a-fA-F]{6}$")
TEXTOS={"texto","titulo","subtitulo","legenda","rotulo","paragrafo"}
BASES={"fundo","background","container","painel","superficie"}
PRI={"titulo":1.4,"subtitulo":1.16,"imagem":1.22,"foco":1.5,"botao":1.25,
     "texto":1.0,"legenda":.7,"rotulo":.85,"decoracao":.6,
     "background":0.0,"fundo":0.0,"container":.18,"painel":.18,"superficie":.18}
EPS=1e-10

def _n(v,nome,lo,hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError(f"{nome} fora de [{lo},{hi}]")
    return float(v)

def _str(v,nome,maxlen=80):
    if not isinstance(v,str) or not 1<=len(v)<=maxlen:
        raise ValueError(f"{nome} deve ser texto de 1 a {maxlen}")
    return v

def _h(v):
    if v is None: return None
    if not isinstance(v,str) or not HEX.fullmatch(v): raise ValueError("cor sRGB deve ser #RRGGBB")
    return v.upper()

def _lin(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def _lum(h):
    r,g,b=(_lin(int(h[i:i+2],16)/255) for i in (1,3,5))
    return .2126*r+.7152*g+.0722*b

def _contr(a,b):
    if not a or not b:return None
    x,y=sorted((_lum(a),_lum(b)),reverse=True)
    return (x+.05)/(y+.05)

def _r(x,n=6):return round(x,n)

def _box(a):return (a["x"],a["y"],a["x"]+a["w"],a["y"]+a["h"])

def _area(a):return a["w"]*a["h"]

def _inter(b,c):
    a0,b0,a1,b1=b; c0,d0,c1,d1=c
    return (max(a0,c0),max(b0,d0),min(a1,c1),min(b1,d1))

def _boxarea(b):return max(0,b[2]-b[0])*max(0,b[3]-b[1])

def _contains(a,b):
    xa,ya,za,wa=_box(a); xb,yb,zb,wb=_box(b)
    return xa<=xb+EPS and ya<=yb+EPS and za+EPS>=zb and wa+EPS>=wb

def _union(boxes):
    # Integração exata da união em faixas verticais; cada faixa une intervalos y.
    if not boxes:return 0.
    xs=sorted(set(x for b in boxes for x in (b[0],b[2])))
    tot=0.
    for a,b in zip(xs,xs[1:]):
        if b<=a:continue
        spans=sorted((r[1],r[3]) for r in boxes if r[0]<b and r[2]>a)
        if not spans:continue
        lo,hi=spans[0]; le=0.
        for l,h in spans[1:]:
            if l<=hi:hi=max(hi,h)
            else:le+=hi-lo;lo,hi=l,h
        tot+=(b-a)*(le+hi-lo)
    return min(1.,max(0.,tot))

def _load(raw):
    if not isinstance(raw,list) or not 1<=len(raw)<=64:
        raise ValueError("regioes deve conter 1..64 regiões")
    regs=[];ids=set()
    for i,row in enumerate(raw):
        if not isinstance(row,dict):raise ValueError("região deve ser objeto")
        rid=_str(row.get("id",f"r{i+1:02d}"),"id")
        if rid in ids:raise ValueError("ids duplicados")
        ids.add(rid)
        x=_n(row.get("x"),"x",0,1)
        y=_n(row.get("y"),"y",0,1)
        w=_n(row.get("w",row.get("largura")),"w",1e-6,1)
        h=_n(row.get("h",row.get("altura")),"h",1e-6,1)
        if x+w>1+EPS or y+h>1+EPS:raise ValueError("região fora do quadro normalizado")
        role=_str(row.get("papel","elemento"),"papel",40).lower()
        pai=row.get("pai")
        if pai is not None:pai=_str(pai,"pai")
        z=row.get("camada",i)
        if type(z) is not int or not -1000<=z<=1000:raise ValueError("camada inválida")
        flags={}
        for k in ("bloqueado","permitir_sobreposicao"):
            val=row.get(k,False)
            if type(val) is not bool:raise ValueError(k+" precisa ser booleano")
            flags[k]=val
        regs.append({"id":rid,"x":x,"y":y,"w":w,"h":h,"papel":role,
                     "peso":_n(row.get("peso",1),"peso",0,1),
                     "cor":_h(row.get("cor",row.get("color"))),
                     "cor_fundo":_h(row.get("cor_fundo")),"pai":pai,
                     "camada":z,**flags})
    m={a["id"]:a for a in regs}
    for a in regs:
        seen={a["id"]}; b=a
        while b["pai"] is not None:
            q=b["pai"]
            if q in seen or q not in m:raise ValueError("pai ausente ou ciclo de contencao")
            seen.add(q);p=m[q]
            if not _contains(p,b):raise ValueError("filho fora da região de seu pai")
            b=p
    return regs

def _anc(a,m):
    v=set()
    while a["pai"] is not None:
        v.add(a["pai"]);a=m[a["pai"]]
    return v

def _overlaps(r):
    m={a["id"]:a for a in r}; anc={a["id"]:_anc(a,m) for a in r}
    records=[]
    for i,a in enumerate(r):
        for b in r[i+1:]:
            it=_inter(_box(a),_box(b));ar=_boxarea(it)
            if ar<EPS:continue
            if a["papel"] in ("fundo","background") or b["papel"] in ("fundo","background"):
                cls="fundo"
            elif a["id"] in anc[b["id"]] or b["id"] in anc[a["id"]]:
                cls="contencao_declarada"
            elif a["permitir_sobreposicao"] or b["permitir_sobreposicao"]:
                cls="sobreposicao_permitida"
            elif _contains(a,b) or _contains(b,a):
                cls="contencao_nao_declarada"
            else:cls="intersecao"
            records.append({"a":a["id"],"b":b["id"],"classe":cls,
                 "area":_r(ar),"iou":_r(ar/(_area(a)+_area(b)-ar)),
                 "fracao_menor":_r(ar/min(_area(a),_area(b))),
                 "acima":a["id"] if a["camada"]>b["camada"] else b["id"],
                 "_box":it})
    return records

def _alinhamentos(regs,tol):
    out=[]
    for eixo,fields in (("x",("x","w")),("y",("y","h"))):
        k,kk=fields
        for classe,pos in (("inicio",0.),("centro",.5),("fim",1.)):
            xs=sorted((a[k]+a[kk]*pos,a["id"]) for a in regs)
            grupos=[]
            for x,rid in xs:
                if grupos and x-grupos[-1][0][0]<=tol:grupos[-1].append((x,rid))
                else:grupos.append([(x,rid)])
            for grupo in grupos:
                if len(grupo)>1:
                    out.append({"eixo":eixo,"classe":classe,
                        "posicao":_r(statistics.fmean(x for x,_ in grupo)),
                        "desvio":_r(grupo[-1][0]-grupo[0][0]),
                        "ids":[i for _,i in grupo]})
    return sorted(out,key=lambda g:(-len(g["ids"]),g["eixo"],g["posicao"],g["classe"]))

def _fundo_efetivo(a,m,bg):
    if a["cor_fundo"] is not None:return a["cor_fundo"],"informado"
    aa=a
    while aa["pai"] is not None:
        aa=m[aa["pai"]]
        if aa["cor"] is not None:return aa["cor"],"pai_declarado"
    return bg, "fundo_informado" if bg is not None else "indeterminado"

def _focus(regs,bg,aspect):
    m={a["id"]:a for a in regs}
    out=[]
    for a in regs:
        back,fonte=_fundo_efetivo(a,m,bg); cr=_contr(a["cor"],back)
        cd=math.log(cr,21) if cr is not None else .3
        pr=PRI.get(a["papel"],1)
        cx=a["x"]+a["w"]/2;cy=a["y"]+a["h"]/2
        sa=math.sqrt(_area(a))*a["peso"]*pr*(.5+.5*cd)
        d3=min(math.hypot((cx-x)*aspect,cy-y) for x in (1/3,2/3) for y in (1/3,2/3))/math.hypot(aspect,1)
        out.append({"id":a["id"],"papel":a["papel"],"centro":[_r(cx),_r(cy)],
                    "area":_r(_area(a)),"prioridade_heuristica":_r(sa),
                    "distancia_tercos_normalizada":_r(d3),
                    "cor":a["cor"],"fundo_efetivo":back,
                    "fonte_fundo":fonte,"contraste":_r(cr) if cr is not None else None})
    return sorted(out,key=lambda x:(-x["prioridade_heuristica"],x["id"]))

def _simetria(boxes,eixo):
    occ=_union(boxes)
    if occ<EPS:return None
    reflex=[(1-b[2],b[1],1-b[0],b[3]) if eixo=="x" else (b[0],1-b[3],b[2],1-b[1]) for b in boxes]
    uniao=_union(boxes+reflex);inter=max(0,2*occ-uniao)
    return _r(min(1,inter/uniao)) if uniao>EPS else None

def _metrics(regs,bg,aspect,tol):
    allvisible=[a for a in regs if a["papel"] not in ("fundo","background")]
    content=[a for a in regs if a["papel"] not in BASES]
    boxes=[_box(a) for a in content]
    allbox=[_box(a) for a in allvisible]
    occ=_union(boxes);occ_total=_union(allbox)
    over=_overlaps(regs)
    risk=[x for x in over if x["classe"]=="intersecao"]
    area_risco=_union([x["_box"] for x in risk])
    aligns=_alinhamentos(content,tol)
    focus=_focus(regs,bg,aspect)
    ff=[f for f in focus if f["papel"] not in BASES]
    # Não contamos pixels duas vezes para cobertura; foco é heurístico com pesos
    # por elemento (não um mapa de pixels).
    sw=sum(f["prioridade_heuristica"] for f in ff)
    if sw>EPS:
        c=[sum(f["prioridade_heuristica"]*f["centro"][j] for f in ff)/sw for j in (0,1)]
        disp=math.hypot((c[0]-.5)*aspect,c[1]-.5)/(.5*math.hypot(aspect,1))
        centro=[_r(v) for v in c];bal=_r(max(0,1-disp))
    else:centro=None;bal=None
    allids={a["id"] for a in content}
    aligned={i for g in aligns for i in g["ids"]}
    txt=[f for f in focus if f["papel"] in TEXTOS]
    cpass=sum(1 for f in txt if f["contraste"] is not None and f["contraste"]>=4.5)
    cfalha=sum(1 for f in txt if f["contraste"] is not None and f["contraste"]<4.5)
    desconhecido=len(txt)-cpass-cfalha
    if ff:
        top=ff[0]["prioridade_heuristica"]
        dominance=_r(top/sw) if sw>EPS else None
    else:dominance=None
    met={"regioes":len(regs),"regioes_conteudo":len(content),
         "ocupacao_conteudo":_r(occ),"espaco_livre":_r(1-occ),
         "ocupacao_sem_fundo":_r(occ_total),"centro_ponderado_heuristico":centro,
         "equilibrio_heuristico":bal,
         "simetria_geometrica_vertical_iou":_simetria(boxes,"x"),
         "simetria_geometrica_horizontal_iou":_simetria(boxes,"y"),
         "intersecoes_nao_declaradas":len(risk),"area_intersecao_nao_declarada":_r(area_risco),
         "contencoes_nao_declaradas":sum(x["classe"]=="contencao_nao_declarada" for x in over),
         "regioes_com_alinhamento":len(aligned),"fracao_regioes_alinhadas":_r(len(aligned)/len(allids)) if allids else None,
         "dominancia_foco_heuristica":dominance,
         "contraste_textos_4_5":{"passam":cpass,"falham":cfalha,"indeterminado":desconhecido},
         "aspecto_largura_altura":_r(aspect)}
    return met,over,aligns,focus

def _rows(regs,tol,direcao):
    rows=[]
    for a in sorted(regs,key=lambda a:(a["y"],a["x"],a["id"])):
        if a["papel"] in BASES:continue
        if rows and abs(a["y"]-rows[-1][0]["y"])<=tol:
            rows[-1].append(a)
        else:rows.append([a])
    out=[]
    for row in rows:
        row.sort(key=lambda a:((-a["x"] if direcao=="rtl" else a["x"]),a["id"]))
        out.extend(a["id"] for a in row)
    return out

def _move_group(regs,root,dx,dy):
    m={a["id"]:a for a in regs}
    members=[a for a in regs if a["id"]==root["id"] or root["id"] in _anc(a,m)]
    if any(a["bloqueado"] for a in members):return False
    if root["papel"] in ("fundo","background"):return False
    if root["pai"] is not None:p=m[root["pai"]]; x0,y0,x1,y1=_box(p)
    else:x0,y0,x1,y1=0,0,1,1
    dx=max(x0-root["x"],min(x1-root["x"]-root["w"],dx))
    dy=max(y0-root["y"],min(y1-root["y"]-root["h"],dy))
    if abs(dx)+abs(dy)<EPS:return False
    for a in members:
        a["x"]+=dx;a["y"]+=dy
    return True

def _candidate(regs,modo,passo,bg,aspect,tol,base):
    out=[dict(a) for a in regs];mov=False
    if modo=="grade":
        # Move roots e descendentes juntos. Não desloca filho isoladamente,
        # pois fundo, tipografia e ícones podem ter relação semântica.
        for a in out:
            if a["pai"] is not None:continue
            nx=round(a["x"]/passo)*passo;ny=round(a["y"]/passo)*passo
            mov=_move_group(out,a,nx-a["x"],ny-a["y"]) or mov
    elif modo=="centrar":
        # Translada em conjunto raízes de conteúdo livres. Não move fundos.
        rs=[a for a in out if a["pai"] is None and a["papel"] not in BASES]
        if rs:
            m={a["id"]:a for a in out}
            if any(b["bloqueado"] for a in rs for b in out if a["id"]==b["id"] or a["id"] in _anc(b,m)):
                return None
            x0=min(a["x"] for a in rs);y0=min(a["y"] for a in rs)
            x1=max(a["x"]+a["w"] for a in rs);y1=max(a["y"]+a["h"] for a in rs)
            dx=.5-(x0+x1)/2;dy=.5-(y0+y1)/2
            for a in rs:mov=_move_group(out,a,dx,dy) or mov
    if not mov:return None
    new,*_=_metrics(out,bg,aspect,tol)
    # Nenhuma mudança avaliada como melhora se interseções / contenções
    # não declaradas ou contraste de textos se deterioram.
    regress=(new["intersecoes_nao_declaradas"]>base["intersecoes_nao_declaradas"] or
        new["area_intersecao_nao_declarada"]>base["area_intersecao_nao_declarada"]+1e-6 or
        new["contencoes_nao_declaradas"]>base["contencoes_nao_declaradas"] or
        new["contraste_textos_4_5"]["falham"]>base["contraste_textos_4_5"]["falham"])
    align_gain=(new["fracao_regioes_alinhadas"] or 0)-(base["fracao_regioes_alinhadas"] or 0)
    bal_gain=(new["equilibrio_heuristico"] or 0)-(base["equilibrio_heuristico"] or 0)
    overlap_gain=base["area_intersecao_nao_declarada"]-new["area_intersecao_nao_declarada"]
    # Critério local, ponderado; não mede estética geral.
    gain=.5*align_gain+.35*bal_gain+.15*overlap_gain
    orig={a["id"]:a for a in regs}
    changes=[{"id":a["id"],"x":_r(a["x"]),"y":_r(a["y"]),
              "w":_r(a["w"]),"h":_r(a["h"])} for a in out
             if abs(a["x"]-orig[a["id"]]["x"])+abs(a["y"]-orig[a["id"]]["y"])>EPS]
    return {"modo":modo,"alteracoes_propostas":changes,
            "ganho_heuristico":_r(gain),"aceitavel_por_metrica":not regress and gain>1e-6,
            "regressao_objetiva_detectada":regress,
            "metricas":new,"estado":"hipotese_exige_revisao"}

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):
            raise ValueError("entrada exige objeto dados")
        d=entrada["dados"];parametros=parametros or {}
        regs=_load(d.get("regioes"))
        bg=_h(d.get("fundo"))
        if "largura" in d or "altura" in d:
            width=_n(d.get("largura"),"largura",1,100000)
            height=_n(d.get("altura"),"altura",1,100000)
            asp=_n(width/height,"aspecto",.05,20)
            if "aspecto" in d and abs(_n(d["aspecto"],"aspecto",.05,20)-asp)>1e-6:
                raise ValueError("aspecto diverge de largura/altura")
        else:asp=_n(d.get("aspecto",1),"aspecto",.05,20)
        tol=_n(d.get("tolerancia",parametros.get("tolerancia",.015)),"tolerancia",.001,.1)
        passo=_n(d.get("passo_grade",parametros.get("passo_grade",.025)),"passo_grade",.005,.2)
        direc=d.get("direcao","ltr")
        if direc not in ("ltr","rtl"):raise ValueError("direcao deve ser ltr ou rtl")
        met,over,aligns,focus=_metrics(regs,bg,asp,tol)
        rec=[]
        if met["intersecoes_nao_declaradas"]:
            rec.append({"tipo":"intersecao","acao":"revisar interseções parciais e declarar intenção de sobreposição"})
        if met["contencoes_nao_declaradas"]:
            rec.append({"tipo":"contencao","acao":"declarar parentesco de regiões para reduzir ambiguidade semântica"})
        ctext=met["contraste_textos_4_5"]
        if ctext["falham"]:
            rec.append({"tipo":"contraste","acao":"há texto com contraste inferior ao alvo 4,5; confirmar tamanho e fundo real"})
        if ctext["indeterminado"]:
            rec.append({"tipo":"contraste_desconhecido","acao":"informar cor de texto e fundo para medir"})
        if met["equilibrio_heuristico"] is not None and met["equilibrio_heuristico"]<.65:
            rec.append({"tipo":"equilibrio","acao":"testar distribuição de massa aparente; assimetria intencional pode ser adequada"})
        if met["regioes_conteudo"]>2 and (met["fracao_regioes_alinhadas"] or 0)<.5:
            rec.append({"tipo":"alinhamento","acao":"comparar alinhamento por guias e grade"})
        if met["dominancia_foco_heuristica"] is not None and met["regioes_conteudo"]>3 and met["dominancia_foco_heuristica"]<.25:
            rec.append({"tipo":"hierarquia","acao":"avaliar se foco principal precisa de reforço; não presume intenção visual"})
        vars=[v for modo in ("grade","centrar") if (v:=_candidate(regs,modo,passo,bg,asp,tol,met))]
        vars.sort(key=lambda x:(not x["aceitavel_por_metrica"],-x["ganho_heuristico"],x["modo"]))
        return {"resultado":{"schema":"motriz.composicao-visual/v1","metricas":met,
                 "regioes":[{**a,"area":_r(_area(a))} for a in regs],
                 "sobreposicoes":[{k:v for k,v in r.items() if k!="_box"} for r in over],
                 "alinhamentos":aligns,"focos":focus,
                 "ordem_leitura_heuristica":_rows(regs,tol,direc),
                 "hierarquia":{"primeiro_foco":next((f["id"] for f in focus if f["papel"] not in BASES and f["prioridade_heuristica"]>0),None),
                               "critério":"área, peso declarado, contraste conhecido e prioridade por papel"},
                 "recomendacoes":rec,"variantes":vars,
                 "escopo":"regiões normalizadas informadas; sem visão de pixels, previsão de atenção ou juízo artístico"},
                "etapas":["validacao","uniao_geometrica","sobreposicao_contencao","alinhamento",
                          "diagnostico_contraste","foco_heuristico","variantes_reversiveis"]}
    except (ValueError,TypeError,OverflowError,AttributeError) as exc:
        return {"erro":str(exc)}
