"""Independent geometric diagnostics: no physical print certification or repair."""
from collections import Counter
import math
def _point(p):
    if not isinstance(p,(list,tuple)) or len(p)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e6 for x in p):raise ValueError("coordenada")
    return tuple(round(float(x),6) for x in p)
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def audit_triangles(tris):
    if not isinstance(tris,list) or not 1<=len(tris)<=50000:raise ValueError("triângulos")
    edges,directions=Counter(),Counter();points=set();deg=duplicates=0;seen=set();volume=0.;origin=None
    for tri in tris:
        if not isinstance(tri,(list,tuple)) or len(tri)!=3:raise ValueError("triângulo")
        a,b,c=map(_point,tri);points.update((a,b,c))
        if origin is None:origin=a
        canonical=tuple(sorted((a,b,c)))
        if canonical in seen:duplicates+=1
        seen.add(canonical)
        normal=_cross(_sub(b,a),_sub(c,a))
        if len(set((a,b,c)))!=3 or _dot(normal,normal)<=1e-24:deg+=1;continue
        a0,b0,c0=(_sub(v,origin) for v in (a,b,c))
        volume+=_dot(a0,_cross(b0,c0))/6
        for x,y in ((a,b),(b,c),(c,a)):
            k=tuple(sorted((x,y)));edges[k]+=1;directions[k]+=1 if k==(x,y) else -1
    lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
    boundary=sum(n==1 for n in edges.values());nonmanifold=sum(n>2 for n in edges.values())
    conflicts=sum(edges[k]==2 and v!=0 for k,v in directions.items())
    closed=bool(edges) and boundary==0 and nonmanifold==0 and conflicts==0 and deg==0 and duplicates==0
    return dict(triangulos=len(tris),vertices_unicos=len(points),arestas_fronteira=boundary,arestas_nao_manifold=nonmanifold,
      conflitos_orientacao=conflicts,degenerados=deg,duplicados=duplicates,fechamento_combinatorio=closed,
      bbox_min_mm=lo,bbox_max_mm=hi,dimensoes_mm=[round(b-a,6) for a,b in zip(lo,hi)],
      volume_assinado_mm3=round(volume,6) if closed else None,
      aviso="Auditoria combinatória arredondada a 1 µm; não detecta todas as interseções, volumes internos, sobreposições ou aptidão física.")
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"objeto esperado"}
    try:return audit_triangles(entrada.get("triangulos"))
    except (TypeError,ValueError,OverflowError):return {"erro":"malha inválida"}
