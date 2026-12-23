"""REFERENCIAL — transform graph, coordinate/unit checks and first-order covariance.
No hardware control, I/O, network, solver, calibration of a physical device or motion commands.
T:A->B maps coordinates in A to B. Left perturbation, [translation, rotation-vector] in target frame.
"""
import math
import re
TOKEN=re.compile(r"[A-Za-z0-9_.:-]{1,64}\Z")

def _id(v):
    if type(v) is not str or TOKEN.fullmatch(v) is None:raise ValueError("invalid identifier")
    return v

def _num(x,lim=1e12):
    if type(x) not in (int,float) or not math.isfinite(x) or abs(x)>lim:raise ValueError("invalid number")
    return float(x)

def _vector(x,n,lim=1e12):
    if type(x) is not list or len(x)!=n:raise ValueError("invalid vector")
    return [_num(v,lim) for v in x]

def _matrix(x,n,m,lim=1e12):
    if type(x) is not list or len(x)!=n:raise ValueError("invalid matrix")
    return [_vector(v,m,lim) for v in x]

def _I(n):return [[float(i==j) for j in range(n)] for i in range(n)]
def _Z(n):return [[0.0]*n for _ in range(n)]
def _tr(M):return [list(v) for v in zip(*M)]
def _mm(A,B):
    BT=_tr(B)
    return [[math.fsum(x*y for x,y in zip(a,b)) for b in BT] for a in A]
def _mv(A,b):return [math.fsum(x*y for x,y in zip(a,b)) for a in A]
def _plus(A,B):return [[x+y for x,y in zip(a,b)] for a,b in zip(A,B)]
def _det(R):
    a,b,c=R
    return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
def _rot(R):
    R=_matrix(R,3,3,1.01)
    m=_mm(R,_tr(R))
    if max(abs(m[i][j]-float(i==j)) for i in range(3) for j in range(3))>1e-6 or abs(_det(R)-1)>1e-6:
        raise ValueError("not a proper rigid rotation")
    return R

def _psd(C):
    """PSD check via normalized LDL factorization supporting zero variance."""
    for i in range(6):
        if C[i][i]<0:raise ValueError("negative variance")
        for j in range(i):
            scale=max(abs(C[i][j]),abs(C[j][i]),1e-15)
            if abs(C[i][j]-C[j][i])>1e-9*scale:raise ValueError("non-symmetric covariance")
            if (C[i][i]==0 or C[j][j]==0) and C[i][j]!=0:raise ValueError("zero variance with cross-covariance")
    D=[math.sqrt(v[i]) if v[i]>0 else 1.0 for i,v in enumerate(C)]
    B=[[C[i][j]/(D[i]*D[j]) for j in range(6)] for i in range(6)]
    L=_I(6);d=[0.0]*6
    for i in range(6):
        pivot=B[i][i]-math.fsum(L[i][k]**2*d[k] for k in range(i))
        if pivot<-1e-9:raise ValueError("covariance not positive semidefinite")
        d[i]=max(0.0,pivot)
        for j in range(i+1,6):
            w=B[j][i]-math.fsum(L[j][k]*L[i][k]*d[k] for k in range(i))
            if d[i]<1e-12:
                if abs(w)>1e-8:raise ValueError("invalid zero covariance pivot")
                L[j][i]=0
            else:L[j][i]=w/d[i]
    return C

def _unit(unit):
    if unit=="m":return 1.0
    if unit=="mm":return .001
    raise ValueError("unknown length unit")
def _skew(t):
    x,y,z=t;return [[0.,-z,y],[z,0.,-x],[-y,x,0.]]
def _adj(R,t):
    w=_mm(_skew(t),R)
    return [R[i]+w[i] for i in range(3)] + [[0.,0.,0.]+r for r in R]
def _prop(C,A):
    return _mm(_mm(A,C),_tr(A))
def _compose(T2,T1):
    R2,t2,C2=T2;R1,t1,C1=T1
    R=_mm(R2,R1);t=[x+y for x,y in zip(_mv(R2,t1),t2)]
    C=_plus(C2,_prop(C1,_adj(R2,t2)))
    # Floating error symmetry, not covariance repair.
    C=[[(C[i][j]+C[j][i])/2 for j in range(6)] for i in range(6)]
    return R,t,C
def _inverse(T):
    R,t,C=T
    ri=_tr(R);ti=[-x for x in _mv(ri,t)]
    return ri,ti,_prop(C,_adj(ri,ti))
