"""Artistic projective guide, independent of physical camera/navigation/rendering."""
import math
EPS=1e-7
AXES=('x','y','z')
def _r(v):return round(float(v),6)
def _num(v,a,b,n):
    if type(v) not in (int,float) or not math.isfinite(v) or not a<=v<=b:raise ValueError(n+' fora do limite')
    return float(v)
def _vec(v,n,a,b,name):
    if not isinstance(v,(list,tuple)) or len(v)!=n:raise ValueError(name+' requer '+str(n)+' coordenadas')
    return tuple(_num(x,a,b,name) for x in v)
def _det(a,b,c):
    return a[0]*(b[1]*c[2]-b[2]*c[1])-b[0]*(a[1]*c[2]-a[2]*c[1])+c[0]*(a[1]*b[2]-a[2]*b[1])
def _clip(a,b):
    # Liang-Barsky clipping to the normalized canvas.
    ax,ay=a;bx,by=b;dx=bx-ax;dy=by-ay;t0=0.;t1=1.
    for p,q in ((-dx,ax),(dx,1-ax),(-dy,ay),(dy,1-ay)):
        if abs(p)<1e-14:
            if q < 0:return None
        else:
            t=q/p
            if p<0:
                if t>t1:return None
                t0=max(t0,t)
            else:
                if t<t0:return None
                t1=min(t1,t)
    clip=lambda v:max(0.,min(1.,v))
    s=[[_r(clip(ax+t0*dx)),_r(clip(ay+t0*dy))],[_r(clip(ax+t1*dx)),_r(clip(ay+t1*dy))]]
    if s[0]==s[1]:return None
    return s
