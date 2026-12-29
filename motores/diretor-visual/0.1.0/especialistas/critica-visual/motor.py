"""CRITICA VISUAL: gates objetivos e priorizacao contextual, sem juiz estetico."""
import math, re, itertools, hashlib, json
HEX=re.compile(r'^#[0-9a-fA-F]{6}$')
METRICS=('contrast','separation','palette_fit','complexity_fit')
def obj(v,k):
    if not isinstance(v,dict): raise ValueError(k+' deve ser objeto')
    return v
def num(v,lo,hi,k):
    if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError(k+' fora do intervalo')
    return float(v)
def string(v,k,maxlen=100):
    if not isinstance(v,str) or not 1<=len(v)<=maxlen: raise ValueError(k+' invalido')
    return v
def color(v):
    if not isinstance(v,str) or not HEX.fullmatch(v): raise ValueError('cor hex RGB invalida')
    return v.upper()
def rgb(x): return [int(x[i:i+2],16)/255.0 for i in (1,3,5)]
def lin(x): return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def luminance(x): return sum(a*lin(b) for a,b in zip((.2126,.7152,.0722),rgb(x)))
def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)
def lab(x):
    r,g,b=map(lin,rgb(x))
    l=(.4122214708*r+.5363325363*g+.0514459929*b)**(1/3)
    m=(.2119034982*r+.6806995451*g+.1073969566*b)**(1/3)
    s=(.0883024619*r+.2817188376*g+.6299787005*b)**(1/3)
    return (.2104542553*l+.793617785*m-.0040720468*s,1.9779984951*l-2.428592205*m+.4505937099*s,.0259040371*l+.7827717662*m-.808675766*s)
def box(x):
    if not isinstance(x,list) or len(x)!=4: raise ValueError('box deve conter x,y,w,h')
    x,y,w,h=[num(z,0,1,'box') for z in x]
    if w<=0 or h<=0 or x+w>1+1e-10 or y+h>1+1e-10: raise ValueError('box excede area normalizada ou vazia')
    return x,y,w,h
def intersection(a,b):
    x,y,w,h=a;u,v,p,q=b
    i=max(0,min(x+w,u+p)-max(x,u))*max(0,min(y+h,v+q)-max(y,v))
    return i/min(w*h,p*q)
def cfg(d):
    c=obj(d.get('context',{}),'context')
    contrast_required=c.get('contrast_required',True)
    if type(contrast_required) is not bool: raise ValueError('contrast_required deve ser booleano')
    req=c.get('required_roles',['text'])
    if not isinstance(req,list) or len(req)>10 or any(not isinstance(s,str) or not s for s in req): raise ValueError('required_roles invalido')
    r=c.get('weights',{k:1 for k in METRICS})
    if not isinstance(r,dict) or set(r)!=set(METRICS): raise ValueError('weights deve conter '+','.join(METRICS))
    r={k:num(v,0,10,'weight') for k,v in r.items()}
    if not sum(r.values()): raise ValueError('weights vazios')
    r={k:v/sum(r.values()) for k,v in r.items()}
    me=c.get('max_elements',48)
    if type(me) is not int or not 1<=me<=64: raise ValueError('max_elements invalido')
    return {'contrast_required':contrast_required,'min_contrast':num(c.get('min_contrast',4.5),1,21,'min_contrast'),
            'max_overlap':num(c.get('max_overlap',.15),0,1,'max_overlap'),
            'max_elements':me,'target_elements':num(c.get('target_elements',8),1,64,'target_elements'),
            'target_diversity':num(c.get('target_diversity',.36),0,1.5,'target_diversity'),
            'required_roles':sorted(set(req)),'weights':r}
