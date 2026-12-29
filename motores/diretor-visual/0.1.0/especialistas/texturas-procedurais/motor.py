"""Original procedural textures on a mathematical unit torus; no I/O."""
import math,random,statistics,hashlib
TAU=2*math.pi
def rnd(v):return round(float(v),6)
def _int(v,a,b,name):
    if type(v) is not int or not a<=v<=b:raise ValueError(name+' fora do limite')
    return v
def _num(v,a,b,name):
    if type(v) not in (int,float) or not math.isfinite(v) or not a<=v<=b:raise ValueError(name+' fora do limite')
    return float(v)
def _color(v):
    if isinstance(v,str) and len(v)==7 and v[0]=='#':
        try:return tuple(int(v[i:i+2],16) for i in (1,3,5))
        except ValueError:pass
    if isinstance(v,list) and len(v)==3 and all(type(a) is int and 0<=a<=255 for a in v):return tuple(v)
    raise ValueError('cor deve ser RGB ou #RRGGBB')
def _smooth(t):return t*t*t*(t*(t*6-15)+10)
def _lerp(a,b,t):return a+(b-a)*t
def _noise(lattice,n,u,v):
    x=(u%1)*n;y=(v%1)*n;i=int(x);j=int(y);sx=_smooth(x-i);sy=_smooth(y-j)
    return _lerp(_lerp(lattice[j%n][i%n],lattice[j%n][(i+1)%n],sx),_lerp(lattice[(j+1)%n][i%n],lattice[(j+1)%n][(i+1)%n],sx),sy)
def _color_interp(p,v):
    t=max(0,min(1,v))*(len(p)-1);i=min(len(p)-2,int(t));f=t-i
    # interpolate in linear light, encode sRGB
    def dec(a):
        x=a/255;return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    def enc(z):
        x=12.92*z if z<=.0031308 else 1.055*z**(1/2.4)-.055
        return max(0,min(255,round(x*255)))
    return '#'+''.join('%02X'%enc(_lerp(dec(a),dec(b),f)) for a,b in zip(p[i],p[i+1]))