def _interpolate(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def _hclip(a,b):
    # Clip at positive homogeneous w; negative/near-zero is not drawable.
    if a[2]<=EPS and b[2]<=EPS:return None
    if a[2]<=EPS:a=_interpolate(a,b,(EPS-a[2])/(b[2]-a[2]))
    if b[2]<=EPS:b=_interpolate(b,a,(EPS-b[2])/(a[2]-b[2]))
    u=(a[0]/max(EPS,a[2]),a[1]/max(EPS,a[2]));v=(b[0]/max(EPS,b[2]),b[1]/max(EPS,b[2]))
    return _clip(u,v)
def _generate(d):
    mode=d.get('modo',2)
    if isinstance(mode,str):mode={'um_ponto':1,'dois_pontos':2,'tres_pontos':3,'1':1,'2':2,'3':3}.get(mode)
    if type(mode) is not int or mode not in (1,2,3):raise ValueError('modo deve ser 1, 2 ou 3')
    hy=_num(d.get('horizonte',.42),.02,.98,'horizonte')
    origin=_vec(d.get('origem',[.5,.72]),2,.02,.98,'origem')
    if abs(origin[1]-hy)<.025:raise ValueError('origem quase sobre o horizonte: projeção degenerada')
    level=d.get('grade_n',5)
    if type(level) is not int or not 2<=level<=12:raise ValueError('grade_n requer inteiro 2–12')
    extent=_num(d.get('extensao',4),.5,12,'extensao')
    scale=_num(d.get('escala',.16),.03,.8,'escala')
    overrides=d.get('pontos_fuga',{})
    if not isinstance(overrides,dict) or any(k not in AXES for k in overrides):raise ValueError('pontos_fuga deve conter eixos x,y,z')
    finite={'z'} if mode==1 else {'x','z'} if mode==2 else set(AXES)
    if any(k not in finite for k in overrides):raise ValueError('ponto de fuga finito incompatível com modo')
    van={'x':(-.45,hy),'z':(.5,hy) if mode==1 else (1.45,hy),'y':(.5,-1.1)}
    for k,v in overrides.items():van[k]=_vec(v,2,-5,6,'ponto_fuga '+k)
    for key in ('x','z'):
        if key in finite and abs(van[key][1]-hy)>1e-9:raise ValueError('pontos de fuga do plano x/z devem pertencer ao horizonte')
    if mode>=2 and abs(van['x'][0]-van['z'][0])<.05:raise ValueError('pontos de fuga x/z quase coincidentes')
    if mode==3 and abs(van['y'][1]-hy)<.05:raise ValueError('terceiro ponto de fuga quase sobre o horizonte')
    # Matrix columns A in projective 3D drawing coordinates.
    O=(origin[0],origin[1],1.)
    col={}
    for k in AXES:
        if k in finite:col[k]=(scale*van[k][0],scale*van[k][1],scale)
        else:col[k]=(scale,0.,0.) if k=='x' else (0.,-scale,0.)
    a,b,c=(col[k] for k in AXES);det=_det(a,b,c)
    normalized=abs(det)/(scale**3)
    if normalized<.005:raise ValueError('matriz projetiva degenerada')
    neg=tuple(-x for x in O)
    center=(_det(neg,b,c)/det,_det(a,neg,c)/det,_det(a,b,neg)/det)
    def hproj(p):return tuple(O[j]+sum(col[k][j]*v for k,v in zip(AXES,p)) for j in range(3))
    def point(p):
        q=hproj(p)
        if abs(q[2])<=EPS:return {'estado':'plano_projetivo','xy':None}
        if q[2]<0:return {'estado':'atras_do_plano','xy':None}
        u,v=q[0]/q[2],q[1]/q[2];vis=0<=u<=1 and 0<=v<=1
        return {'estado':'visivel' if vis else 'fora_da_tela','xy':[_r(u),_r(v)]}
    def line(p,q):return _hclip(hproj(p),hproj(q))
    guide=[{'tipo':'horizonte','segmento':[[0,_r(hy)],[1,_r(hy)]]}]
    # Floor grid x/z at y = 0, generated in world/art coordinate units.
    for i in range(level+1):
        s=i*extent/level
        for axis,p,q in (('x',(0,0,s),(extent,0,s)),('z',(s,0,0),(s,0,extent))):
            seg=line(p,q)
            if seg:guide.append({'tipo':'grade_plano','eixo':axis,'posicao':_r(s),'segmento':seg})
    # Three axis guides from origin, independent of grid, clipped to viewport.
    for i,k in enumerate(AXES):
        q=[0.,0.,0.];q[i]=extent
        s=line((0,0,0),q)
        if s:guide.append({'tipo':'eixo','eixo':k,'segmento':s})
    # Artist-defined finite bounds and identifiers.
    rawpoints=d.get('pontos',[]);rawseg=d.get('segmentos',[]);rawboxes=d.get('caixas',[])
    if not isinstance(rawpoints,list) or len(rawpoints)>64 or not isinstance(rawseg,list) or len(rawseg)>128 or not isinstance(rawboxes,list) or len(rawboxes)>8:raise ValueError('limites: 64 pontos, 128 segmentos, 8 caixas')
    def ident(v):
        if not isinstance(v,str) or not 1<=len(v)<=40 or not all(ch.isalnum() or ch in '_.-' for ch in v):raise ValueError('id deve ser texto alfanumerico curto')
        return v
    pdata={}
    for e in rawpoints:
        if not isinstance(e,dict):raise ValueError('ponto deve ser objeto id/xyz')
        k=ident(e.get('id'))
        if k in pdata:raise ValueError('id de ponto duplicado')
        pdata[k]=_vec(e.get('xyz'),3,-12,12,'xyz')
    results=[{'id':k,**point(p)} for k,p in pdata.items()]
    segments=[]
    for s in rawseg:
        if not isinstance(s,(list,tuple)) or len(s)!=2 or any(not isinstance(k,str) or k not in pdata for k in s) or s[0]==s[1]:raise ValueError('segmento requer dois ids distintos existentes')
        v=line(pdata[s[0]],pdata[s[1]])
        segments.append({'de':s[0],'para':s[1],'estado':'recortado_visivel' if v else 'nao_visivel','segmento':v})
    boxout=[];bids=set()
    # Single convex box edge visibility determined by which face halfspaces contain camera center.
    for e in rawboxes:
        if not isinstance(e,dict):raise ValueError('caixa deve ser objeto')
        k=ident(e.get('id'))
        if k in bids:raise ValueError('id de caixa duplicado')
        bids.add(k)
        lo=_vec(e.get('min'),3,-12,12,'min');hi=_vec(e.get('max'),3,-12,12,'max')
        if any(y-x<.001 for x,y in zip(lo,hi)):raise ValueError('dimensoes de caixa degeneradas')
        vertices=[tuple(hi[i] if bits&(1<<i) else lo[i] for i in range(3))for bits in range(8)]
        faces=[]
        for i,axis in enumerate(AXES):
            # Perspective eye is the center of null space; faces are visible by its side of the plane.
            if center[i]<lo[i]-EPS:faces.append(axis+'-')
            if center[i]>hi[i]+EPS:faces.append(axis+'+')
        edges=[]
        for bits in range(8):
            for i,axis in enumerate(AXES):
                if bits&(1<<i):continue
                j=bits|(1<<i)
                incident=[other+('+' if bits&(1<<axis_i) else '-') for axis_i,other in enumerate(AXES) if axis_i!=i]
                facevis=any(f in faces for f in incident)
                seg=line(vertices[bits],vertices[j])
                edges.append({'vertices':[bits,j],'eixo':axis,'aparencia':'continua' if facevis else 'oculta_tracejada','segmento':seg})
        boxout.append({'id':k,'vertices':[{'vertice':i,**point(v)}for i,v in enumerate(vertices)],'arestas':edges,'faces_visiveis':faces,'camera_na_caixa':all(lo[i]<=center[i]<=hi[i] for i in range(3))})
    vps={}
    for k in AXES:
        if k in finite:
            u,v=van[k];vps[k]={'tipo':'finito','xy':[_r(u),_r(v)],'dentro_da_tela':0<=u<=1 and 0<=v<=1}
        else:vps[k]={'tipo':'infinito','direcao':[1,0] if k=='x' else [0,-1]}
    warnings=[]
    if any(b['camera_na_caixa'] for b in boxout):warnings.append('Centro projetivo dentro de caixa; arestas externas não representam visão convencional.')
    if det==0:raise ValueError('matriz singular')
    if normalized<.08:warnings.append('Projeção perto de degeneração; testar posicionamento dos pontos de fuga.')
    return {'modo':mode,'horizonte':_r(hy),'origem':list(map(_r,origin)),'pontos_fuga':vps,'guias':guide,'pontos_projetados':results,'segmentos_projetados':segments,'caixas_projetadas':boxout,
      'diagnostico':{'determinante_normalizado':_r(normalized),'centro_projetivo':list(map(_r,center)),'avisos':warnings,'escopo':'guia projetiva de ilustração; pontos de fuga não calibram lente, ângulos 3D, distância física, câmera real ou navegação; oclusão somente de arestas de cada caixa convexa, sem interoclusão'},'coordenadas':'segmentos recortados em [0,1]; xy de pontos fora de tela pode extrapolar; x cresce direita, y cresce baixo'}
def executar(entrada,parametros=None):
    try:
        d=entrada.get('dados') if isinstance(entrada,dict) else None
        if not isinstance(d,dict) or not d:raise ValueError('dados requer objeto não vazio')
        return {'resultado':_generate(d),'etapas':['validacao','matriz_projetiva','pontos_fuga_e_horizonte','grade_e_eixos','projecao_e_recorte','visibilidade_caixas','diagnostico']}
    except (ValueError,TypeError,OverflowError) as e:return {'erro':str(e)}