def evaluate(v,c,fb):
    v=obj(v,'candidate');cid=string(v.get('id'),'id')
    palette=v.get('palette',[])
    if not isinstance(palette,list) or not 1<=len(palette)<=20: raise ValueError('palette deve ter 1..20 cores')
    palette=list(dict.fromkeys(map(color,palette)))
    bg=color(v.get('background'));els=v.get('elements')
    if not isinstance(els,list) or not len(els)<=64: raise ValueError('elements deve ter ate 64 elementos')
    entries=[];ids=set()
    for item in els:
        item=obj(item,'elemento');i=string(item.get('id'),'element.id')
        if i in ids: raise ValueError('id de elemento duplicado')
        ids.add(i);role=string(item.get('role'),'role')
        allow=item.get('allow_overlap',False)
        if type(allow) is not bool: raise ValueError('allow_overlap deve ser booleano')
        text=role in ('text','heading','label','button_text','caption')
        fg=color(item.get('foreground')) if text or 'foreground' in item else None
        ebg=color(item.get('background',bg))
        entries.append({'id':i,'role':role,'box':box(item.get('box')),'allow_overlap':allow,'contrast':contrast(fg,ebg) if text else None})
    textels=[e for e in entries if e['contrast'] is not None]
    fails=[e['id'] for e in textels if e['contrast']+1e-9<c['min_contrast']]
    # Pair omitted only when BOTH declare intentional layering.
    pairs=[(intersection(a['box'],b['box']),a['id'],b['id']) for a,b in itertools.combinations(entries,2) if not (a['allow_overlap'] and b['allow_overlap'])]
    worst=max((p[0] for p in pairs),default=0)
    overlapfails=[{'a':a,'b':b,'fraction_smaller':round(i,6)} for i,a,b in pairs if i>c['max_overlap']+1e-9]
    labs=list(map(lab,palette))
    ds=[math.dist(a,b) for a,b in itertools.combinations(labs,2)]
    diversity=sum(ds)/len(ds) if ds else 0
    missing=sorted(set(c['required_roles'])-{e['role'] for e in entries})
    mincr=min((e['contrast'] for e in textels),default=None)
    metrics={'contrast':min(1,mincr/max(c['min_contrast'],7)) if mincr is not None else None,
             'separation':1-worst,'palette_fit':max(0,1-abs(diversity-c['target_diversity'])/max(.3,c['target_diversity'])),
             'complexity_fit':max(0,1-abs(len(entries)-c['target_elements'])/max(c['target_elements'],8))}
    gates={'contrast':not fails and bool(textels),
           'overlap':not overlapfails,'complexity':len(entries)<=c['max_elements'],'roles':not missing}
    # Explicit absent text is unknown, not a known failure; critical text gate must abstain.
    if not textels:gates['contrast']=None
    contrast_applicability='measured' if textels else ('unknown_required' if c['contrast_required'] else 'not_applicable')
    applicable=[k for k in METRICS if metrics[k] is not None]
    weight_sum=sum(c['weights'][k] for k in applicable)
    gates['objective_metrics']=weight_sum>0
    feasible=all(x is True or (k=='contrast' and x is None and not c['contrast_required']) for k,x in gates.items())
    score=sum(c['weights'][k]*metrics[k] for k in applicable)/weight_sum if weight_sum else 0
    preference=.05*fb.get(cid,0.0)
    return {'id':cid,'feasible':feasible,'gates':gates,'metrics':{k:round(x,6) if x is not None else None for k,x in metrics.items()},
            'score_objective':round(score,6),'feedback_offset':round(preference,6),'objective_weights_effective':{k:round(c['weights'][k]/weight_sum,6) for k in applicable} if weight_sum else {},
            'score_contextual':round(max(0,min(1,score+preference)),6),
            'diagnostics':{'text_count':len(textels),'contrast_applicability':contrast_applicability,'minimum_text_contrast':round(mincr,6) if mincr is not None else None,
             'text_failures':fails,'maximum_overlap_fraction_smaller':round(worst,6),'overlap_violations':overlapfails,
             'palette_count_unique':len(palette),'palette_mean_oklab_distance':round(diversity,6),'element_count':len(entries),'missing_roles':missing,
             'unknowns':([] if textels or not c['contrast_required'] else ['contraste de texto sem amostra'])+['renderizacao, tipografia e contexto visual nao observados']}}
def dominates(a,b,keys):
    return bool(keys) and all(a[k]>=b[k] for k in keys) and any(a[k]>b[k] for k in keys)
def run(entrada,parametros):
    d=obj(obj(entrada,'entrada').get('dados'),'dados')
    c=cfg(d); candidates=d.get('candidates')
    if not isinstance(candidates,list) or not 1<=len(candidates)<=24: raise ValueError('candidates deve conter 1..24 itens')
    f=obj(d.get('feedback',{}),'feedback')
    f={string(k,'feedback.id'):num(v,-1,1,'feedback') for k,v in f.items()}
    rows=[evaluate(v,c,f) for v in candidates]
    if len({x['id'] for x in rows})!=len(rows): raise ValueError('id de candidato duplicado')
    if not set(f).issubset({x['id'] for x in rows}): raise ValueError('feedback para candidato ausente')
    ok=[x for x in rows if x['feasible']]
    pareto_metrics=[k for k in METRICS if ok and all(x['metrics'][k] is not None for x in ok)]
    front={x['id'] for x in ok if not any(dominates(y['metrics'],x['metrics'],pareto_metrics) for y in ok if y is not x)}
    for x in rows:x['pareto']=x['id'] in front
    rows.sort(key=lambda x:(not x['feasible'],not x['pareto'],-x['score_contextual'],x['id']))
    selected=rows[0]['id'] if ok else None
    return {'resultado':{'schema':'motriz.critica-visual/v1','selected':selected,'abstain':not bool(ok),
        'ranking':[x['id'] for x in rows],'pareto':sorted(front),'pareto_metrics':pareto_metrics,'candidates':rows,'context':c,
        'limits':['Pontuacao compara objetivos declarados, nao beleza universal.','Box normalizada e cor declarada nao comprovam render real; texto sobre imagem requer medir pixels.','Feedback limitado a +/-0.05; nao altera portoes ou Pareto.','Contraste e diversidade calculados em sRGB e OKLab; sem inferencia semantica ou preferencia humana nao fornecida.','Contraste N/A quando opcional e sem texto: pesos renormalizados por candidato; Pareto usa as metricas mensuradas em todos os elegiveis; texto presente sempre sujeito ao portao.']},
        'etapas':['validacao','contraste_srgb','intersecao_normalizada','distancia_oklab','portoes','pareto','ranking_contextual']}
def executar(entrada,parametros=None):
    try:return run(entrada,parametros)
    except (ValueError,TypeError,KeyError,OverflowError) as e:return {'erro':str(e)}

