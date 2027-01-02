import math
def executar(entrada,parametros):
    if not isinstance(entrada,dict):return {"erro":"entrada"}
    d=entrada.get("dados")
    if not isinstance(d,dict):return {"erro":"dados"}
    s=d.get("pontos")
    if not isinstance(s,list) or not 2<=len(s)<=600:return {"erro":"serie"}
    campos=("t","actual","target")
    for p in s:
        if not isinstance(p,dict) or any(type(p.get(k)) not in (int,float) or not math.isfinite(p[k]) for k in campos):return {"erro":"ponto"}
    if any(s[i]["t"]<=s[i-1]["t"] for i in range(1,len(s))):return {"erro":"cronologia"}
    vals=[p["actual"] for p in s];targets=[p["target"] for p in s]
    return {"amostras":len(s),"intervalo_s":round(s[-1]["t"]-s[0]["t"],6),"minimo":min(vals),"maximo":max(vals),"media":round(sum(vals)/len(vals),6),"desvio_atual":round(vals[-1]-targets[-1],6),"alvo_alterado":any(t!=targets[0] for t in targets)}
