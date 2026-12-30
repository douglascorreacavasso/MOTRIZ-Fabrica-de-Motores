"""DESENHO ESTRUTURADO. Motor vetorial geométrico, stdlib; não acessa arquivos/rede.
Unidade de coordenadas px; curvas cúbicas nativas. Guia estilizado, não modelo anatômico.
"""
import math, re, hashlib, json
from xml.sax.saxutils import escape
HEX=re.compile(r"#[0-9a-fA-F]{6}\Z")
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,39}\Z")
TIPOS={"linha","polilinha","bezier","contorno","elipse","retangulo"}
GUIAS={"nenhum","tercos","simetria","radial","proporcao"}
KAPPA=4*(math.sqrt(2)-1)/3
def num(x,a,b,n):
    if type(x) not in (int,float) or not math.isfinite(x) or not a<=x<=b:raise ValueError(n+" fora do limite")
    return float(x)
def integer(x,a,b,n):
    if type(x) is not int or not a<=x<=b:raise ValueError(n+" deve ser inteiro no limite")
    return x
def pair(x,limit,n):
    if isinstance(x,dict) and set(x)=={"x","y"}: x=[x["x"],x["y"]]
    if not isinstance(x,(list,tuple)) or len(x)!=2:raise ValueError(n+" deve conter [x,y]")
    return (num(x[0],-limit,limit,n+".x"),num(x[1],-limit,limit,n+".y"))
def cor(c,none=False):
    if none and c=="none":return c
    if not isinstance(c,str) or not HEX.fullmatch(c):raise ValueError("cor deve ser #RRGGBB")
    return c.upper()
def fmt(x):
    s=("%.6f"%x).rstrip("0").rstrip(".")
    return "0" if s in ("","-0") else s
