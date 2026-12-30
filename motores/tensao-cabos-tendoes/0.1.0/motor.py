"""Quasi-static cable/tendon transmission model for virtual mechanisms, mm/N/rad.
Original mathematical implementation (not a physical controller or CAD routing solver).
"""
import bisect
import math

MAX_DOFS=8
MAX_CABLES=16
EPS=1e-9

def num(x,lo,hi,name):
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:
        raise ValueError(name+" fora dos limites")
    return float(x)

def obj(x,allowed,required,name):
    if not isinstance(x,dict) or set(x)-set(allowed) or not set(required)<=set(x):
        raise ValueError(name+" campos inválidos")
    return x

def seq(x,lo,hi,name):
    if not isinstance(x,list) or not lo<=len(x)<=hi:raise ValueError(name+" tamanho inválido")
    return x

def route_length(route):
    """Explicit straight lengths + explicit circular-wrap arcs, not automatic tangency."""
    obj(route,("segmentos_mm","arcos"),(),"rota_ref")
    straight=sum(num(x,0,1e6,"segmento") for x in seq(route.get("segmentos_mm",[]),0,64,"segmentos"))
    arc=0.
    for a in seq(route.get("arcos",[]),0,64,"arcos"):
        obj(a,("raio_mm","angulo_rad"),("raio_mm","angulo_rad"),"arco")
        arc+=num(a["raio_mm"],EPS,1e5,"raio")*num(a["angulo_rad"],0,2*math.pi,"ângulo de arco")
    return num(straight+arc,EPS,1e7,"comprimento de referência")

def coupling(spec,q):
    """Return integral r(q)dq from 0, current signed effective radius and local gradient."""
    if type(spec) in (int,float):
        r=num(spec,-1e5,1e5,"raio efetivo")
        return r*q,r,0.,True
    obj(spec,("pontos",),("pontos",),"acoplamento")
    raw=seq(spec["pontos"],2,128,"pontos de raio")
    xs=[];ys=[]
    for p in raw:
        seq(p,2,2,"ponto")
        x=num(p[0],-100,100,"ângulo tabela");y=num(p[1],-1e5,1e5,"raio tabela")
        if xs and x-xs[-1]<1e-8:raise ValueError("ângulos da tabela devem crescer")
        xs.append(x);ys.append(y)
    if not xs[0]<=min(0.,q)<=max(0.,q)<=xs[-1]:raise ValueError("tabela não cobre zero e ângulo solicitado")
    slopes=[(b-a)/(x1-x0) for a,b,x0,x1 in zip(ys,ys[1:],xs,xs[1:])]
    areas=[0.]
    for a,b,x0,x1 in zip(ys,ys[1:],xs,xs[1:]):areas.append(areas[-1]+(a+b)*(x1-x0)/2)
    def at(x):
        k=min(len(xs)-2,max(0,bisect.bisect_right(xs,x)-1))
        dx=x-xs[k];r=ys[k]+slopes[k]*dx
        primitive=areas[k]+ys[k]*dx+.5*slopes[k]*dx*dx
        return primitive,r,k
    prim,r,k=at(q);zero,_,_=at(0.)
    # Piecewise gradient not unique at endpoints or a slope-changing knot.
    smooth=xs[0]<q<xs[-1]
    knot=bisect.bisect_left(xs,q)
    if 0<knot<len(xs)-1 and abs(xs[knot]-q)<=EPS and not math.isclose(slopes[knot-1],slopes[knot],rel_tol=1e-10,abs_tol=1e-10):smooth=False
    return prim-zero,r,slopes[k],smooth

