"""IDENTIDADE VISUAL: perfil portatil, locks, comparacao e revisao candidata.
Sem acesso a arquivos, rede, reconhecimento biometrico ou identificacao de obras.
"""
import math, re, hashlib, json
SCHEMA='motriz.identidade-visual/v1'
HEX=re.compile(r'^#[0-9a-fA-F]{6}$')
SHA=re.compile(r'^[0-9a-f]{64}$')
KEY=re.compile(r'^[a-zA-Z][a-zA-Z0-9_-]{0,63}$')
MOTIFS={'circles','rectangles','triangles','diamonds','lines','dots','waves','grid','arcs','zigzag','organic','none'}
MISSING=object()
def cjson(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(cjson(x).encode('utf8')).hexdigest()
def obj(v,k):
    if not isinstance(v,dict):raise ValueError(k+' deve ser objeto')
    return v
def key(v,k):
    if not isinstance(v,str) or not KEY.fullmatch(v):raise ValueError(k+' identificador invalido')
    return v
def txt(v,k,n=100):
    if not isinstance(v,str) or not 1<=len(v)<=n or any(ord(c)<32 for c in v):raise ValueError(k+' texto invalido')
    return v
def num(v,a,b,k):
    if type(v) not in (int,float) or not math.isfinite(v) or not a<=v<=b:raise ValueError(k+' numero invalido')
    return float(v)
def integer(v,a,b,k):
    if type(v) is not int or not a<=v<=b:raise ValueError(k+' inteiro invalido')
    return v
def sha(v,k):
    if not isinstance(v,str) or not SHA.fullmatch(v):raise ValueError(k+' hash invalido')
    return v
def color(v):
    if not isinstance(v,str) or not HEX.fullmatch(v):raise ValueError('cor RGB invalida')
    return v.upper()
def fields(d,allowed,k):
    if set(d)-set(allowed):raise ValueError(k+' campos desconhecidos: '+','.join(sorted(set(d)-set(allowed))))
def palette(v,partial=False):
    d=obj(v,'palette')
    if not (0 if partial else 1)<=len(d)<=20:raise ValueError('palette requer 1..20 papeis')
    return {key(k,'palette.role'):color(x) for k,x in sorted(d.items())}
def typography(v,partial=False):
    d=obj(v,'typography')
    if len(d)>12:raise ValueError('maximo 12 papeis tipograficos')
    out={}
    names={'family','size','weight','line_height','tracking','style'}
    for role,val in sorted(d.items()):
        role=key(role,'typography.role');t=obj(val,'typography.item');fields(t,names,'typography.item')
        if not partial and not {'family','size','weight','line_height','tracking'}.issubset(t):raise ValueError('atributos tipograficos incompletos')
        q={}
        if 'family' in t:q['family']=txt(t['family'],'family')
        if 'size' in t:q['size']=num(t['size'],1,512,'size')
        if 'weight' in t:q['weight']=integer(t['weight'],100,1000,'weight')
        if 'line_height' in t:q['line_height']=num(t['line_height'],.5,4,'line_height')
        if 'tracking' in t:q['tracking']=num(t['tracking'],-.3,.6,'tracking')
        if 'style' in t or not partial or {'family','size','weight','line_height','tracking'}.issubset(t):
            q['style']=t.get('style','normal')
            if q['style'] not in ('normal','italic','oblique'):raise ValueError('style invalido')
        out[role]=q
    return out
def geometry(v,partial=False):
    d=obj(v,'geometry');fields(d,('radius','stroke_width','motifs'),'geometry')
    if not partial and set(d)!={'radius','stroke_width','motifs'}:raise ValueError('geometry incompleta')
    out={}
    if 'radius' in d:out['radius']=num(d['radius'],0,128,'radius')
    if 'stroke_width' in d:out['stroke_width']=num(d['stroke_width'],0,32,'stroke_width')
    if 'motifs' in d:
        ms=d['motifs']
        if not isinstance(ms,list) or len(ms)>10 or any(not isinstance(m,str) or m not in MOTIFS for m in ms) or len(set(ms))!=len(ms) or ('none' in ms and len(ms)>1):raise ValueError('motivos devem ser genericos e distintos')
        out['motifs']=sorted(x for x in ms if x!='none')
    return out
def resolve(q,path):
    v=q
    for k in path.split('.'):
        if not isinstance(v,dict) or k not in v:return MISSING
        v=v[k]
    return v
def profile(raw):
    d=obj(raw,'profile');fields(d,('schema','identity_id','revision','parent_sha256','source_sha256','palette','typography','geometry','locked_tokens'),'profile')
    if d.get('schema',SCHEMA)!=SCHEMA:raise ValueError('schema de identidade invalido')
    rev=integer(d.get('revision',1),1,1000000,'revision')
    parent=d.get('parent_sha256')
    if rev==1:
        if parent is not None:raise ValueError('primeira revisao nao tem pai')
    else:sha(parent,'parent_sha256')
    q={'schema':SCHEMA,'identity_id':key(d.get('identity_id'),'identity_id'),'revision':rev,'parent_sha256':parent,
       'source_sha256':sha(d.get('source_sha256'),'source_sha256'),'palette':palette(d.get('palette')),
       'typography':typography(d.get('typography')),'geometry':geometry(d.get('geometry'))}
    locks=d.get('locked_tokens',[])
    if not isinstance(locks,list) or len(locks)>40 or any(not isinstance(x,str) or len(x)>200 or x.split('.')[0] not in ('palette','typography','geometry') or '.' not in x or resolve(q,x) is MISSING for x in locks) or len(set(locks))!=len(locks):raise ValueError('locked_tokens requer paths existentes e distintos')
    q['locked_tokens']=sorted(locks)
    return q
def variant(raw):
    d=obj(raw,'variant');fields(d,('id','identity_id','source_sha256','palette','typography','geometry'),'variant')
    q={'id':key(d.get('id'),'variant.id')}
    if 'identity_id' in d:q['identity_id']=key(d['identity_id'],'variant.identity_id')
    if 'source_sha256' in d:q['source_sha256']=sha(d['source_sha256'],'variant.source_sha256')
    if 'palette' in d:q['palette']=palette(d['palette'],True)
    if 'typography' in d:q['typography']=typography(d['typography'],True)
    if 'geometry' in d:q['geometry']=geometry(d['geometry'],True)
    return q
def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def lab(x):
    r,g,b=[linear(int(x[i:i+2],16)/255) for i in (1,3,5)]
    l=(.4122214708*r+.5363325363*g+.0514459929*b)**(1/3)
    m=(.2119034982*r+.6806995451*g+.1073969566*b)**(1/3)
    s=(.0883024619*r+.2817188376*g+.6299787005*b)**(1/3)
    return (.2104542553*l+.793617785*m-.0040720468*s,1.9779984951*l-2.428592205*m+.4505937099*s,.0259040371*l+.7827717662*m-.808675766*s)
def context(d):
    c=obj(d,'context')
    limits={'max_mean_color_delta':(.06,0,1.5),'max_color_delta':(.12,0,1.5),'max_weight_delta':(100,0,900),
      'max_size_relative':(.20,0,10),'max_line_height_delta':(.2,0,3.5),'max_tracking_delta':(.08,0,.9),
      'max_radius_delta':(4,0,128),'max_stroke_delta':(1,0,32),'min_motif_similarity':(.5,0,1)}
    fields(c,set(limits)|{'allow_family_change','allow_style_change'},'context')
    out={k:num(c.get(k,default),mn,mx,k) for k,(default,mn,mx) in limits.items()}
    for key_ in ('allow_family_change','allow_style_change'):
        x=c.get(key_,False)
        if type(x) is not bool:raise ValueError(key_+' booleano requerido')
        out[key_]=x
    return out
def gate(known,fail):
    return False if fail else (True if known else None)
def lock_state(base,actual):
    if actual is MISSING:return 'unknown'
    if isinstance(base,dict) and isinstance(actual,dict):
        states=[lock_state(x,actual.get(k,MISSING)) for k,x in base.items()]
        if 'changed' in states or set(actual)-set(base):return 'changed'
        return 'unknown' if 'unknown' in states else 'same'
    return 'same' if actual==base else 'changed'
def compare(p,v,c):
    identity=gate('identity_id' in v,v.get('identity_id',p['identity_id'])!=p['identity_id'])
    lock_rows=[]
    for path in p['locked_tokens']:
        base=resolve(p,path);actual=resolve(v,path)
        state=lock_state(base,actual)
        lock_rows.append({'path':path,'status':state})
    lock_gate=gate(not any(x['status']=='unknown' for x in lock_rows),any(x['status']=='changed' for x in lock_rows))
    vp=v.get('palette',{});missing_colors=sorted(set(p['palette'])-set(vp))
    distances={k:math.dist(lab(a),lab(vp[k])) for k,a in p['palette'].items() if k in vp}
    dc=list(distances.values());m=sum(dc)/len(dc) if dc else None;mx=max(dc) if dc else None
    colorfails=[k for k,z in distances.items() if z>c['max_color_delta']+1e-12]
    meanfail=m is not None and not missing_colors and m>c['max_mean_color_delta']+1e-12
    pal_gate=gate(not missing_colors,bool(colorfails or meanfail))
    vt=v.get('typography',{});type_rows=[];type_missing=[];type_fail=[];costs=[]
    for r,b in p['typography'].items():
        a=vt.get(r,{})
        for k,x in b.items():
            if k not in a:type_missing.append(r+'.'+k);continue
            y=a[k];z=None;lim=None
            if k=='family':
                bad=x.casefold()!=y.casefold();z=float(bad);lim=float(c['allow_family_change'])
            elif k=='style':
                bad=x!=y;z=float(bad);lim=float(c['allow_style_change'])
            elif k=='size':
                z=abs(y-x)/x;lim=c['max_size_relative']
            else:
                z=abs(y-x);lim=c[{'weight':'max_weight_delta','line_height':'max_line_height_delta','tracking':'max_tracking_delta'}[k]]
            costs.append(min(1,z/max(lim,1e-12)))
            if z>lim+1e-12:type_fail.append(r+'.'+k)
            type_rows.append({'token':r+'.'+k,'distance':round(z,6),'limit':lim})
    type_gate=gate(not type_missing,bool(type_fail))
    vg=v.get('geometry',{});gmissing=sorted(set(p['geometry'])-set(vg));gfails=[];gmetrics={};gcost=[]
    for k,x in p['geometry'].items():
        if k not in vg:continue
        if k=='motifs':
            a,b=set(x),set(vg[k]);sim=len(a&b)/len(a|b) if a|b else 1.0
            gmetrics['motif_jaccard']=round(sim,6);gcost.append(1-sim)
            if sim<c['min_motif_similarity']-1e-12:gfails.append(k)
        else:
            z=abs(vg[k]-x);lim=c['max_radius_delta' if k=='radius' else 'max_stroke_delta']
            gmetrics[k+'_delta']=round(z,6);gcost.append(min(1,z/max(lim,1e-12)))
            if z>lim+1e-12:gfails.append(k)
    geo_gate=gate(not gmissing,bool(gfails))
    gates={'identity_id':identity,'locked_tokens':lock_gate,'palette':pal_gate,'typography':type_gate,'geometry':geo_gate}
    status='consistent_candidate' if all(x is True for x in gates.values()) else ('review_required' if any(x is False for x in gates.values()) else 'abstain_missing_evidence')
    comps=[]
    if m is not None:comps.append(1-min(1,m/max(c['max_mean_color_delta'],1e-12)))
    if costs:comps.append(1-sum(costs)/len(costs))
    if gcost:comps.append(1-sum(gcost)/len(gcost))
    score=round(sum(comps)/len(comps),6) if comps else None
    return {'id':v['id'],'variant_sha256':digest(v),'source_sha256':v.get('source_sha256'),'gates':gates,'status':status,'score_contextual':score,
      'diagnostics':{'locks':lock_rows,'color_delta_oklab':{k:round(z,6) for k,z in distances.items()},'mean_color_delta':round(m,6) if m is not None else None,'max_color_delta':round(mx,6) if mx is not None else None,
       'palette_missing':missing_colors,'palette_fails':colorfails,'mean_color_gate_failed':meanfail,'palette_extra':sorted(set(vp)-set(p['palette'])),
       'typography_measured':type_rows,'typography_missing':type_missing,'typography_fails':type_fail,'geometry_measured':gmetrics,'geometry_missing':gmissing,'geometry_fails':gfails,
       'source_declaration_only':True,'rendering_not_observed':True}}
def run(entrada):
    d=obj(obj(entrada,'entrada').get('dados'),'dados')
    op=d.get('operation','profile')
    if op not in ('profile','compare','propose_revision'):raise ValueError('operation invalida')
    p=profile(d.get('profile'));h=digest(p)
    limits=['Perfil declarado e hash canonico nao atestam autoria, autenticidade ou direito de marca.','Comparacao numerica de papeis e atributos; sem imagem observada/juizo estetico/identificacao de obra ou personagem.','Revisoes sao candidatas sem gravacao, aprovacao ou promocao.']
    if op=='profile':
        if 'profile_sha256' in d and sha(d['profile_sha256'],'profile_sha256')!=h:raise ValueError('hash do perfil diverge')
        return {'resultado':{'schema':SCHEMA,'operation':op,'profile':p,'profile_sha256':h,'source_sha256':p['source_sha256'],'status':'profile_candidate','limits':limits},'etapas':['validar_perfil','normalizar','hash_canonico']}
    if sha(d.get('profile_sha256'),'profile_sha256')!=h:raise ValueError('hash do perfil diverge')
    c=context(d.get('context',{}))
    if op=='compare':
        vs=d.get('variants')
        if not isinstance(vs,list) or not 1<=len(vs)<=24:raise ValueError('variants requer 1..24 itens')
        vs=list(map(variant,vs))
        if len({v['id'] for v in vs})!=len(vs):raise ValueError('id de variante repetido')
        rr=[compare(p,v,c) for v in vs]
        rr.sort(key=lambda x:({'consistent_candidate':0,'review_required':1,'abstain_missing_evidence':2}[x['status']],-(x['score_contextual'] or 0),x['id']))
        ok=[x['id'] for x in rr if x['status']=='consistent_candidate']
        return {'resultado':{'schema':SCHEMA,'operation':op,'profile_sha256':h,'identity_id':p['identity_id'],'revision':p['revision'],'context':c,'selected':ok[0] if ok else None,'abstain':not ok,'ranking':[x['id'] for x in rr],'variants':rr,'limits':limits},'etapas':['validar_hash_perfil','locks','delta_oklab','tipografia','geometria','comparar']}
    v=variant(d.get('variant'));r=compare(p,v,c)
    new=None
    # Explicitly require complete profile-shaped data; compare may review non-locked shifts but cannot override locks.
    if r['gates']['identity_id'] is True and r['gates']['locked_tokens'] is True and 'source_sha256' in v and all(k in v for k in ('palette','typography','geometry')):
        if not r['diagnostics']['palette_missing'] and not r['diagnostics']['typography_missing'] and not r['diagnostics']['geometry_missing']:
            new=profile({'schema':SCHEMA,'identity_id':p['identity_id'],'revision':p['revision']+1,'parent_sha256':h,'source_sha256':v['source_sha256'],'palette':v['palette'],'typography':v['typography'],'geometry':v['geometry'],'locked_tokens':p['locked_tokens']})
    return {'resultado':{'schema':SCHEMA,'operation':op,'profile_sha256':h,'proposed_profile':new,'proposed_profile_sha256':digest(new) if new else None,'comparison':r,'status':'candidate_review_required' if new else 'abstain_no_revision','promoted':False,'limits':limits},'etapas':['validar_hash_perfil','comparar_variante','preservar_locks','propor_revisao_sem_promocao']}
def executar(entrada,parametros=None):
    try:return run(entrada)
    except (ValueError,TypeError,KeyError,OverflowError) as e:return {'erro':str(e)}

