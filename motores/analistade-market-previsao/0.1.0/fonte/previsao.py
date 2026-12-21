"""Previsão exploratória de cliques diários, com backtest cronológico."""
from datetime import date, timedelta
from statistics import mean
from .campanhas import digest, texto

def prever(d):
    if not isinstance(d,dict): raise ValueError("Pedido inválido.")
    natureza=d.get("natureza")
    if natureza not in ("demonstrativo","proprio_autorizado"): raise ValueError("Declare a natureza dos dados.")
    escopo=texto(d,"escopo")
    horizonte=d.get("horizonte",7)
    if type(horizonte) is not int or not 1<=horizonte<=30: raise ValueError("Horizonte de 1 a 30 dias.")
    obs=d.get("observacoes")
    if not isinstance(obs,list) or not 1<=len(obs)<=366: raise ValueError("Informe 1 a 366 dias.")
    dias={}
    for r in obs:
        if not isinstance(r,dict): raise ValueError("Observação inválida.")
        dia=date.fromisoformat(texto(r,"dia"))
        v=r.get("cliques")
        if v is not None and (type(v) is not int or not 0<=v<=10**12): raise ValueError("Cliques inválidos.")
        if dia in dias: raise ValueError("Dia duplicado.")
        dias[dia]=v
    keys=sorted(dias)
    completo=all(dias[k] is not None for k in keys) and (keys[-1]-keys[0]).days+1==len(keys)
    out=dict(tipo="ForecastReport",schema_version="1.0",natureza=natureza,escopo=escopo,
             inicio=keys[0].isoformat(),fim=keys[-1].isoformat(),dias=len(keys),horizonte=horizonte,
             estado="dados_insuficientes",previsao=[],backtest=None,
             limite="Estimativa exploratória condicional à continuidade do cenário; não é causal, não garante resultados e não fornece intervalo probabilístico.")
    if completo and len(keys)>=28:
        ys=[dias[k] for k in keys]
        funcs={"ultimo":lambda h: h[-1],"media_7":lambda h:mean(h[-7:]),
               "mesmo_dia_semana":lambda h:h[-7]}
        # Últimos 14 dias, seleção por MAE, sem usar o futuro em cada previsão.
        erros={name:mean(abs(fn(ys[:i])-ys[i]) for i in range(len(ys)-14,len(ys))) for name,fn in funcs.items()}
        escolhido=min(erros,key=lambda name:(erros[name],name))
        h=ys[:]
        for i in range(1,horizonte+1):
            v=funcs[escolhido](h)
            h.append(v)
            out["previsao"].append(dict(dia=(keys[-1]+timedelta(days=i)).isoformat(),cliques_estimados=round(v,2)))
        out["estado"]="exploratorio"
        out["backtest"]=dict(mae=erros,metodo=escolhido,dias_validacao=14,
                             limite="MAE de seleção de modelos em previsões de um passo; não é avaliação independente do modelo escolhido nem erro de múltiplos passos.")
    elif not completo:
        out["estado"]="lacunas_ou_dados_ausentes"
    out["report_id"]=digest(out)
    return out
