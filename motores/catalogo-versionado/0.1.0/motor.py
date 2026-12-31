"""Revisa consistência de catálogos documentais de componentes civis."""
import re
VERSION=re.compile(r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})")
def txt(v):return isinstance(v,str) and bool(v.strip()) and len(v)<=200
def calcular(e):
    anterior=e.get("anterior");atual=e.get("atual")
    if not isinstance(anterior,list) or not isinstance(atual,list) or max(len(anterior),len(atual))>10000:raise ValueError("catálogos: listas de até 10000")
    erros=[]
    def index(rows,tag):
        out={}
        for i,r in enumerate(rows):
            if not isinstance(r,dict) or not txt(r.get("id")) or not txt(r.get("versao")) or not VERSION.fullmatch(r["versao"]) or not txt(r.get("descricao")):
                erros.append({"catalogo":tag,"indice":i,"codigo":"linha_invalida"});continue
            k=r["id"]
            if k in out:erros.append({"catalogo":tag,"indice":i,"codigo":"id_duplicado"});continue
            out[k]=(tuple(map(int,r["versao"].split("."))),r["versao"],r["descricao"])
        return out
    a,b=index(anterior,"anterior"),index(atual,"atual")
    dif=[]
    for k in sorted(a.keys()|b.keys()):
        x,y=a.get(k),b.get(k)
        if not x:st="novo"
        elif not y:st="removido"
        elif y[0]<x[0]:st="retrocesso"
        elif y[0]==x[0] and x[2]!=y[2]:st="mudanca_sem_versao"
        elif y[0]>x[0]:st="nova_versao"
        else:st="estavel"
        dif.append({"id":k,"anterior":x[1] if x else None,"atual":y[1] if y else None,"estado":st})
    alertas=[x for x in dif if x["estado"] in ("retrocesso","mudanca_sem_versao","removido")]
    return {"consistente":not erros and not alertas,"erros":erros,"diferencas":dif,"alertas":alertas}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
