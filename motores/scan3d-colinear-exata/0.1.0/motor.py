"""MOTRIZ adapter: integer geometric segments in memory, no hardware."""
from fonte import consolidate_exact
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"objeto esperado"}
    data=entrada.get("segmentos")
    if not isinstance(data,list) or not 1<=len(data)<=50000:return {"erro":"1–50000 segmentos"}
    if not all(isinstance(r,list) and len(r)==6 and all(type(x) is int and abs(x)<=10**10 for x in r) and r[4]>0 and r[5]>0 and r[:2]!=r[2:4] for r in data):return {"erro":"segmento inválido"}
    out=consolidate_exact(data)
    if sum(r[4] for r in out)!=sum(r[4] for r in data):return {"erro":"invariante violada"}
    return {"segmentos":out,"antes":len(data),"depois":len(out),"soma_e":sum(r[4] for r in out)}