def solve(entrada):
    obj(entrada,("angulos_rad","cabos","molas"),("angulos_rad","cabos"),"entrada")
    q=[num(x,-100,100,"ângulo") for x in seq(entrada["angulos_rad"],1,MAX_DOFS,"ângulos")];n=len(q)
    cables=seq(entrada["cabos"],1,MAX_CABLES,"cabos")
    springs=entrada.get("molas",[{"referencia_rad":0,"rigidez_nmm_rad":0} for _ in q])
    seq(springs,n,n,"molas")
    torque=[0.]*n;hessian=[[0.]*n for _ in q];energy=0.;smooth=True; names=set();out=[];alerts=[]
    pos=[False]*n;neg=[False]*n;taut_pos=[False]*n;taut_neg=[False]*n
    for i,s in enumerate(springs):
        obj(s,("referencia_rad","rigidez_nmm_rad"),("referencia_rad","rigidez_nmm_rad"),"mola")
        ref=num(s["referencia_rad"],-100,100,"referência mola")
        k=num(s["rigidez_nmm_rad"],0,1e9,"rigidez mola")
        d=q[i]-ref;torque[i]-=k*d;hessian[i][i]+=k;energy+=.5*k*d*d
    for c in cables:
        obj(c,("nome","comprimento_ref_mm","rota_ref","comprimento_livre_mm","recolhimento_mm","acionamento","rigidez_n_mm","acoplamentos","limite_tensao_n"),
             ("nome","comprimento_livre_mm","rigidez_n_mm","acoplamentos"),"cabo")
        name=c["nome"]
        if not isinstance(name,str) or not name.strip() or len(name)>80 or name in names:raise ValueError("nome de cabo inválido/duplicado")
        names.add(name)
        if ("comprimento_ref_mm" in c)==("rota_ref" in c):raise ValueError("informe exatamente uma referência de comprimento")
        base=route_length(c["rota_ref"]) if "rota_ref" in c else num(c["comprimento_ref_mm"],EPS,1e7,"comprimento referência")
        spool_radius=None
        if "acionamento" in c:
            if "recolhimento_mm" in c:raise ValueError("recolhimento direto ou tambor, não ambos")
            spool=obj(c["acionamento"],("angulo_rad","raio_efetivo_mm"),("angulo_rad","raio_efetivo_mm"),"acionamento")
            angle=num(spool["angulo_rad"],-100,100,"ângulo acionamento")
            reel,spool_radius,_,_=coupling(spool["raio_efetivo_mm"],angle)
        else:reel=num(c.get("recolhimento_mm",0),-1e7,1e7,"recolhimento")
        free=num(c["comprimento_livre_mm"],EPS,1e7,"comprimento livre")-reel
        if free<=EPS:raise ValueError("comprimento livre efetivo não positivo")
        k=num(c["rigidez_n_mm"],0,1e6,"rigidez cabo")
        specs=seq(c["acoplamentos"],n,n,"acoplamentos")
        derived=[coupling(spec,angle) for spec,angle in zip(specs,q)]
        L=base+sum(v[0] for v in derived);r=[v[1] for v in derived]
        if L<=EPS:raise ValueError("comprimento geométrico não positivo")
        extension=L-free;stretch=max(0.,extension);T=k*stretch
        tc=[-T*a for a in r];energy+=.5*k*stretch*stretch
        for i in range(n):
            torque[i]+=tc[i]
            # positive radius = cable lengthens for positive angle, so cable torque negative.
            pos[i]|=r[i]>EPS;neg[i]|=r[i]<-EPS
            taut_pos[i]|=T>EPS and r[i]>EPS;taut_neg[i]|=T>EPS and r[i]<-EPS
        if k>0 and abs(extension)<=EPS:smooth=False
        if T>0:
            for i in range(n):
                smooth &= derived[i][3]
                for j in range(n):hessian[i][j]+=k*r[i]*r[j]
                hessian[i][i]+=T*derived[i][2]
        if c.get("limite_tensao_n") is not None:
            limit=num(c["limite_tensao_n"],EPS,1e12,"limite declarado")
            if T>limit:alerts.append({"cabo":name,"tipo":"limite_declarado_excedido"})
        if T<=EPS:alerts.append({"cabo":name,"tipo":"sem_tensao"})
        if all(abs(a)<=EPS for a in r):alerts.append({"cabo":name,"tipo":"sem_braco_efetivo_neste_estado"})
        out.append({"nome":name,"comprimento_mm":L,"comprimento_livre_efetivo_mm":free,"variacao_mm":L-base,
                    "extensao_mm":stretch,"folga_mm":max(0.,-extension),"tensao_n":T,"raios_efetivos_assinados_mm":r,
                    "recolhimento_mm":reel,"raio_efetivo_acionamento_mm":spool_radius,
                    "torque_reacao_acionamento_nmm":None if spool_radius is None else -T*spool_radius,
                    "torque_nmm":tc,"energia_nmm":.5*k*stretch*stretch})
    diag=[{"junta":i,"antagonismo_geometrico":pos[i] and neg[i],"antagonismo_tensionado":taut_pos[i] and taut_neg[i],
           "bracos_opostos":pos[i] and neg[i]} for i in range(n)]
    if smooth and any(hessian[i][i]<-EPS for i in range(n)):alerts.append({"tipo":"rigidez_diagonal_negativa_local"})
    if not smooth:alerts.append({"tipo":"rigidez_local_nao_diferenciavel"})
    return {"cabos":out,"torque_total_nmm":torque,"energia_elastica_nmm":energy,
            "jacobiano_dcomprimento_dangulo_mm":[v["raios_efetivos_assinados_mm"] for v in out],
            "rigidez_local_nmm_rad":hessian if smooth else None,"diagnostico_juntas":diag,"alertas":alerts,
            "validacao_fisica":False,"modelo":"quase-estatico ideal, sem atrito/folgas dinâmicas/contato/controle"}

def executar(entrada,parametros=None):
    try:return solve(entrada)
    except (TypeError,ValueError,OverflowError,KeyError) as exc:return {"erro":str(exc)[:200]}
