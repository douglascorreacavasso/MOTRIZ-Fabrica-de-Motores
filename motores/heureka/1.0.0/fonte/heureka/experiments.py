"""Experimentos preditivos com separação temporal e refutação explícita."""
import math
import statistics
from .core import compare

def investigate(x,y,seed=0):
    x,y=list(map(float,x)),list(map(float,y))
    if len(x)!=len(y) or len(x)<12 or not all(math.isfinite(v) for v in x+y):
        raise ValueError("São necessárias ao menos 12 observações finitas pareadas")
    n=len(x)*3//4
    a,b=x[:n],y[:n]
    mx,my=statistics.mean(a),statistics.mean(b)
    den=sum((v-mx)**2 for v in a)
    if den<=0: raise ValueError("Variável explicativa constante")
    slope=sum((u-mx)*(v-my) for u,v in zip(a,b))/den
    intercept=my-slope*mx
    predictions={"constante":[my]*len(x[n:]),"linear":[intercept+slope*v for v in x[n:]]}
    result=compare(y[n:],predictions)
    return {"protocol":{"split":"ordered_75_25","train_n":n,"seed":seed},
            "coefficients":{"intercept":intercept,"slope":slope},
            "observed":y[n:],"candidates":predictions,"result":result,
            "refutation":{"beats_baseline":result["rmse"]["linear"]<result["rmse"]["constante"],
            "scope":"Teste preditivo, não causal; sem teste de significância"}}
