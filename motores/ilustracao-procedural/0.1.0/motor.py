"""Motor de ilustração SVG original. Biblioteca padrão; sem arquivos/rede.
Formas próprias, deterministicamente parametrizadas; não é modelo generativo de imagens.
"""
from __future__ import annotations
import math, random, re, hashlib
from xml.sax.saxutils import escape

MODOS=("botanica","paisagem","editorial","noturna")
DEFAULT={
 "botanica":["#102139","#293B7F","#8959C8","#E75390","#F5A24B","#FFF0C9"],
 "paisagem":["#142843","#395D7A","#79B6BA","#EFCB91","#EB7963","#F6E8D3"],
 "editorial":["#14172B","#214A80","#14B8B4","#E37E5A","#F1C758","#F5E9E3"],
 "noturna":["#090F2C","#25266D","#603DA8","#F458A5","#44DDE8","#F7DB9C"],
}
HEX=re.compile(r"#[0-9a-fA-F]{6}\Z")
def _int(d,k,default,a,b):
    x=d.get(k,default)
    if type(x) is not int or not a<=x<=b: raise ValueError(f"{k} deve ser inteiro entre {a} e {b}")
    return x
def _mix(a,b,t):
    t=max(0,min(1,t))
    return "#"+"".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02X}" for i in (1,3,5))
def _lum(c):
    x=[int(c[i:i+2],16)/255 for i in (1,3,5)]
    return sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),x))
def _f(v): return ("%.2f"%v).rstrip("0").rstrip(".") or "0"
def _safe_color(c):
    return isinstance(c,str) and bool(HEX.fullmatch(c))
def _palette(d,modo):
    p=d.get("paleta",DEFAULT[modo])
    if not isinstance(p,list) or not 3<=len(p)<=8 or not all(_safe_color(c) for c in p):
        raise ValueError("paleta deve conter 3 a 8 cores HEX #RRGGBB")
    p=list(dict.fromkeys(c.upper() for c in p))
    if len(p)<3:raise ValueError("paleta deve possuir ao menos 3 cores diferentes")
    return p
class Canvas:
    def __init__(self,w,h,p,seed,density):
        self.w,self.h,self.p,self.r,self.d=w,h,p,random.Random(seed),density
        self.defs=[];self.layers=[];self.inner=[];self.n=0
        self.dark=min(p,key=_lum);self.light=max(p,key=_lum)
        self.a=p[1%len(p)];self.b=p[2%len(p)];self.c=p[3%len(p)];self.destaque=p[-1]
    def attrs(self,kw):
        return "".join(' %s="%s"'%(k.replace("_","-"),escape(_f(v) if isinstance(v,(float,int)) else str(v),{'"':'&quot;'})) for k,v in kw.items() if v is not None)
    def shape(self,tag,**kw):
        self.n+=1
        self.inner.append("<"+tag+self.attrs(kw)+"/>")
    def layer(self,name):
        if self.inner: self.layers[-1][1].extend(self.inner);self.inner=[]
        self.layers.append((name,[]))
    def grad(self,id,colors,rad=False,x1=0,y1=0,x2=1,y2=1):
        t="radialGradient" if rad else "linearGradient"
        a={"id":id}
        if not rad:a.update(x1=f"{x1*100}%",y1=f"{y1*100}%",x2=f"{x2*100}%",y2=f"{y2*100}%")
        self.defs.append("<"+t+self.attrs(a)+">"+"".join(f'<stop offset="{100*i/(len(colors)-1):.1f}%" stop-color="{c}"/>' for i,c in enumerate(colors))+"</"+t+">")
        return "url(#"+id+")"
    def rect(self,x,y,w,h,fill,**kw):self.shape("rect",x=x,y=y,width=w,height=h,fill=fill,**kw)
    def circle(self,x,y,r,fill,**kw):self.shape("circle",cx=x,cy=y,r=r,fill=fill,**kw)
    def ellipse(self,x,y,rx,ry,fill,**kw):self.shape("ellipse",cx=x,cy=y,rx=rx,ry=ry,fill=fill,**kw)
    def line(self,x,y,X,Y,stroke,**kw):self.shape("line",x1=x,y1=y,x2=X,y2=Y,stroke=stroke,**kw)
    def poly(self,pts,fill,**kw):self.shape("polygon",points=" ".join(_f(x)+","+_f(y) for x,y in pts),fill=fill,**kw)
    def path(self,d,fill,**kw):self.shape("path",d=d,fill=fill,**kw)
    def background(self,p):
        self.layer("fundo");self.rect(0,0,self.w,self.h,self.grad("bg",p))
    def stars(self,count,top=.6):
        w,h=self.w,self.h
        for i in range(count):
            x=w*(.06+.88*self.r.random());y=h*(.06+(top-.06)*self.r.random())
            r=min(w,h)*(.001+.002*self.r.random())
            self.circle(x,y,r,self.light,opacity=.3+.55*self.r.random())
            if i%11==0:
                self.line(x-2*r,y,x+2*r,y,self.light,stroke_width=.6,opacity=.38)
                self.line(x,y-r*2,x,y+r*2,self.light,stroke_width=.6,opacity=.38)
    def finish(self):
        if self.inner:self.layers[-1][1].extend(self.inner);self.inner=[]
        xml='<svg xmlns="http://www.w3.org/2000/svg" width="'+str(self.w)+'" height="'+str(self.h)+'" viewBox="0 0 '+str(self.w)+' '+str(self.h)+'" role="img"><title>Composição procedural original MOTRIZ</title><defs>'+''.join(self.defs)+'</defs>'
        xml+=''.join('<g data-layer="'+name+'">'+''.join(items)+'</g>' for name,items in self.layers)
        return xml+'</svg>'

