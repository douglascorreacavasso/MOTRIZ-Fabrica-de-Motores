"""Auditoria de completude de documentação técnica civil sem ler arquivos."""
import re
def txt(x,n=200):return isinstance(x,str) and bool(x.strip()) and len(x)<=n
def calcular(e):
    requisitos=e.get("requisitos");registros=e.get("evidencias")
    if not isinstance(requisitos,list) or not isinstance(registros,list) or not 1<=len(requisitos)<=5000 or len(registros)>20000:
        raise ValueError("requisitos: 1 a 5000; evidencias: até 20000")
    req={};ev={};erros=[]
    for i,r in enumerate(requisitos):
        if not isinstance(r,dict) or not txt(r.get("id")) or not txt(r.get("descricao")):
            erros.append({"indice":i,"codigo":"requisito_invalido"});continue
        k=r["id"]
        if k in req:erros.append({"indice":i,"codigo":"requisito_duplicado"});continue
        req[k]=r["descricao"];ev[k]=[]
    hashes={}
    for i,r in enumerate(registros):
        if not isinstance(r,dict) or not txt(r.get("id")) or not txt(r.get("requisito")) or not txt(r.get("origem"),1000) or not isinstance(r.get("sha256"),str) or re.fullmatch("[0-9A-Fa-f]{64}",r["sha256"]) is None:
            erros.append({"indice":i,"codigo":"evidencia_invalida"});continue
        k=r["requisito"];h=r["sha256"].lower()
        if k not in req:erros.append({"indice":i,"codigo":"requisito_desconhecido"});continue
        identificador=r["id"]
        if identificador in hashes:erros.append({"indice":i,"codigo":"evidencia_duplicada"});continue
        hashes[identificador]=h
        ev[k].append({"id":identificador,"origem":r["origem"],"sha256":h})
    resultado=[{"id":k,"descricao":v,"evidencias":sorted(ev[k],key=lambda z:z["id"]),"documentado":bool(ev[k])} for k,v in sorted(req.items())]
    faltantes=[r["id"] for r in resultado if not r["documentado"]]
    return {"completo":not erros and not faltantes,"erros":erros,"requisitos":resultado,"faltantes":faltantes,"cobertura":round((len(req)-len(faltantes))/len(req),6) if req else 0}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
