"""TRAMA PASSIVA: verifica a consistência documental de circuitos passivos."""
import math
from collections import Counter, defaultdict

def calcular(e):
    componentes=e.get("componentes")
    if not isinstance(componentes,list) or not 1<=len(componentes)<=2000:
        raise ValueError("componentes: lista de 1 a 2000 itens")
    regras={"R":"ohm","C":"F","L":"H"}
    refs=Counter()
    redes=defaultdict(list)
    erros=[]
    fichas=[]
    for i,c in enumerate(componentes):
        if not isinstance(c,dict):
            erros.append({"indice":i,"codigo":"item_invalido"});continue
        ref=c.get("ref");tipo=c.get("tipo");v=c.get("valor");u=c.get("unidade");p=c.get("terminais")
        if not isinstance(ref,str) or not ref.strip() or len(ref)>80:
            erros.append({"indice":i,"codigo":"referencia_invalida"});continue
        refs[ref]+=1
        if not isinstance(tipo,str) or tipo not in regras or u!=regras.get(tipo):
            erros.append({"indice":i,"codigo":"tipo_unidade_incompativel"});continue
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0:
            erros.append({"indice":i,"codigo":"valor_invalido"});continue
        if not isinstance(p,list) or len(p)!=2 or any(not isinstance(n,str) or not n.strip() or len(n)>80 for n in p):
            erros.append({"indice":i,"codigo":"terminais_invalidos"});continue
        if p[0]==p[1]:
            erros.append({"indice":i,"codigo":"terminais_na_mesma_rede"})
        for n in p: redes[n].append(ref)
        fichas.append({"ref":ref,"tipo":tipo,"valor":v,"unidade":u,"terminais":p[:]})
    for ref,q in sorted(refs.items()):
        if q>1: erros.append({"ref":ref,"codigo":"referencia_duplicada","quantidade":q})
    avisos=[{"rede":n,"codigo":"terminal_sem_par"} for n,rs in sorted(redes.items()) if len(rs)==1]
    adj=defaultdict(set)
    for n in redes:adj[n]
    for f in fichas:
        a,b=f["terminais"];adj[a].add(b);adj[b].add(a)
    componentes_conexos=[]
    visitados=set()
    for n in sorted(adj):
        if n in visitados:continue
        pilha=[n];visitados.add(n);grupo=[]
        while pilha:
            x=pilha.pop();grupo.append(x)
            for y in sorted(adj[x]):
                if y not in visitados:visitados.add(y);pilha.append(y)
        componentes_conexos.append(sorted(grupo))
    if len(componentes_conexos)>1:avisos.append({"codigo":"ilhas_documentais","quantidade":len(componentes_conexos)})
    return {"consistente":not erros,"erros":erros,"avisos":avisos,"redes":{n:sorted(rs) for n,rs in sorted(redes.items())},"ilhas":componentes_conexos,"componentes_validos":len(fichas)}

def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
