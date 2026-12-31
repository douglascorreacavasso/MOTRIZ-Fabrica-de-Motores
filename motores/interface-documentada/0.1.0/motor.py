"""Audita documentação de interfaces civis de software, não interfaces físicas."""
TIPOS={"texto","numero","inteiro","booleano","lista","objeto","qualquer"}
def txt(x,n=500):return isinstance(x,str) and bool(x.strip()) and len(x)<=n
def calcular(e):
    contrato=e.get("contrato");docs=e.get("documentacao")
    if not isinstance(contrato,list) or not isinstance(docs,list) or not 1<=len(contrato)<=10000 or len(docs)>10000:
        raise ValueError("contrato: 1 a 10000 registros; documentacao: até 10000")
    erros=[]
    def index(rows,tag):
        out={}
        for i,r in enumerate(rows):
            if not isinstance(r,dict) or not txt(r.get("interface"),100) or not txt(r.get("campo"),100) or not isinstance(r.get("tipo"),str) or r["tipo"] not in TIPOS or not isinstance(r.get("obrigatorio"),bool):
                erros.append({"origem":tag,"indice":i,"codigo":"linha_invalida"});continue
            k=(r["interface"],r["campo"])
            if k in out:erros.append({"origem":tag,"indice":i,"codigo":"campo_duplicado"});continue
            out[k]=r
        return out
    a,b=index(contrato,"contrato"),index(docs,"documentacao")
    dif=[]
    for k in sorted(a.keys()|b.keys()):
        x,y=a.get(k),b.get(k)
        if not x:st="extra"
        elif not y:st="ausente"
        elif (x["tipo"],x["obrigatorio"])!=(y["tipo"],y["obrigatorio"]):st="divergente"
        elif not txt(y.get("descricao")) or not txt(y.get("exemplo")):st="incompleto"
        else:st="documentado"
        dif.append({"interface":k[0],"campo":k[1],"estado":st})
    n=sum(x["estado"]=="documentado" for x in dif)
    return {"completo":not erros and n==len(a)==len(dif),"erros":erros,"campos":dif,"cobertura":round(n/len(a),6) if a else 0}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