def _botanica(q):
    w,h=q.w,q.h;s=min(w,h);cx=w*.5;cy=h*.48
    q.background([_mix(q.dark,"#000000",.25),_mix(q.dark,q.b,.2)])
    q.layer("halo")
    halo=q.grad("halo",[_mix(q.b,q.light,.3),q.dark],True)
    q.circle(cx,cy,s*.438,halo,opacity=.54)
    for radius in (.31,.39,.435):q.circle(cx,cy,s*radius,"none",stroke=q.light,stroke_width=.7,opacity=.19)
    q.stars(10+q.d*5,.89)
    q.layer("petalas")
    for ring,n,rr,width in ((0,11,.355,.105),(1,9,.275,.087),(2,7,.195,.064)):
        g=q.grad("p"+str(ring),[_mix(q.dark,q.a,.3),q.p[(ring+2)%len(q.p)],_mix(q.p[(ring+3)%len(q.p)],q.light,.31)],False,0,1,1,0)
        for i in range(n):
            theta=(2*math.pi*i/n)+ring*.21+q.r.uniform(-.03,.03)
            c,sn=math.cos(theta),math.sin(theta);r=rr*s*q.r.uniform(.93,1.035);pw=s*width
            def point(t,k):return (cx+t*c-k*sn,cy+t*sn+k*c)
            start=point(s*.04,0);k1=point(r*.45,pw);k2=point(r*.85,pw*.84);tip=point(r,0);k3=point(r*.84,-pw*.78);k4=point(r*.45,-pw)
            xy=lambda v:" ".join(_f(z) for z in v)
            path=f"M {xy(start)} C {xy(k1)} {xy(k2)} {xy(tip)} C {xy(k3)} {xy(k4)} {xy(start)} Z"
            q.path(path,g,stroke=_mix(q.light,q.b,.4),stroke_width=.75,opacity=.93)
            for k in (-.48,0,.48):
                end=point(r*.84,pw*k*.11);b1=point(r*.35,pw*k);b2=point(r*.68,pw*k*.68)
                q.path(f"M {xy(start)} C {xy(b1)} {xy(b2)} {xy(end)}","none",stroke=q.light,stroke_width=.65,opacity=.31)
    q.layer("nucleo")
    q.circle(cx,cy,s*.082,q.grad("core",[q.light,q.c,q.dark],True),stroke=q.light,stroke_width=1)
    for j in range(32+q.d*10):
        a=j*2.399963;rr=s*.071*math.sqrt(j/(32+q.d*10));q.circle(cx+rr*math.cos(a),cy+rr*math.sin(a),s*.0045,q.p[j%len(q.p)],opacity=.92)
    return {"x":.5,"y":.48}
