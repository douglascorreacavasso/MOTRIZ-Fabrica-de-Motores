import math
def executar(entrada,parametros):
    if not isinstance(entrada,dict):return {"erro":"entrada"}
    d=entrada.get("dados")
    if not isinstance(d,dict):return {"erro":"dados"}
    a,b=d.get("anterior"),d.get("atual")
    if not isinstance(a,dict) or not isinstance(b,dict):return {"erro":"instantaneos"}
    for x in (a,b):
        if not isinstance(x.get("id"),str) or not x["id"].strip():return {"erro":"identidade"}
        if type(x.get("pos")) is not int or x["pos"]<0:return {"erro":"posicao"}
        if type(x.get("total")) is not int or x["total"]<=0 or x["pos"]>x["total"]:return {"erro":"tamanho"}
        if type(x.get("t")) not in (int,float) or not math.isfinite(x["t"]):return {"erro":"tempo"}
    if b["t"]<=a["t"]:return {"status":"cronologia_invalida","delta_bytes":None}
    if a["id"]!=b["id"] or a["total"]!=b["total"]:return {"status":"identidade_diferente","delta_bytes":None}
    delta=b["pos"]-a["pos"]
    return {"status":"regressao" if delta<0 else ("sem_avanco" if delta==0 else "avanco"),"delta_bytes":delta,"percentual_atual":round(100*b["pos"]/b["total"],6)}
