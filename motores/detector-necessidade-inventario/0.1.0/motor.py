import re
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    ctx=d.get("contexto")
    if not isinstance(ctx,dict):return {"erro":"contexto"}
    if ctx.get("tipo")!="inventario-motriz":return {"resultado":{"rota":"abster","motivo":"fora_de_escopo"}}
    if ctx.get("origem") not in ("publico","proprio") or ctx.get("autorizado") is not True or ctx.get("protegido") is not False:return {"resultado":{"rota":"abster","motivo":"origem_nao_autorizada"}}
    invent={}
    for k in ("catalogo","pacotes","publicado"):
        x=d.get(k)
        if not isinstance(x,list) or len(x)>2000:return {"erro":"inventario"}
        if any(not isinstance(y,dict) for y in x):return {"erro":"registro"}
        invent[k]=x
    if not any(invent.values()):return {"resultado":{"rota":"abster","motivo":"sem_dados"}}
    return {"resultado":{"rota":"reconciliar","dados":invent}}