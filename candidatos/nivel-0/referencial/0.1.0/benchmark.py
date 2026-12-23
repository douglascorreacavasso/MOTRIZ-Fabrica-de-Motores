"""Independent authorial mathematical checks and Monte Carlo, no hardware data."""
import copy,json,math,random,statistics,time,tracemalloc
from motor import executar

I=[[1,0,0],[0,1,0],[0,0,1]]
Z=[[0]*6 for _ in range(6)]
def diag(a):return [[a[i] if i==j else 0 for j in range(6)] for i in range(6)]
def Rz(a):
    c,s=math.cos(a),math.sin(a);return [[c,-s,0],[s,c,0],[0,0,1]]
def e(i,a,b,t=[0,0,0],unit="m",C=Z,R=I):
    return {"id":i,"origem":a,"destino":b,"rotacao":R,"translacao":t,"unidade":unit,"covariancia":C}
def inp(edges,src="A",dst="C",p=[0,0,0],unit="m"):
    return {"arestas":edges,"origem":src,"destino":dst,"ponto":{"xyz":p,"unidade":unit}}
def run(x,par=None):
    a=executar(x,par or {})
    assert "resultado" in a,a
    return a["resultado"]
def almost(a,b,tol=1e-9):
    if isinstance(a,list):
        assert len(a)==len(b)
        return all(almost(x,y,tol) for x,y in zip(a,b))
    return abs(a-b)<=tol
# Independent scalar planar rigid motion, no reference implementation helpers.
def compose2(b,a):
    theta,tx,ty=b;u,x,y=a
    return theta+u, tx+math.cos(theta)*x-math.sin(theta)*y,ty+math.sin(theta)*x+math.cos(theta)*y
def inv2(a):
    theta,x,y=a;c,s=math.cos(theta),math.sin(theta)
    return -theta,-c*x-s*y,s*x-c*y

