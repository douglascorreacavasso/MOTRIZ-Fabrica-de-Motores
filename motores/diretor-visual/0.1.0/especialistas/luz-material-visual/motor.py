"""Deterministic bounded visual photometry over user-provided RGB samples, no I/O."""
import math, statistics
from collections import Counter
def _round(x): return round(float(x),6)
def _srgb(v):
    z=v/255
    return z/12.92 if z<=.04045 else ((z+.055)/1.055)**2.4
def _rgb(v):
    if isinstance(v,str) and len(v)==7 and v[0]=='#':
        try: return tuple(int(v[i:i+2],16) for i in (1,3,5))+(255,)
        except ValueError: pass
    if isinstance(v,(list,tuple)) and len(v) in (3,4) and all(type(x) is int and 0<=x<=255 for x in v):
        return tuple(v)+(255,) if len(v)==3 else tuple(v)
    raise ValueError('pixel deve ser #RRGGBB, RGB ou RGBA de bytes')
def _entropy(counts):
    n=sum(counts)
    return -sum((v/n)*math.log2(v/n) for v in counts if v) if n else 0
def _percentile(values,q):
    j=(len(values)-1)*q; a=int(j); b=min(a+1,len(values)-1)
    return values[a]+(values[b]-values[a])*(j-a)
def _metrics(d):
    g=d.get('grade',d.get('pixels'))
    if not isinstance(g,list) or not 2<=len(g)<=64 or not isinstance(g[0],list) or not 2<=len(g[0])<=64:
        raise ValueError('grade retangular de 2 a 64 linhas/colunas')
    h,w=len(g),len(g[0]); ymap=[]; amap=[]; rgbset=Counter(); vals=[]
    for row in g:
        if not isinstance(row,list) or len(row)!=w: raise ValueError('grade irregular')
        ys=[]; aa=[]
        for p in row:
            r,g2,b,a=_rgb(p)
            aa.append(a>0)
            y=.2126*_srgb(r)+.7152*_srgb(g2)+.0722*_srgb(b) if a else None
            ys.append(y)
            if a: vals.append(y); rgbset[(r//32,g2//32,b//32)]+=1
        ymap.append(ys); amap.append(aa)
    if not vals: raise ValueError('grade transparente sem amostras visiveis')
    vals.sort(); n=len(vals); mean=statistics.fmean(vals); p05=_percentile(vals,.05); p95=_percentile(vals,.95); median=_percentile(vals,.5)
    hist=[0]*16
    for v in vals: hist[min(15,int(v*16))]+=1
    dx=[];dy=[];absdiff=[];corr=[]
    pairs=Counter()
    for i in range(h):
        for j in range(w):
            v=ymap[i][j]
            if v is None: continue
            for ni,nj,axis in ((i,j+1,dx),(i+1,j,dy)):
                if ni>=h or nj>=w: continue
                u=ymap[ni][nj]
                if u is None: continue
                diff=u-v;axis.append(diff);absdiff.append(abs(diff));pairs[(min(7,int(v*8)),min(7,int(u*8)))]+=1
                corr.append((v-mean)*(u-mean))
    sd=statistics.pstdev(vals)
    pc=sum(pairs.values())
    glcm_contrast=sum((a-b)**2*c for (a,b),c in pairs.items())/pc if pc else 0
    homogeneity=sum(c/(1+abs(a-b)) for (a,b),c in pairs.items())/pc if pc else 0
    gx=statistics.fmean(dx) if dx else 0;gy=statistics.fmean(dy) if dy else 0
    cells=[]
    for i in range(min(4,h)):
        for j in range(min(4,w)):
            y0=i*h//min(4,h); y1=(i+1)*h//min(4,h);x0=j*w//min(4,w);x1=(j+1)*w//min(4,w)
            z=[ymap[a][b] for a in range(y0,y1) for b in range(x0,x1) if ymap[a][b] is not None]
            cells.append({'x':_round(x0/w),'y':_round(y0/h),'w':_round((x1-x0)/w),'h':_round((y1-y0)/h),'luminancia_media':_round(statistics.fmean(z)) if z else None,'amostras':len(z)})
    bright_cells=[c for c in cells if c['amostras']]
    maxc=max(bright_cells,key=lambda c:c['luminancia_media'])
    lowc=min(bright_cells,key=lambda c:c['luminancia_media'])
    sombras=sum(v<.08 for v in vals)/n; altas=sum(v>.8 for v in vals)/n
    black=sum(v<.002 for v in vals)/n;white=sum(v>.98 for v in vals)/n
    texture=statistics.fmean(absdiff) if absdiff else 0
    recommandations=[]
    if black>.15: recommandations.append('Verificar perda de detalhe em pretos; sombreado visual pode ser intencional.')
    if white>.15: recommandations.append('Verificar detalhe nas altas luzes.')
    if p95-p05<.12: recommandations.append('Faixa tonal estreita nesta amostra; testar contraste de acordo com objetivo.')
    if texture>.22: recommandations.append('Variacao local forte; testar legibilidade de elementos sobrepostos.')
    if not recommandations: recommandations.append('Nenhum alerta heuristico forte; revisar artisticamente no contexto.')
    return {'largura':w,'altura':h,'amostras_visiveis':n,'fracao_visivel':_round(n/(w*h)),
    'luminancia':{'media':_round(mean),'mediana':_round(median),'minimo':_round(vals[0]),'maximo':_round(vals[-1]),'p05':_round(p05),'p95':_round(p95),'desvio':_round(sd),'histograma_16':hist},
    'exposicao':{'sombras':_round(sombras),'altas_luzes':_round(altas),'meios_tons':_round(1-sombras-altas),'pretos_quase_clipped':_round(black),'brancos_quase_clipped':_round(white)},
    'contraste':{'razao_extremos':_round((vals[-1]+.05)/(vals[0]+.05)),'faixa_robusta':_round(p95-p05),'rms':_round(sd),'diferenca_local_media':_round(texture)},
    'gradiente':{'x':_round(gx),'y':_round(gy),'magnitude':_round(math.hypot(gx,gy)),'angulo_graus':_round(math.degrees(math.atan2(gy,gx))) if abs(gx)+abs(gy)>1e-12 else None},
    'textura_visual':{'entropia_tonal_bits':_round(_entropy(hist)),'entropia_cor_quantizada_bits':_round(_entropy(rgbset.values())),'contraste_coocorrencia_8':_round(glcm_contrast),'homogeneidade':_round(homogeneity),'entropia_coocorrencia_bits':_round(_entropy(pairs.values())),'autocovariancia_vizinhos':_round(statistics.fmean(corr)) if corr else 0},
    'mapa_regioes':cells,'regiao_mais_clara':maxc,'regiao_mais_escura':lowc,'recomendacoes':recommandations,
    'escopo':'fotometria e textura aparentes; nao infere rugosidade, albedo, fonte de luz ou material fisico; alpha zero omitido, alpha parcial contado sem composicao de fundo'}
def executar(entrada,parametros=None):
    try:
        d=entrada.get('dados') if isinstance(entrada,dict) else None
        if not isinstance(d,dict): raise ValueError('dados deve ser objeto')
        return {'resultado':_metrics(d),'etapas':['validacao','luminancia_linear_srgb','estatistica_robusta','gradientes_e_coocorrencia','mapa_regional','alertas_heuristicos']}
    except (ValueError,TypeError,OverflowError) as e: return {'erro':str(e)}