def xy(p):return fmt(p[0])+" "+fmt(p[1])
def add(a,b):return(a[0]+b[0],a[1]+b[1])
def mul(a,s):return(a[0]*s,a[1]*s)
def mid(a,b):return mul(add(a,b),.5)
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def transform(pts,t,limit):
    if not isinstance(t,dict) or set(t)-{"escala","rotacao","translacao","pivo"}:raise ValueError("transformacao inválida")
    s=t.get("escala",1)
    if isinstance(s,(tuple,list)):
        if len(s)!=2:raise ValueError("escala deve ter dois componentes")
        sx,sy=(num(v,.05,10,"escala") for v in s)
    else:sx=sy=num(s,.05,10,"escala")
    theta=math.radians(num(t.get("rotacao",0),-360,360,"rotacao"))
    c,sn=math.cos(theta),math.sin(theta); tx,ty=pair(t.get("translacao",[0,0]),limit,"translacao")
    default=[(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in (0,1)]
    px,py=pair(t.get("pivo",default),limit,"pivo")
    def f(p):
        x=(p[0]-px)*sx;y=(p[1]-py)*sy
        return(px+c*x-sn*y+tx,py+sn*x+c*y+ty)
    return f
def bezier(seg,t):
    a,b,c,d=seg;u=1-t
    return tuple(u**3*a[i]+3*u*u*t*b[i]+3*u*t*t*c[i]+t**3*d[i] for i in (0,1))
def coefficients(a,b,c,d):return [a,3*(b-a),3*(c-2*b+a),d-3*c+3*b-a]
def roots(a,b,c):
    if abs(a)<1e-10:return [] if abs(b)<1e-10 else [-c/b]
    disc=b*b-4*a*c
    if disc<0:return []
    z=math.sqrt(disc)
    return [(-b-z)/(2*a),(-b+z)/(2*a)]
def extrema(seg):
    out=[seg[0],seg[-1]]
    for i in (0,1):
        co=coefficients(*(p[i] for p in seg))
        out.extend(bezier(seg,t) for t in roots(3*co[3],2*co[2],co[1]) if 0<t<1)
    return out
def cubic_len(seg,tol=.025,depth=0):
    a,b,c,d=seg;ch=dist(a,d);poly=dist(a,b)+dist(b,c)+dist(c,d)
    if poly-ch<=tol or depth>=11:return ((poly+ch)*.5,(poly-ch)*.5)
    ab=mid(a,b);bc=mid(b,c);cd=mid(c,d);abc=mid(ab,bc);bcd=mid(bc,cd);q=mid(abc,bcd)
    x,e=cubic_len((a,ab,abc,q),tol/2,depth+1);y,f=cubic_len((q,bcd,cd,d),tol/2,depth+1)
    return x+y,e+f
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def cubic_area(seg):
    # Green's theorem, exact integral in polynomial arithmetic (up to float rounding).
    x=coefficients(*(p[0] for p in seg));y=coefficients(*(p[1] for p in seg))
    z=0.
    for i in range(4):
        for j in range(1,4):z+=(x[i]*j*y[j]-y[i]*j*x[j])/(i+j)
    return z/2
def initial_shape(tipo,pts):
    if tipo in ("linha","polilinha","contorno"):
        if tipo=="linha" and len(pts)!=2 or tipo=="polilinha" and len(pts)<2 or tipo=="contorno" and len(pts)<3:raise ValueError("quantidade de pontos incompatível com tipo")
        return [("L",(a,b)) for a,b in zip(pts,pts[1:])], tipo=="contorno", pts
    if tipo=="bezier":
        if len(pts)<4 or (len(pts)-1)%3:raise ValueError("Bézier cúbica exige 4+3n pontos")
        return [("C",tuple(pts[i:i+4])) for i in range(0,len(pts)-1,3)], False,pts
    if len(pts)!=2:raise ValueError("retangulo/elipse exigem dois cantos opostos")
    x1,y1=pts[0];x2,y2=pts[1];x,u=sorted((x1,x2));y,v=sorted((y1,y2))
    if u-x<.01 or v-y<.01:raise ValueError("forma degenerada")
    if tipo=="retangulo":
        p=[(x,y),(u,y),(u,v),(x,v)];return [("L",(a,b)) for a,b in zip(p,p[1:])],True,p
    cx,cy=(x+u)/2,(y+v)/2;rx,ry=(u-x)/2,(v-y)/2
    ex,ey=rx*KAPPA,ry*KAPPA
    p=[(cx+rx,cy),(cx+rx,cy+ey),(cx+ex,cy+ry),(cx,cy+ry),
       (cx-ex,cy+ry),(cx-rx,cy+ey),(cx-rx,cy),
       (cx-rx,cy-ey),(cx-ex,cy-ry),(cx,cy-ry),
       (cx+ex,cy-ry),(cx+rx,cy-ey),(cx+rx,cy)]
    return [("C",tuple(p[i:i+4])) for i in range(0,12,3)],True,p
def calc_trace(t,w,h,i):
    if not isinstance(t,dict) or set(t)-{"id","tipo","pontos","transformacao","cor","espessura","preenchimento","fechado","opacidade","regra_preenchimento"}:raise ValueError("traço inválido ou campo desconhecido")
    tipo=t.get("tipo")
    if not isinstance(tipo,str) or tipo not in TIPOS:raise ValueError("tipo de traço desconhecido")
    id=t.get("id","traco-"+str(i+1))
    if not isinstance(id,str) or not ID.fullmatch(id) or id in ("guias-proporcao","tracos-desenho"):raise ValueError("id de traço inválido")
    limit=max(w,h)*4
    raw=t.get("pontos")
    if not isinstance(raw,list) or not 2<=len(raw)<=64:raise ValueError("traço exige 2 a 64 pontos")
    pts=[pair(p,limit,"ponto") for p in raw]
    stroke=cor(t.get("cor","#F5EEDD"),True);fill=cor(t.get("preenchimento","none"),True)
    width=num(t.get("espessura",2),.1,64,"espessura")
    alpha=num(t.get("opacidade",1),0,1,"opacidade")
    rule=t.get("regra_preenchimento","nonzero")
    if rule not in ("nonzero","evenodd"):raise ValueError("regra preenchimento inválida")
    segs,closed,control=initial_shape(tipo,pts)
    fech=t.get("fechado",closed)
    if type(fech) is not bool or (closed and not fech) or (tipo=="linha" and fech):raise ValueError("fechado incompatível com forma")
    if fill!="none" and not fech:raise ValueError("preenchimento exige caminho fechado")
    if stroke=="none" and fill=="none":raise ValueError("traço invisível")
    f=transform(control,t.get("transformacao",{}),limit)
    segs=[(k,tuple(f(p) for p in ps)) for k,ps in segs]
    p0=segs[0][1][0];last=segs[-1][1][-1];expr=["M "+xy(p0)]
    bounds=[p0];length=err=area=0
    for k,p in segs:
        if k=="L":
            expr.append("L "+xy(p[-1]));bounds.append(p[-1]);length+=dist(*p);area+=cross(*p)/2
        else:
            expr.append("C "+" ".join(xy(z) for z in p[1:]));bounds.extend(extrema(p));l,e=cubic_len(p);length+=l;err+=e;area+=cubic_area(p)
    if fech:
        expr.append("Z");length+=dist(p0,last);area+=cross(last,p0)/2
    if length<.0001:raise ValueError("traço degenerado")
    box=[min(p[0] for p in bounds),min(p[1] for p in bounds),max(p[0] for p in bounds),max(p[1] for p in bounds)]
    if stroke!="none":
        half=width/2;ink=[box[0]-half,box[1]-half,box[2]+half,box[3]+half]
    else:ink=box.copy()
    if ink[0]<-1e-6 or ink[1]<-1e-6 or ink[2]>w+1e-6 or ink[3]>h+1e-6:raise ValueError("traço ultrapassa prancheta após transformação/espessura")
    d=" ".join(expr)
    svg=f'<path id="{id}" data-tipo="{tipo}" d="{d}" stroke="{stroke}" stroke-width="{fmt(width)}" stroke-linejoin="round" stroke-linecap="round" fill="{fill}" fill-rule="{rule}" opacity="{fmt(alpha)}"/>'
    return {"id":id,"tipo":tipo,"fechado":fech,"caminho_svg":d,"segmentos":[{"tipo":"linha" if k=="L" else "bezier_cubica","pontos":[list(p) for p in z]} for k,z in segs]+([{"tipo":"fechamento","pontos":[list(last),list(p0)]}] if fech and dist(last,p0)>1e-9 else []),"limites_geometricos":[round(v,6) for v in box],"limites_tinta_conservadores":[round(v,6) for v in ink],
     "comprimento_estimado":round(length,6),"limite_erro_comprimento":round(err,6),"area_algebrica":round(area,6) if fech else None,
     "area_algebrica_abs":round(abs(area),6) if fech else None,"cor":stroke,"preenchimento":fill,"espessura":width,"opacidade":alpha},svg
def guias(modo,w,h,n):
    line=lambda x,y,X,Y:{"tipo":"linha","pontos":[[x,y],[X,Y]]}
    if modo=="tercos":return [line(w*t,0,w*t,h) for t in (1/3,2/3)]+[line(0,h*t,w,h*t) for t in (1/3,2/3)]
    if modo=="simetria":return [line(w/2,0,w/2,h),line(0,h/2,w,h/2)]
    if modo=="proporcao":return [line(0,h*i/n,w,h*i/n) for i in range(1,n)]+[line(w/2,0,w/2,h)]
    if modo=="radial":
        r=min(w,h)*.4;cx=w/2;cy=h/2
        return [{"tipo":"circulo","centro":[cx,cy],"raio":r*t} for t in (.25,.5,.75,1)]+[line(cx,cy,cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n)) for i in range(n)]
    return []
