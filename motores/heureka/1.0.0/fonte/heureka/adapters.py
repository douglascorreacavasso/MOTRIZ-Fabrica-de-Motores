"""Adaptadores opcionais; nenhuma instalação ou execução automática."""
import importlib.util

def availability():
    from .native_runtime import bundled_info
    info=bundled_info()
    if info:
        return {name:bool(info['versions'].get(name)) for name in ('pysr','dowhy','pysindy')}
    return {name:importlib.util.find_spec(name) is not None for name in ("pysr","dowhy","pysindy")}

def symbolic(x,y,iterations=20):
    if not 1<=iterations<=100: raise ValueError("Limite de iterações")
    from pysr import PySRRegressor
    model=PySRRegressor(niterations=iterations,binary_operators=["+","-","*"],unary_operators=[],random_state=42,parallelism="serial",deterministic=True, verbosity=0, progress=False, temp_equation_file=True)
    model.fit(x,y)
    return model

def causal(data,treatment,outcome,graph):
    if not graph: raise ValueError("Grafo causal explícito obrigatório")
    from dowhy import CausalModel
    model=CausalModel(data=data,treatment=treatment,outcome=outcome,graph=graph)
    estimand=model.identify_effect(proceed_when_unidentifiable=False)
    estimate=model.estimate_effect(estimand,method_name="backdoor.linear_regression")
    return {"estimate":float(estimate.value),"assumptions":str(estimand),"limitation":"Condicional às hipóteses de identificação; refutação adicional necessária"}

def dynamics(x,t):
    import pysindy as ps
    model=ps.SINDy()
    model.fit(x,t=t)
    return model.equations()
