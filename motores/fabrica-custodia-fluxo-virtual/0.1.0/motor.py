def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    cap,owner,events=[d.get(k) for k in ("capacidades","posse_inicial","eventos")]
    if not isinstance(cap,dict) or not 1<=len(cap)<=32 or any(not isinstance(k,str) or not k or type(v) is not int or not 1<=v<=128 for k,v in cap.items()):return {"erro":"capacidade"}
    if not isinstance(owner,dict) or len(owner)>128 or any(not isinstance(k,str) or not k or not isinstance(v,str) or v not in cap for k,v in owner.items()):return {"erro":"posse"}
    if any(sum(v==k for v in owner.values())>n for k,n in cap.items()):return {"erro":"ocupacao inicial"}
    if not isinstance(events,list) or len(events)>256:return {"erro":"eventos"}
    owner=dict(owner);ok=[];bad=[];last=-1
    for i,e in enumerate(events):
        if not isinstance(e,dict) or type(e.get("tempo")) is not int or not 0<=e["tempo"]<=100000000 or any(not isinstance(e.get(k),str) or not e[k] for k in ("peca","de","para")):return {"erro":"evento malformado"}
        reason=None
        if e["tempo"]<last:reason="cronologia"
        else:
            last=e["tempo"]
            if e["de"] not in cap or e["para"] not in cap or e["de"]==e["para"]:reason="recurso invalido"
            elif owner.get(e["peca"])!=e["de"]:reason="posse divergente"
            elif sum(v==e["para"] for v in owner.values())>=cap[e["para"]]:reason="capacidade excedida"
        if reason:bad.append({"indice":i,"peca":e["peca"],"motivo":reason});continue
        owner[e["peca"]]=e["para"];ok.append(i)
    return {"resultado":{"aceitos":ok,"rejeitados":bad,"posse_final":owner,"ocupacao":{k:sum(v==k for v in owner.values()) for k in sorted(cap)},"escopo":"auditoria_virtual_sem_acionamento"}}