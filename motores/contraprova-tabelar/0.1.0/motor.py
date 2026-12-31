"""Compara resultados de exercícios e simulações tabulares abstratas offline."""
import math
def num(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and abs(v)<=1e100
def calcular(e):
    casos=e.get("casos")
    if not isinstance(casos,list) or not 1<=len(casos)<=10000:raise ValueError("casos: de 1 a 10000")
    erros=[];linhas=[];ids=set()
    for i,c in enumerate(casos):
        if not isinstance(c,dict):erros.append({"indice":i,"codigo":"caso_invalido"});continue
        ident=c.get("id");a=c.get("esperado");b=c.get("observado");ta=c.get("tol_abs",0);tr=c.get("tol_rel",0)
        if not isinstance(ident,str) or not ident.strip() or len(ident)>100 or not all(num(x) for x in (a,b,ta,tr)) or ta<0 or not 0<=tr<=1:
            erros.append({"indice":i,"codigo":"caso_invalido"});continue
        if ident in ids:erros.append({"indice":i,"codigo":"id_duplicado"});continue
        ids.add(ident)
        distancia=abs(a-b);limite=max(ta,tr*abs(a))
        linhas.append({"id":ident,"diferenca":distancia,"limite":limite,"passou":distancia<=limite})
    aprovados=sum(q["passou"] for q in linhas)
    return {"passou":not erros and aprovados==len(casos),"erros":erros,"resultados":linhas,"aprovados":aprovados,"divergencias":[q["id"] for q in linhas if not q["passou"]]}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
