import math,statistics
def point(x):return isinstance(x,list) and len(x)==3 and all(type(n) in (int,float) and math.isfinite(n) and abs(n)<=1e7 for n in x)
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    fit,samples,tol=[d.get(k) for k in ("ids_calibracao","amostras","tolerancia_mm")]
    if not isinstance(fit,list) or not 1<=len(fit)<=256 or any(not isinstance(i,str) or not i for i in fit) or len(set(fit))!=len(fit):return {"erro":"ids calibracao"}
    if not isinstance(samples,list) or not 2<=len(samples)<=256 or type(tol) not in (int,float) or not math.isfinite(tol) or not 0<=tol<=1e6:return {"erro":"amostras/tolerancia"}
    ids=set();res=[]
    for x in samples:
        if not isinstance(x,dict) or not isinstance(x.get("id"),str) or not x["id"] or x["id"] in ids or not point(x.get("previsto")) or not point(x.get("referencia")):return {"erro":"amostra invalida"}
        if x["id"] in fit:return {"erro":"sobreposicao calibração/holdout"}
        ids.add(x["id"]);err=math.dist(x["previsto"],x["referencia"]);res.append((x["id"],err))
    errs=[e for _,e in res]
    return {"resultado":{"n":len(errs),"rms_mm":round(math.sqrt(sum(e*e for e in errs)/len(errs)),6),"mediana_mm":round(statistics.median(errs),6),"maximo_mm":round(max(errs),6),"dentro_da_tolerancia":[i for i,e in res if e<=tol],"fora_da_tolerancia":[i for i,e in res if e>tol],"escopo":"holdout_declarado_sem_certificacao"}}