def _paisagem(q):
    w,h=q.w,q.h;s=min(w,h);hz=h*.62;mx=w*(.63+q.r.uniform(-.05,.05));my=h*.258
    q.background([_mix(q.dark,q.a,.5),_mix(q.b,q.light,.46),_mix(q.c,q.light,.38)])
    q.layer("sol_e_faixas")
    q.circle(mx,my,s*.138,q.grad("sun",[q.light,q.destaque],True),opacity=.91)
    for j in range(9+q.d):
        y=h*(.08+j*.046);x=w*q.r.uniform(.08,.41);ln=w*q.r.uniform(.08,.30)
        q.line(x,y,x+ln,y,_mix(q.light,q.b,.3),stroke_width=max(1,s*.002),opacity=.28)
    q.layer("profundidade")
    for ring in range(4):
        n=10+ring*4;floor=h*(.60+ring*.068);height=h*(.14+ring*.027)
        pts=[(0,h),(0,floor)]
        for i in range(n+1):
            x=w*i/n;y=floor-height*q.r.uniform(.22,.98)
            if i==0:y=floor
            pts.append((x,y))
        pts.extend([(w,h)])
        color=_mix(q.b,q.dark,.20+ring*.205)
        q.poly(pts,color,opacity=.96)
        if ring<2:q.line(0,floor,w,floor,_mix(color,q.light,.6),stroke_width=.6,opacity=.23)
    q.layer("lago_e_reflexos")
    q.rect(0,h*.753,w,h*.247,q.grad("lake",[_mix(q.b,q.dark,.48),q.dark]))
    for i in range(17+q.d*9):
        y=h*(.765+q.r.random()*.21);frac=(y/h-.75)*4
        center=mx+(w*.16*q.r.uniform(-1,1));r=w*(.015+.1*frac)*q.r.uniform(.3,1)
        x=max(0,center-r);X=min(w,center+r)
        q.line(x,y,X,y,_mix(q.light,q.c,q.r.random()),stroke_width=max(.7,s*.0022*frac),opacity=.20+.35*frac)
    q.layer("silhuetas")
    for i in range(9+q.d*3):
        x=w*(.035+.93*i/max(1,8+q.d*3));base=h*(.94+q.r.random()*.04)
        if abs(x-mx)<w*.16:continue
        ht=h*q.r.uniform(.055,.13);rw=min(w*.028,ht*.17);q.poly([(x-rw,base),(x,base-ht),(x+rw,base)],q.dark)
    return {"x":round(mx/w,4),"y":.258}
