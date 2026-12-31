"""PEÇAS RASTREÁVEIS: reconciliação de inventário documental para oficina civil."""
from collections import Counter
def texto(x):return isinstance(x,str) and bool(x.strip()) and len(x)<=160
def qtd(x):return isinstance(x,int) and not isinstance(x,bool) and 0<=x<=100000
def calcular(e):
    ficha=e.get("ficha");lista=e.get("inventario")
    if not isinstance(ficha,list) or not isinstance(lista,list) or len(ficha)>5000 or len(lista)>5000:
        raise ValueError("ficha e inventario precisam ser listas de até 5000 linhas")
    erros=[];esperado={};real=Counter()
    for i,x in enumerate(ficha):
        if not isinstance(x,dict) or not texto(x.get("id")) or not qtd(x.get("quantidade")) or not x["quantidade"]:
            erros.append({"ficha":i,"codigo":"linha_invalida"});continue
        ident=x["id"]
        if ident in esperado:erros.append({"ficha":i,"codigo":"id_duplicado"});continue
        esperado[ident]=x["quantidade"]
        if not texto(x.get("descricao")) or not texto(x.get("fonte")):
            erros.append({"ficha":i,"codigo":"documentacao_incompleta"})
    for i,x in enumerate(lista):
        if not isinstance(x,dict) or not texto(x.get("id")) or not qtd(x.get("quantidade")):
            erros.append({"inventario":i,"codigo":"linha_invalida"});continue
        real[x["id"]]+=x["quantidade"]
    reconciliacao=[]
    for ident in sorted(set(esperado)|set(real)):
        req=esperado.get(ident,0);tem=real[ident]
        reconciliacao.append({"id":ident,"previsto":req,"inventario":tem,"faltam":max(0,req-tem),"sobram":max(0,tem-req),"na_ficha":ident in esperado})
    return {"consistente":not erros and all(not x["faltam"] and not x["sobram"] for x in reconciliacao),"erros":erros,"pecas":reconciliacao,"tipos_documentados":len(esperado),"faltam_total":sum(x["faltam"] for x in reconciliacao),"sobram_total":sum(x["sobram"] for x in reconciliacao)}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
