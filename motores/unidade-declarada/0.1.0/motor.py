"""Normalização de unidades documentais para dados civis, sem dimensionamento."""
import math
# escala e offset para unidade canônica; unidades explícitas, sem interpretação implícita
U={"m":("comprimento",1,0),"cm":("comprimento",.01,0),"mm":("comprimento",.001,0),
"kg":("massa",1,0),"g":("massa",.001,0),"s":("tempo",1,0),"ms":("tempo",.001,0),"min":("tempo",60,0),
"C":("temperatura",1,273.15),"K":("temperatura",1,0),"F":("temperatura",5/9,255.3722222222222),
"L":("volume",1,0),"mL":("volume",.001,0)}
CAN={"comprimento":"m","massa":"kg","tempo":"s","temperatura":"K","volume":"L"}
def calcular(e):
    linhas=e.get("medidas")
    if not isinstance(linhas,list) or not 1<=len(linhas)<=10000:raise ValueError("medidas: lista de 1 a 10000")
    resultados=[];erros=[];vistos=set()
    for i,r in enumerate(linhas):
        if not isinstance(r,dict):erros.append({"indice":i,"codigo":"linha_invalida"});continue
        ident,d,u,v=(r.get(k) for k in ("id","dimensao","unidade","valor"))
        if not isinstance(ident,str) or not ident.strip() or len(ident)>120 or not isinstance(u,str) or u not in U or not isinstance(d,str) or d not in CAN or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>1e12:
            erros.append({"indice":i,"codigo":"linha_invalida"});continue
        if ident in vistos:erros.append({"indice":i,"codigo":"id_duplicado"});continue
        vistos.add(ident)
        du,escala,offset=U[u]
        if du!=d:erros.append({"indice":i,"codigo":"dimensao_incompativel"});continue
        valor=(v+459.67)*5/9 if u=="F" else v*escala+offset
        if valor<0 and d in ("temperatura","massa","volume","comprimento","tempo"):
            erros.append({"indice":i,"codigo":"valor_invalido"});continue
        resultados.append({"id":ident,"dimensao":d,"valor_canonico":round(valor,9),"unidade_canonica":CAN[d]})
    return {"consistente":not erros,"erros":erros,"resultados":resultados}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
