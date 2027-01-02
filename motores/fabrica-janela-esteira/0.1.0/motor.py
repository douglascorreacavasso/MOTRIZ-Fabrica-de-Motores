import math
def number(x):return type(x) in (int,float) and math.isfinite(x) and abs(x)<=1e9
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    v,a,b,ready=[d.get(k) for k in ("velocidade_mm_s","inicio_mm","fim_mm","livre_s")]
    if not all(number(x) for x in (v,a,b,ready)) or not 0<v or not 0<=a<b or ready<0:return {"erro":"geometria/tempo"}
    pieces=d.get("pecas")
    if not isinstance(pieces,list) or not 1<=len(pieces)<=128:return {"erro":"pecas"}
    ids=set()
    for p in pieces:
        if not isinstance(p,dict) or not isinstance(p.get("id"),str) or not p["id"] or p["id"] in ids:return {"erro":"identidade"}
        ids.add(p["id"]); t,dur=p.get("entrada_s"),p.get("duracao_s")
        if not number(t) or not number(dur) or t<0 or dur<=0:return {"erro":"tempo"}
    plan=[];miss=[]
    for p in sorted(pieces,key=lambda p:(p["entrada_s"],p["id"])):
        t0=p["entrada_s"]+a/v;t1=p["entrada_s"]+b/v
        if not math.isfinite(t0) or not math.isfinite(t1) or t1>1e12:return {"erro":"janela fora do escopo"}
        start=max(ready,t0);end=start+p["duracao_s"]
        if end<=t1+1e-9:
            plan.append({"id":p["id"],"inicio_s":round(start,6),"fim_s":round(end,6),"janela_s":[round(t0,6),round(t1,6)]});ready=end
        else:miss.append({"id":p["id"],"janela_s":[round(t0,6),round(t1,6)],"motivo":"duracao excede janela disponivel"})
    return {"resultado":{"agendadas":plan,"perdidas":miss,"livre_s":round(ready,6),"modelo":"FIFO_virtual_velocidade_constante"}}