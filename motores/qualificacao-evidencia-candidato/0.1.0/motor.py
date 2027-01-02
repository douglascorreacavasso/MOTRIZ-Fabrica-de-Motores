import math
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    regs=d.get("registros");ev=d.get("evidencias")
    if not isinstance(regs,list) or len(regs)>6000 or not isinstance(ev,dict) or len(ev)>6000:return {"erro":"limites"}
    out=[];seen=set()
    for r in regs:
        if not isinstance(r,dict):return {"erro":"registro"}
        s,v,st=r.get("slug"),r.get("versao"),r.get("estado")
        if not isinstance(s,str) or not isinstance(v,str) or len(s)>80 or len(v)>20 or st not in ("conflito","sincronizado","registro_ausente","pacote_ausente","publicacao_ausente"):return {"erro":"registro"}
        key=s+"@"+v
        if key in seen:return {"erro":"duplicado"}
        seen.add(key);e=ev.get(key,{})
        if st=="conflito":decision="bloqueado_conflito"
        elif st=="sincronizado":decision="sem_acao"
        elif st=="pacote_ausente":decision="recuperacao_manual"
        else:
            safe=isinstance(e,dict) and e.get("origem_confirmada") is True and e.get("hash_verificado") is True and e.get("gates_ok")==6 and e.get("gates_total")==6 and type(e.get("gates_ok")) is int and e.get("runtime")=="aprovado"
            b,q=(e.get("baseline"),e.get("candidato")) if isinstance(e,dict) else (None,None)
            measured=all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=1 for x in (b,q))
            n=e.get("casos_independentes") if isinstance(e,dict) else None
            decision="candidato_revisao_humana" if safe and measured and q>=b and type(n) is int and 1<=n<=100000 else "pendente_evidencia"
        out.append({"slug":s,"versao":v,"decisao":decision})
    return {"resultado":{"decisoes":out,"certificacao":"evidencia_declarada_nao_homologacao","autoativacao":False}}