def prove():
    checks=0;seed=98531;rng=random.Random(seed)
    max_error=0.0
    for j in range(200):
        a=(rng.uniform(-math.pi,math.pi),rng.uniform(-3,3),rng.uniform(-3,3))
        b=(rng.uniform(-math.pi,math.pi),rng.uniform(-3,3),rng.uniform(-3,3))
        c=compose2(b,a);pt=[rng.uniform(-2,2),rng.uniform(-2,2),.5]
        expect=[c[1]+math.cos(c[0])*pt[0]-math.sin(c[0])*pt[1],c[2]+math.sin(c[0])*pt[0]+math.cos(c[0])*pt[1],.5]
        E=[e("ab","A","B",[a[1]*1000,a[2]*1000,0],"mm",Z,Rz(a[0])),e("bc","B","C",[b[1],b[2],0],"m",Z,Rz(b[0]))]
        v=run(inp(E,p=pt));max_error=max(max_error,max(abs(x-y) for x,y in zip(v["ponto_m"],expect)))
        assert v["aprovado"] and almost(v["ponto_m"],expect,1e-10);checks+=1
        assert v==run(inp(list(reversed(E)),p=pt));checks+=1
        back=run(inp(E,"C","A",expect));assert almost(back["ponto_m"],pt,1e-10);checks+=1
        # Add independent composed edge; cycle must close.
        E.append(e("ac","A","C",[c[1],c[2],0],"m",Z,Rz(c[0])))
        cyc=run(inp(E,p=pt));assert cyc["aprovado"] and len(cyc["ciclos"])==1;checks+=1
        E[-1]["translacao"][0]+=0.02
        cyc=run(inp(E,p=pt));assert not cyc["aprovado"] and cyc["ciclos"][0]["residuo_m"]>.015;checks+=1
    # Independent analytic adjoint: pure z angular perturbation on first edge,
    # second translation along x=2 gives y coupling -2; both covariance terms.
    var=4e-6;v=run(inp([e("ab","A","B",C=diag([0,0,0,0,0,var])),e("bc","B","C",[2,0,0])]))
    C=v["covariancia_m_rad"];assert abs(C[1][1]-4*var)<1e-15 and abs(C[1][5]+2*var)<1e-15 and abs(C[5][5]-var)<1e-15;checks+=1
    # Rotating x translation uncertainty by +90 degrees puts it in y.
    v=run(inp([e("ab","A","B",C=diag([.04,0,0,0,0,0])),e("bc","B","C",R=Rz(math.pi/2))]))
    assert abs(v["covariancia_m_rad"][1][1]-.04)<1e-12;checks+=1
    # Analytic unit conversion cross-covariance m-mm and radians.
    cov=diag([4,0,0,0,0,.01]);cov[0][5]=cov[5][0]=.1
    v=run(inp([e("ab","A","B",[10,0,0],"mm",cov)],"A","B"))
    assert almost(v["covariancia_m_rad"][0][0],4e-6) and almost(v["covariancia_m_rad"][0][5],.0001);checks+=1
    # Independent MC: two nominal SE(2) transforms, tiny left noises.
    a=(.1,.5,-.2);b=(-.2,.8,.4);nom=compose2(b,a);inv_nom=inv2(nom)
    sig1=(.0013,.0015,.0017);sig2=(.002,.0011,.0012)
    edge1=e("ab","A","B",[a[1],a[2],0],"m",diag([sig1[1]**2,sig1[2]**2,0,0,0,sig1[0]**2]),Rz(a[0]))
    edge2=e("bc","B","C",[b[1],b[2],0],"m",diag([sig2[1]**2,sig2[2]**2,0,0,0,sig2[0]**2]),Rz(b[0]))
    v=run(inp([edge1,edge2]));C=v["covariancia_m_rad"]
    pred=[C[i][i] for i in (5,0,1)]
    draws=[[],[],[]];n=4000
    for _ in range(n):
        noise1=tuple(rng.gauss(0,s) for s in sig1);noise2=tuple(rng.gauss(0,s) for s in sig2)
        sample=compose2(compose2(noise2,b),compose2(noise1,a))
        residual=compose2(sample,inv_nom)
        for i,x in enumerate(residual):draws[i].append(x)
    empir=[statistics.variance(x) for x in draws]
    coverage=[sum(abs(y)<=1.96*math.sqrt(v) for y in x)/n for x,v in zip(draws,pred)]
    relative=[abs(a-b)/b for a,b in zip(empir,pred)]
    assert all(.90<=x<=.98 for x in coverage) and max(relative)<.10;checks+=1
    base=inp([e("ab","A","B",[1,0,0]),e("bc","B","C",[1,0,0])])
    bad=[({},{}),(base,{"tol_m":0}),(base,{"tol_rad":float("nan")}),(base,{"unplanned":1})]
    def mutated(f):
        x=copy.deepcopy(base);f(x);bad.append((x,{}))
    mutated(lambda x:x["arestas"][0].update(unidade="cm"))
    mutated(lambda x:x["arestas"][0].update(rotacao=[[-1,0,0],[0,1,0],[0,0,1]]))
    mutated(lambda x:x["arestas"][0].update(rotacao=[[2,0,0],[0,1,0],[0,0,1]]))
    mutated(lambda x:x["arestas"][0].update(rotacao=[[1,0,0],[0,1,0],[0,0,float("nan")]]))
    mutated(lambda x:x["arestas"][0].update(covariancia=diag([-1,0,0,0,0,0])))
    mutated(lambda x:x["arestas"][0].update(covariancia=[[1,2,0,0,0,0],[2,1,0,0,0,0]]+[[0]*6 for _ in range(4)]))
    mutated(lambda x:x["arestas"][0].update(covariancia=[[1,.7,0,0,0,0],[.3,1,0,0,0,0]]+[[0]*6 for _ in range(4)]))
    mutated(lambda x:x["arestas"][0].update(translacao=[1,True,0]))
    mutated(lambda x:x["arestas"][0].update(id="../secret"))
    mutated(lambda x:x["arestas"][1].update(id="ab"))
    mutated(lambda x:x["arestas"][0].update(destino="A"))
    mutated(lambda x:x.update(destino="X"))
    mutated(lambda x:x.update(destino="A"))
    mutated(lambda x:x.update(ponto={"xyz":[1,2],"unidade":"m"}))
    mutated(lambda x:x.update(arestas=[]))
    mutated(lambda x:x.update(arestas=x["arestas"]*65))
    mutated(lambda x:x.update(arestas=[e("ab","A","B"),e("dc","D","C")]))
    mutated(lambda x:x.update(ponto={"xyz":[1,2,3],"unidade":"inch"}))
    mutated(lambda x:x["arestas"][0].update(lnk="invalid"))
    for x,p in bad:assert "erro" in executar(x,p),(x,p)
    # Unrelated partial graph must not be silently approved even if requested path exists.
    v=run(inp([e("ab","A","B"),e("bc","B","C"),e("xy","X","Y")]))
    assert not v["aprovado"] and not v["todos_frames_conectados"];checks+=1
    # Angular-only cycle inconsistency.
    v=run(inp([e("ab","A","B"),e("bc","B","C"),e("ac","A","C",R=Rz(.01))]))
    assert not v["aprovado"] and abs(v["ciclos"][0]["residuo_rad"]-.01)<1e-9;checks+=1
    # Scale max graph: 64 frames / 128 edges, duplicated exact observations produce checkable cycles.
    E=[e("a%02d"%i,"n%02d"%i,"n%02d"%(i+1),[.01,0,0]) for i in range(63)]
    E += [e("b%02d"%i,"n%02d"%i,"n%02d"%(i+1),[.01,0,0]) for i in range(63)]
    E += [e("last1","n00","n02",[.02,0,0]),e("last2","n01","n03",[.02,0,0])]
    big=inp(E,"n00","n63");start=time.perf_counter();v=run(big);elapsed=(time.perf_counter()-start)*1000
    tracemalloc.start();run(big);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    assert v["aprovado"] and almost(v["translacao_m"],[.63,0,0],1e-9) and len(v["ciclos"])==65 and elapsed<500;checks+=1
    result={"schema":"referencial-benchmark-authoral/1","seed":seed,"planar_fixtures":200,"positive_assertion_groups":checks,"malformed_rejected":len(bad),"max_planar_error_m":max_error,
     "monte_carlo":{"samples":n,"coordinates":["rz","tx","ty"],"predicted_variances":pred,"empirical_variances":empir,"relative_error":relative,"coverage_95pct_empirical":coverage},
     "large_graph":{"nodes":64,"edges":128,"cycles":65,"duration_ms":round(elapsed,3),"python_heap_peak_bytes":peak},
     "baseline":"independent scalar SE(2) compose/inverse and exact sample residuals for planar perturbations, analytic 3D unit and adjoint checks. No physical or camera calibration tested.",
     "limits":"linearized independent-edge covariance only; no real calibration, no cycle fusion, no hardware/Unity/Windows integration"}
    print(json.dumps(result,indent=2))
if __name__=="__main__":prove()
