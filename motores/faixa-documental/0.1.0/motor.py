"""Reconcilia medidas documentadas de objetos civis não críticos."""
import math
def num(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and abs(x)<=1e9
def calcular(e):
    linhas=e.get("medidas")
    if not isinstance(linhas,list) or not 1<=len(linhas)<=5000:raise ValueError("medidas: 1 a 5000 itens")
    itens=[];erros=[];vistos=set()
    for i,x in enumerate(linhas):
        if not isinstance(x,dict):erros.append({"indice":i,"codigo":"item_invalido"});continue
        ident=x.get("id");nom=x.get("nominal_mm");tol=x.get("tolerancia_mm");med=x.get("medido_mm");u=x.get("incerteza_mm");fonte=x.get("fonte")
        if not isinstance(ident,str) or not ident.strip() or len(ident)>100 or not isinstance(fonte,str) or not fonte.strip() or len(fonte)>500 or not all(num(y) for y in (nom,tol,med,u)) or min(nom,tol,med,u)<0 or tol>nom:
            erros.append({"indice":i,"codigo":"dados_invalidos"});continue
        if ident in vistos:erros.append({"indice":i,"codigo":"id_duplicado"});continue
        vistos.add(ident)
        baixo,alto=nom-tol,nom+tol
        obs_baixo,obs_alto=med-u,med+u
        # Conformidade documental: intervalo completo dentro/fora, caso contrário indeterminado
        eps=4*max(math.ulp(float(a)) for a in (nom,tol,med,u,baixo,alto,obs_baixo,obs_alto))
        if obs_baixo>=baixo-eps and obs_alto<=alto+eps:estado="dentro"
        elif obs_alto<baixo-eps or obs_baixo>alto+eps:estado="fora"
        else:estado="indeterminado"
        itens.append({"id":ident,"fonte":fonte,"faixa_mm":[baixo,alto],"observado_mm":[obs_baixo,obs_alto],"estado":estado})
    resumo={s:sum(x["estado"]==s for x in itens) for s in ("dentro","fora","indeterminado")}
    return {"valido":not erros,"erros":erros,"itens":itens,"resumo":resumo,"todos_dentro":not erros and resumo["dentro"]==len(linhas)}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
