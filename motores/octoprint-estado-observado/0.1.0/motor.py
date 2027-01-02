def executar(entrada,parametros):
    if not isinstance(entrada,dict):return {"erro":"entrada"}
    d=entrada.get("dados")
    if not isinstance(d,dict):return {"erro":"dados"}
    flags=d.get("flags");state=d.get("state")
    if not isinstance(flags,dict) or not isinstance(state,str):return {"erro":"estado/flags"}
    keys=("operational","printing","paused","pausing","cancelling","error")
    if any(k not in flags or type(flags[k]) is not bool for k in keys):return {"erro":"flags incompletas"}
    phase=state.strip().lower()
    if phase not in ("operational","printing","paused","pausing","cancelling","error","offline","connecting","starting","resuming","finishing"):
        return {"fase":"desconhecida","consistente":False,"motivo":"estado nao reconhecido"}
    conflict=(flags["printing"] and flags["paused"]) or ((flags["printing"] or flags["paused"]) and not flags["operational"]) or (flags["error"] and phase!="error")
    expected={"printing":"printing","paused":"paused","pausing":"pausing","cancelling":"cancelling","error":"error"}
    if phase in expected and not flags[expected[phase]]:conflict=True
    if phase in ("operational","offline") and any(flags[k] for k in keys[1:]):conflict=True
    if phase=="operational" and not flags["operational"]:conflict=True
    if phase=="offline" and flags["operational"]:conflict=True
    return {"fase":phase,"consistente":not conflict,"motivo":"conflito" if conflict else "instantaneo coerente"}
