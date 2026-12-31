"""REGISTRO SENSORIAL: auditoria offline de amostras ambientais civis."""
import math
from collections import Counter

UNIDADES={"temperatura":"C","umidade":"%","luz":"lux"}
def numero(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and abs(v)<=1e15

def calcular(e):
    registros=e.get("amostras")
    intervalo=e.get("intervalo_max_s")
    if not isinstance(registros,list) or not 1<=len(registros)<=10000:
        raise ValueError("amostras: lista de 1 a 10000 itens")
    if not numero(intervalo) or intervalo<=0:raise ValueError("intervalo_max_s precisa ser positivo e finito")
    erros=[]; grupos={}; ultimo={}; vistos=set()
    for i,r in enumerate(registros):
        if not isinstance(r,dict):
            erros.append({"indice":i,"codigo":"item_invalido"});continue
        s,t,u,v,ts=(r.get(k) for k in ("sensor","tipo","unidade","valor","timestamp_s"))
        if not isinstance(s,str) or not s.strip() or len(s)>80 or not isinstance(t,str) or t not in UNIDADES or UNIDADES[t]!=u or not numero(v) or not numero(ts) or ts<0:
            erros.append({"indice":i,"codigo":"metadados_invalidos"});continue
        if (t=="umidade" and not 0<=v<=100) or (t=="luz" and v<0) or (t=="temperatura" and v< -273.15):
            erros.append({"indice":i,"codigo":"valor_fisicamente_invalido"});continue
        chave=(s,t)
        if (chave,ts) in vistos:
            erros.append({"indice":i,"codigo":"timestamp_duplicado"});continue
        vistos.add((chave,ts))
        if chave in ultimo and ts<ultimo[chave]:
            erros.append({"indice":i,"codigo":"ordem_incorreta"})
        ultimo[chave]=ts
        grupos.setdefault(chave,[]).append((ts,v))
    res=[];avisos=[]
    for (s,t),p in sorted(grupos.items()):
        p.sort()
        gaps=[{"de":a[0],"ate":b[0],"segundos":b[0]-a[0]} for a,b in zip(p,p[1:]) if b[0]-a[0]>intervalo]
        vals=[v for _,v in p]
        if gaps:avisos.append({"sensor":s,"tipo":t,"codigo":"lacuna_temporal","quantidade":len(gaps)})
        res.append({"sensor":s,"tipo":t,"unidade":UNIDADES[t],"quantidade":len(vals),"minimo":min(vals),"maximo":max(vals),"media":round(math.fsum(vals)/len(vals),6),"lacunas":gaps})
    return {"consistente":not erros,"erros":erros,"avisos":avisos,"series":res,"contagem_erros":dict(sorted(Counter(x["codigo"] for x in erros).items()))}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
