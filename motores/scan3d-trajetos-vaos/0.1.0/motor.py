"""MOTRIZ adapter: only in-memory path lists. No G-code generation or dispatch."""
from fonte import optimize_gaps, _edges
import math
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"objeto esperado"}
    paths=entrada.get("caminhos");previous=entrada.get("anterior");following=entrada.get("seguinte");minimum=entrada.get("limiar",2.0)
    number=lambda x:type(x) in (int,float) and math.isfinite(x)
    point=lambda p:isinstance(p,list) and len(p) in (2,3) and all(number(x) for x in p)
    if not isinstance(paths,list) or not 1<=len(paths)<=512:return {"erro":"1–512 caminhos esperados"}
    if not all(isinstance(p,list) and len(p)>=2 and all(point(v) and len(v)==3 and v[2]>0 for v in p) for p in paths):return {"erro":"caminho inválido"}
    if sum(map(len,paths))>50000 or any(max(abs(v[0]),abs(v[1]))>1e5 or v[2]>1e3 for p in paths for v in p):return {"erro":"limites"}
    if any(q is not None and not point(q) for q in (previous,following)) or not number(minimum) or not 0<=minimum<=10000:return {"erro":"contexto inválido"}
    result=optimize_gaps(paths,previous,following,minimum)
    if _edges(paths)!=_edges(result):return {"erro":"invariante violada"}
    return {"caminhos":result,"antes":len(paths),"depois":len(result),"arestas_preservadas":True}
