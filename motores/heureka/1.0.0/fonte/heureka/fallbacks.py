"""Fallbacks numéricos explícitos, sem alegar execução de motores externos."""
import numpy as np

def fit(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float)
    if x.ndim!=2 or y.ndim not in (1,2) or len(x)!=len(y) or not np.isfinite(x).all() or not np.isfinite(y).all() or np.linalg.matrix_rank(x)!=x.shape[1]:
        raise ValueError("Dados inválidos ou desenho sem posto completo")
    return np.linalg.lstsq(x,y,rcond=None)[0]

def polynomial(t,y):
    t=np.asarray(t,float)
    return {"engine":"numpy-polynomial","coefficients":fit(np.column_stack([t**0,t,t*t]),y).tolist()}

def dynamic(states,derivatives):
    x,y=np.asarray(states,float).T
    return {"engine":"numpy-library","terms":["1","x","y","x²","xy","y²"],"coefficients":fit(np.column_stack([x**0,x,y,x*x,x*y,y*y]),derivatives).tolist()}

def adjusted(t,z,y):
    t,z=np.asarray(t,float),np.asarray(z,float)
    c=fit(np.column_stack([t**0,t,z]),y)
    return {"engine":"numpy-OLS","effect":float(c[1]),"limitation":"Ajuste condicionado a confundidores medidos e pressupostos causais explícitos."}