def _generate(d):
    w=_int(d.get('largura',16),16,64,'largura');h=_int(d.get('altura',16),16,64,'altura')
    seed=_int(d.get('semente',0),0,2147483647,'semente')
    mode=d.get('modo','pedra')
    if mode not in ('pedra','marmore','madeira','tecido','ondas','granulado'): raise ValueError('modo desconhecido')
    scale=_int(d.get('escala',4),1,12,'escala');octaves=_int(d.get('oitavas',3),1,4,'oitavas')
    persistence=_num(d.get('persistencia',.5),.1,.9,'persistencia')
    strength=_num(d.get('intensidade',1),0,3,'intensidade')
    include=d.get('normais',False)
    if type(include) is not bool: raise ValueError('normais deve ser booleano')
    pal=d.get('paleta',['#1A243A','#476D77','#E3B282'])
    if not isinstance(pal,list) or not 2<=len(pal)<=8:raise ValueError('paleta requer 2 a 8 cores')
    colors=[_color(c) for c in pal]
    r=random.Random(seed);lats=[];weights=[]
    for k in range(octaves):
        n=scale*2**k;lat=[[r.random() for i in range(n)]for j in range(n)];lats.append((lat,n));weights.append(persistence**k)
    weight_sum=sum(weights);phase=r.random()*TAU;phase2=r.random()*TAU
    def surface(u,v):
        u%=1;v%=1
        f=sum(_noise(lat,n,u,v)*q for (lat,n),q in zip(lats,weights))/weight_sum
        if mode=='pedra':a=f
        elif mode=='granulado':a=.35*f+.65*_noise(lats[-1][0],lats[-1][1],u,v)
        elif mode=='marmore':a=.5+.5*math.sin(TAU*(scale*u+scale*v)+strength*TAU*(f-.5)+phase)
        elif mode=='madeira':a=.5+.5*math.sin(TAU*scale*u+strength*math.sin(TAU*v+phase)+strength*TAU*(f-.5))
        elif mode=='ondas':a=.5+.25*math.sin(TAU*scale*u+phase)+.25*math.sin(TAU*scale*v+phase2)
        else:a=.5+.32*math.sin(TAU*scale*u+phase)*math.sin(TAU*scale*v+phase2)+.18*(2*f-1)
        return max(0,min(1,.5+(a-.5)*strength)) if mode in ('pedra','granulado','ondas','tecido') else max(0,min(1,a))
    height=[[surface(x/w,y/h) for x in range(w)] for y in range(h)]
    vals=[v for row in height for v in row];pix=[[_color_interp(colors,v) for v in row]for row in height]
    dx=[abs(height[y][(x+1)%w]-height[y][x]) for y in range(h) for x in range(w)]
    dy=[abs(height[(y+1)%h][x]-height[y][x]) for y in range(h) for x in range(w)]
    seamx=statistics.fmean(abs(row[0]-row[-1]) for row in height)
    seamy=statistics.fmean(abs(height[0][x]-height[-1][x]) for x in range(w))
    # verify actual analytic periodicity at the domain boundary and interior translated sample coordinates.
    errors=[]
    for j in range(17):
        z=j/16
        errors.extend((abs(surface(0,z)-surface(1,z)),abs(surface(z,0)-surface(z,1)),abs(surface(.125,z)-surface(1.125,z)),abs(surface(z,.25)-surface(z,1.25))))
    m=max(errors)
    if m>1e-9:raise ValueError('falha na verificacao periodica')
    result={'largura':w,'altura':h,'modo':mode,'semente':seed,'paleta':['#'+''.join('%02X'%c for c in row) for row in colors],
        'grade':pix,'altura_visual':[[rnd(v)for v in row]for row in height],
        'estatisticas':{'minimo':rnd(min(vals)),'maximo':rnd(max(vals)),'media':rnd(statistics.fmean(vals)),'desvio':rnd(statistics.pstdev(vals)),'cores_distintas':len({v for row in pix for v in row})},
        'periodicidade':{'periodica':True,'erro_borda_continua':rnd(m),'provas_analiticas':len(errors),'salto_raster_x':rnd(seamx),'salto_raster_y':rnd(seamy),'passo_medio_x':rnd(statistics.fmean(dx)),'passo_medio_y':rnd(statistics.fmean(dy)),'observacao':'mesmos valores em coordenadas equivalentes do toro; bordas raster sao vizinhos, nao pixels duplicados; avaliar saltos raster no contexto'},
        'sha256_grade':hashlib.sha256(''.join(v for row in pix for v in row).encode('ascii')).hexdigest(),
        'escopo':'textura original sintetica periodica; altura e normais sao mapas artisticos, nao medidas fisicas'}
    if include:
        normal=[]
        for y in range(h):
            row=[]
            for x in range(w):
                gx=(height[y][(x+1)%w]-height[y][(x-1)%w])*strength
                gy=(height[(y+1)%h][x]-height[(y-1)%h][x])*strength
                norm=math.sqrt(gx*gx+gy*gy+1);a=(-gx/norm,-gy/norm,1/norm)
                row.append([round((z*.5+.5)*255) for z in a])
            normal.append(row)
        result['normais_rgb']=normal
    return result
def executar(entrada,parametros=None):
    try:
        d=entrada.get('dados') if isinstance(entrada,dict) else None
        if not isinstance(d,dict):raise ValueError('dados deve ser objeto')
        return {'resultado':_generate(d),'etapas':['validacao','ruido_periodico_multiescala','superficie_procedural','cor_linear_srgb','normais_opcionais','verificacao_periodica','estatisticas']}
    except (TypeError,ValueError,OverflowError) as e:return {'erro':str(e)}

