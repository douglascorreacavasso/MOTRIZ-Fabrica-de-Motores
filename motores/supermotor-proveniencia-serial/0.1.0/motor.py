import hashlib,json
import estagio_detector as D
import estagio_reconciliacao as R
import estagio_qualificacao as Q
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    try:
        if len(json.dumps(d,ensure_ascii=False))>2000000:return {"erro":"entrada_excede_limite"}
    except (TypeError,ValueError):return {"erro":"dados"}
    trace=[]
    def stage(nome,mod,x):
        y=mod.executar(x,{})
        trace.append({"estagio":nome,"entrada_sha256":digest(x),"saida_sha256":digest(y),"ok":"erro" not in y})
        if "erro" in y:raise ValueError("falha_"+nome)
        return y["resultado"]
    try:
        z=stage("detectar",D,{"dados":d})
        if z["rota"]=="abster":return {"resultado":{"estado":"abstencao","motivo":z["motivo"],"decisoes":[],"rastreio":trace,"autoativacao":False}}
        r=stage("reconciliar",R,{"dados":z["dados"]})
        q=stage("qualificar",Q,{"dados":{"registros":r["registros"],"evidencias":d.get("evidencias",{})}})
        return {"resultado":{"estado":"revisao","decisoes":q["decisoes"],"rastreio":trace,"autoativacao":False,"certificacao":q["certificacao"]}}
    except (ValueError,KeyError,TypeError,OverflowError):
        return {"resultado":{"estado":"falha_sem_efeitos","decisoes":[],"rastreio":trace,"autoativacao":False}}