def _editorial(q):
    w,h=q.w,q.h;s=min(w,h);cx=w*.57;cy=h*.46
    q.background([q.dark,_mix(q.dark,q.a,.35)])
    q.layer("grade")
    for i in range(1,10):
        q.line(w*i/10,h*.07,w*i/10,h*.93,q.light,stroke_width=.6,opacity=.11)
    for i in range(1,10):
        q.line(w*.07,h*i/10,w*.93,h*i/10,q.light,stroke_width=.6,opacity=.11)
    q.layer("massa_visual")
    q.rect(w*.105,h*.17,w*.39,h*.63,q.grad("card1",[q.a,_mix(q.a,q.dark,.4)]),rx=s*.027)
    q.rect(w*.48,h*.13,w*.36,h*.33,q.grad("card2",[q.b,q.c]),rx=s*.025,opacity=.9)
    r=s*.235
    q.circle(cx,cy,r,q.grad("hero",[q.light,q.destaque,q.c],True))
    for i in range(4):
        a=.6+i*.65+q.r.random()*.16;b=a+1.52;ra=r*(.7+i*.075)
        p0=(cx+ra*math.cos(a),cy+ra*math.sin(a));p1=(cx+ra*math.cos(b),cy+ra*math.sin(b))
        q.path(f"M {_f(p0[0])} {_f(p0[1])} A {_f(ra)} {_f(ra)} 0 0 1 {_f(p1[0])} {_f(p1[1])}","none",stroke=q.dark,stroke_width=s*.007,opacity=.62,stroke_linecap="round")
    q.layer("faixas_e_acento")
    for i in range(5):
        y=h*(.63+i*.045);wd=w*(.11+q.r.random()*.19)
        q.rect(w*.565,y,wd,s*.014,q.p[i%len(q.p)],rx=s*.006,opacity=.9)
    for i in range(7+q.d*3):
        x=w*(.15+(i%4)*.04);y=h*(.265+(i//4)*.045)
        q.circle(x,y,s*.007,q.light,opacity=.62)
    q.poly([(w*.12,h*.82),(w*.34,h*.82),(w*.12,h*.9)],q.destaque)
    return {"x":.57,"y":.46}
def _noturna(q):
    w,h=q.w,q.h;s=min(w,h);cx=w*(.57+q.r.uniform(-.04,.04));cy=h*.31;hz=h*.64
    q.background([_mix(q.dark,"#000000",.55),_mix(q.b,q.dark,.4),_mix(q.c,q.dark,.45)])
    q.layer("ceu")
    glow=q.grad("glow",[q.light,q.c,q.dark],True);q.circle(cx,cy,s*.173,glow,opacity=.72)
    q.circle(cx,cy,s*.102,q.grad("moon",[q.light,_mix(q.destaque,q.b,.26)],True))
    q.stars(24+q.d*11,.6)
    q.layer("cidade_distante")
    for row in range(2):
        n=16+row*8;floor=hz+row*h*.035
        for i in range(n):
            x=w*i/n;ww=w/n*.84;hh=h*(.05+q.r.random()*(.14+row*.11))
            top=floor-hh;color=_mix(q.b,q.dark,.48+row*.34)
            q.rect(x,top,ww,hh,color,rx=.5)
            if row==1:
                for yy in range(2,9):
                    if yy*hh/10>hh*.88:continue
                    for xx in (.22,.55):
                        if q.r.random()<.57:q.rect(x+ww*xx,top+yy*hh/10,ww*.115,max(.65,hh*.039),q.p[(i+yy)%len(q.p)],opacity=.7)
    q.layer("agua")
    q.rect(0,hz+h*.035,w,h-(hz+h*.035),q.grad("river",[_mix(q.b,q.dark,.57),q.dark]))
    for i in range(24+q.d*12):
        y=h*(.685+q.r.random()*.285);t=(y/h-.67)/.33;rr=w*(.012+.11*t)*q.r.random();x=max(rr,min(w-rr,cx+w*.22*q.r.uniform(-1,1)))
        q.line(x-rr,y,x+rr,y,q.p[i%len(q.p)],stroke_width=max(.7,2.2*t),opacity=.22+.32*q.r.random())
    q.layer("perspectiva")
    for a in (.08,.23,.77,.92):q.line(w*a,h*.97,w*.5,h*.67,_mix(q.c,q.light,.3),stroke_width=.8,opacity=.22)
    return {"x":round(cx/w,4),"y":.31}
def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("entrada deve conter dados como objeto")
        d=entrada["dados"]
        if set(d)-{"modo","paleta","semente","largura","altura","densidade"}:raise ValueError("campo não reconhecido em dados")
        modo=d.get("modo","botanica")
        if not isinstance(modo,str) or modo not in MODOS:raise ValueError("modo deve ser botanica, paisagem, editorial ou noturna")
        w=_int(d,"largura",960,320,1920);h=_int(d,"altura",640,320,1920)
        if not .5<=w/h<=2:raise ValueError("proporção deve estar entre 1:2 e 2:1")
        seed=_int(d,"semente",1,0,2**31-1);density=_int(d,"densidade",2,1,3)
        p=_palette(d,modo);q=Canvas(w,h,p,seed,density)
        focus={"botanica":_botanica,"paisagem":_paisagem,"editorial":_editorial,"noturna":_noturna}[modo](q)
        s=min(w,h);q.layer("moldura")
        q.rect(s*.035,s*.035,w-s*.07,h-s*.07,"none",stroke=q.light,stroke_width=max(.75,s*.0014),rx=s*.02,opacity=.34)
        svg=q.finish()
        if len(svg.encode("utf8"))>200000:raise ValueError("ilustração excedeu teto SVG")
        return {"resultado":{"schema":"motriz-illustration-v1","modo":modo,"semente":seed,"largura":w,"altura":h,"paleta":p,
            "svg":svg,"sha256_svg":hashlib.sha256(svg.encode("utf8")).hexdigest(),"camadas":[k for k,_ in q.layers],
            "metricas":{"elementos":q.n,"gradientes":len(q.defs),"ponto_focal_planejado":focus,"paleta_cores":len(p)},
            "escopo":"ilustração vetorial procedural original; métrica estrutural, não julgamento estético, fotorrealismo ou rede neural"},
            "etapas":["validacao","paleta","composicao","camadas","svg"]}
    except (ValueError,TypeError,KeyError,OverflowError) as e:return {"erro":str(e)}