def _pose(T):return T[0],T[1],_Z(6)
def _geo_residual(pred,observed):
    # Both transforms map the same A->B. Relative transform in B.
    R,t,_=_compose(_pose(pred),_inverse(_pose(observed)))
    c=max(-1.0,min(1.0,(sum(R[i][i] for i in range(3))-1)/2))
    # atan2 complementary skew avoids loss near zero; handles pi.
    s=0.5*math.sqrt((R[2][1]-R[1][2])**2+(R[0][2]-R[2][0])**2+(R[1][0]-R[0][1])**2)
    return math.sqrt(math.fsum(x*x for x in t)),math.atan2(s,c)
def _execute(entrada,params):
    if type(entrada) is not dict or set(entrada)!={"arestas","origem","destino","ponto"}:raise ValueError("expected graph")
    if type(params) is not dict or set(params)-{"tol_m","tol_rad"}:raise ValueError("unknown parameter")
    tm=_num(params.get("tol_m",.001),10);tr=_num(params.get("tol_rad",.001),math.pi)
    if tm<=0 or tr<=0:raise ValueError("nonpositive threshold")
    A=_id(entrada["origem"]);B=_id(entrada["destino"]); anchor=entrada["ponto"]
    if A==B:raise ValueError("distinct source and target required")
    if type(anchor) is not dict or set(anchor)!={"xyz","unidade"}:raise ValueError("point schema")
    P=[v*_unit(anchor["unidade"]) for v in _vector(anchor["xyz"],3,1e6)]
    if type(entrada["arestas"]) is not list or not 1<=len(entrada["arestas"])<=128:raise ValueError("edge limit")
    E=[];ids=set();nodes=set()
    for e in entrada["arestas"]:
        if type(e) is not dict or set(e)!={"id","origem","destino","rotacao","translacao","unidade","covariancia"}:raise ValueError("edge schema")
        n,u,v=map(_id,(e["id"],e["origem"],e["destino"]))
        if u==v or n in ids:raise ValueError("duplicate/self edge")
        ids.add(n);nodes|={u,v}
        R=_rot(e["rotacao"]);s=_unit(e["unidade"]);t=[x*s for x in _vector(e["translacao"],3,1e6)]
        C=_psd(_matrix(e["covariancia"],6,6,1e10));D=[s,s,s,1,1,1]
        C=[[C[i][j]*D[i]*D[j] for j in range(6)] for i in range(6)]
        E.append((n,u,v,(R,t,C)))
    if len(nodes)>64 or A not in nodes or B not in nodes:raise ValueError("frame limit or missing endpoint")
    adj={n:[] for n in nodes}
    for n,u,v,T in E:
        adj[u].append((v,n,False,T));adj[v].append((u,n,True,_inverse(T)))
    # Deterministic BFS: shortest path in edge count, lexicographic neighbors/IDs.
    for v in adj.values():v.sort(key=lambda x:(x[0],x[1],x[2]))
    poses={A:(_I(3),[0.,0.,0.],_Z(6))};paths={A:[]};used=set();queue=[A]
    for u in queue:
        for v,i,inv,T in adj[u]:
            if v in poses:continue
            poses[v]=_compose(T,poses[u]);paths[v]=paths[u]+[{"aresta":i,"inversa":inv}]
            used.add(i);queue.append(v)
    if B not in poses:raise ValueError("destination disconnected")
    residuals=[]
    for i,u,v,T in sorted(E):
        if u not in poses:continue
        if i in used:continue
        # Geometric check only: paths share edges, so no independence or chi-square.
        predicted=_compose(_pose(poses[v]),_inverse(_pose(poses[u])))
        dm,dr=_geo_residual(predicted,T)
        residuals.append({"aresta":i,"residuo_m":dm,"residuo_rad":dr,"consistente":dm<=tm and dr<=tr})
    R,t,C=poses[B];outpoint=[x+y for x,y in zip(_mv(R,P),t)]
    all_connected=len(poses)==len(nodes)
    approved=all_connected and all(r["consistente"] for r in residuals)
    # Nominal validity only: no hardware claim or fused loop estimate.
    return {"resultado":{"aprovado":approved,"rotacao":R,"translacao_m":t,"covariancia_m_rad":C,"ponto_m":outpoint,
        "caminho":paths[B],"ciclos":residuals,"todos_frames_conectados":all_connected,"frames":len(nodes),"arestas":len(E),
        "modelo_covariancia":"perturbacao_esquerda_linearizada_independencia_das_arestas_no_caminho; nao_funde_ciclos",
        "aviso":None if approved else "grafo_inconsistente_ou_parcial; nao_utilizar"}}
def executar(entrada,parametros):
    try:return _execute(entrada,parametros)
    except (TypeError,ValueError,KeyError,OverflowError,ZeroDivisionError):return {"erro":"entrada_ou_parametro_invalido"}
