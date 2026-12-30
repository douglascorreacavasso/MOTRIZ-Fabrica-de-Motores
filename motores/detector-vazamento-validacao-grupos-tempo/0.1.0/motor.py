"""Validation split leak detector. Metadata-only; never trains or reads source data."""
import math
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    a,b=d.get("treino"),d.get("holdout");temporal=d.get("temporal",False)
    if type(temporal) is not bool or not isinstance(a,list) or not isinstance(b,list) or len(a)>2000 or len(b)>2000:return {"erro":"limite"}
    if any(not isinstance(x,dict) or set(x)-{"id","grupo","familia","tempo","rotulo"} or any(not isinstance(x.get(k),str) or not 1<=len(x[k])<=100 for k in ("id","grupo","familia")) for x in a+b):return {"erro":"metadado invalido"}
    if any(x.get("rotulo") is not None and (type(x["rotulo"]) not in (str,int,float,bool) or (type(x["rotulo"]) in (int,float) and not math.isfinite(x["rotulo"])) or (isinstance(x["rotulo"],str) and not 1<=len(x["rotulo"])<=100)) for x in a+b):return {"erro":"rotulo invalido"}
    if temporal and any(type(x.get("tempo")) not in (int,float) or not math.isfinite(x["tempo"]) for x in a+b):return {"resultado":{"estado":"abstencao","motivo":"tempo_ausente","problemas":[]}}
    if len(a)<2 or len(b)<2:return {"resultado":{"estado":"abstencao","motivo":"amostra_insuficiente","problemas":[]}}
    ai={x["id"] for x in a};bi={x["id"] for x in b};ag={x["grupo"] for x in a};bg={x["grupo"] for x in b};af={x["familia"] for x in a};bf={x["familia"] for x in b};issues=[]
    if ai&bi:issues.append({"codigo":"id_cruzado","quantidade":len(ai&bi)})
    if ag&bg:issues.append({"codigo":"grupo_cruzado","quantidade":len(ag&bg)})
    if len(ai)!=len(a) or len(bi)!=len(b):issues.append({"codigo":"id_repetido_interno","quantidade":len(a)+len(b)-len(ai)-len(bi)})
    if temporal and max(x["tempo"] for x in a)>=min(x["tempo"] for x in b):issues.append({"codigo":"ordem_temporal_invalida"})
    missing=sum(x.get("rotulo") is None for x in a+b)
    if missing:issues.append({"codigo":"rotulo_ausente","quantidade":missing})
    if bf-af:issues.append({"codigo":"familia_sem_treino","quantidade":len(bf-af)})
    if af-bf:issues.append({"codigo":"familia_sem_holdout","quantidade":len(af-bf)})
    return {"resultado":{"estado":"revisar" if issues else "sem_indicio","problemas":issues,"treinou":False,"aviso":"não comprova ausência de vazamento por conteúdo não informado"}}

