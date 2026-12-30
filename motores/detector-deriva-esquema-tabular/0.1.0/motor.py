"""Pure tabular schema drift detector; never reads or writes files."""
import math
def typ(v):
    if v is None:return "nulo"
    if type(v) is bool:return "booleano"
    if type(v) in (int,float):return "numero" if math.isfinite(v) and abs(v)<=1e100 else "invalido"
    if isinstance(v,str):return "texto"
    if isinstance(v,list):return "lista"
    if isinstance(v,dict):return "objeto"
    return "invalido"
def summarize(rows):
    stats={}
    for row in rows:
        for k,v in row.items():
            s=stats.setdefault(k,{"presentes":0,"nulos":0,"tipos":set()})
            s["presentes"]+=1;t=typ(v)
            if t=="invalido":raise ValueError("tipo invalido")
            if t=="nulo":s["nulos"]+=1
            else:s["tipos"].add(t)
    return stats
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    a,b=d.get("baseline"),d.get("amostra")
    if not isinstance(a,list) or not isinstance(b,list) or len(a)>1000 or len(b)>1000:return {"erro":"limite de linhas"}
    if any(not isinstance(r,dict) or len(r)>100 or any(not isinstance(k,str) or not 1<=len(k)<=80 for k in r) for r in a+b):return {"erro":"linha invalida"}
    if len(a)<3 or not b:return {"resultado":{"estado":"abstencao","motivo":"amostras_insuficientes","alteracoes":[]}}
    try:A=summarize(a);B=summarize(b)
    except (ValueError,OverflowError):return {"erro":"valor invalido"}
    changes=[]
    for k in sorted(A.keys()|B.keys()):
        if k not in A:
            changes.append({"campo":k,"codigo":"campo_novo","severidade":"aviso"});continue
        x=A[k];y=B.get(k,{"presentes":0,"nulos":0,"tipos":set()});required=x["presentes"]==len(a)
        if required and y["presentes"]<len(b):changes.append({"campo":k,"codigo":"obrigatorio_ausente","severidade":"erro"})
        if x["nulos"]==0 and y["nulos"]>0:changes.append({"campo":k,"codigo":"nulo_novo","severidade":"erro" if required else "aviso"})
        unexpected=y["tipos"]-x["tipos"]
        if unexpected:
            changes.append({"campo":k,"codigo":"tipo_novo" if x["tipos"] else "tipo_sem_baseline","severidade":"erro" if x["tipos"] else "aviso","tipos":sorted(unexpected)})
    return {"resultado":{"estado":"deriva" if changes else "estavel","alteracoes":changes,"quantidade_baseline":len(a),"quantidade_amostra":len(b),"acao":"validar" if changes else "nenhuma","alterou_dados":False}}