def guide_svg(g):
    attr='stroke="#8296B8" stroke-width="1" stroke-opacity=".55" stroke-dasharray="5 5" fill="none"'
    if g["tipo"]=="linha":
        a,b=g["pontos"];return f'<line x1="{fmt(a[0])}" y1="{fmt(a[1])}" x2="{fmt(b[0])}" y2="{fmt(b[1])}" {attr}/>'
    cx,cy=g["centro"];return f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(g["raio"])}" {attr}/>'
def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("entrada deve conter objeto dados")
        d=entrada["dados"]
        if set(d)-{"largura","altura","tracos","guia","divisoes","incluir_guias","fundo"}:raise ValueError("campo desconhecido")
        w=integer(d.get("largura",640),32,2048,"largura");h=integer(d.get("altura",480),32,2048,"altura")
        modo=d.get("guia","nenhum")
        if not isinstance(modo,str) or modo not in GUIAS:raise ValueError("guia inválido")
        n=integer(d.get("divisoes",8),2,16,"divisoes")
        incl=d.get("incluir_guias",False)
        if type(incl) is not bool:raise ValueError("incluir_guias deve ser booleano")
        bg=cor(d.get("fundo","none"),True)
        ts=d.get("tracos")
        if not isinstance(ts,list) or not 1<=len(ts)<=48:raise ValueError("informe entre 1 e 48 traços")
        count=sum(len(t["pontos"]) if isinstance(t,dict) and isinstance(t.get("pontos"),list) else 0 for t in ts)
        if count>1000:raise ValueError("teto global de 1000 pontos")
        traces=[];svgs=[];ids=set()
        for i,t in enumerate(ts):
            r,s=calc_trace(t,w,h,i)
            if r["id"] in ids:raise ValueError("id de traço repetido")
            ids.add(r["id"]);traces.append(r);svgs.append(s)
        guides=guias(modo,w,h,n)
        # IDs validated, colors restricted, all path values generated numerically.
        prefix=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>Desenho geométrico original MOTRIZ</title>'
        if bg!="none":prefix+=f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bg}"/>'
        if incl and guides:prefix+='<g id="guias-proporcao">'+''.join(guide_svg(g) for g in guides)+'</g>'
        svg=prefix+'<g id="tracos-desenho">'+''.join(svgs)+'</g></svg>'
        if len(svg.encode("utf8"))>180000:raise ValueError("teto SVG excedido")
        box=[min(t["limites_geometricos"][0] for t in traces),min(t["limites_geometricos"][1] for t in traces),max(t["limites_geometricos"][2] for t in traces),max(t["limites_geometricos"][3] for t in traces)]
        return {"resultado":{"schema":"motriz-structured-drawing-v1","largura":w,"altura":h,"tracos":traces,"svg":svg,"sha256_svg":hashlib.sha256(svg.encode("utf8")).hexdigest(),"guia":{"modo":modo,"divisoes":n,"incluido_no_svg":incl,"geometria":guides},
          "metricas":{"tracos":len(traces),"segmentos":sum(len(t["segmentos"]) for t in traces),"pontos_entrada":count,"limites_geometricos":box,"comprimento_total_estimado":round(sum(t["comprimento_estimado"] for t in traces),6)},
          "escopo":"vetor geométrico original; guia estilizado não anatômico; área algébrica (pode cancelar em auto-interseções); elipse representada por quatro cúbicas; limites conservadores para traço; não é reprodução de arte"},
          "etapas":["validacao","geometria","transformacao","medidas","guias","svg"]}
    except (ValueError,TypeError,KeyError,OverflowError) as e:return {"erro":str(e)}

