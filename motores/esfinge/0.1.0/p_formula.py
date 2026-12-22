"""Peças de fabricade-formula-engine: _fit, evaluate, metrics."""
from __future__ import annotations

import ast, math, re, keyword

import numpy as np

FUN={'sin':np.sin,'cos':np.cos,'exp':np.exp,'log':np.log,'sqrt':np.sqrt,'abs':np.abs,'tanh':np.tanh}

OPS={ast.Add:np.add,ast.Sub:np.subtract,ast.Mult:np.multiply,ast.Div:np.divide,ast.Pow:np.power}

NAME=re.compile(r'^[A-Za-z][A-Za-z0-9_]{0,31}$')

MAX_ROWS=20000

def names_ok(names):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=8 or any(not isinstance(n,str) or not NAME.fullmatch(n) or keyword.iskeyword(n) or n in FUN or n=='pi' for n in names) or len(set(names))!=len(names): raise ValueError('Variáveis inválidas (1 a 8, nomes ASCII únicos).')

def compile_expr(expr,names):
    names_ok(names)
    names=tuple(names)
    if not isinstance(expr,str) or len(expr)>8192: raise ValueError('Expressão demasiado longa.')
    try: tree=ast.parse(expr,mode='eval')
    except (SyntaxError,RecursionError) as e: raise ValueError('Sintaxe inválida.') from e
    if sum(1 for _ in ast.walk(tree))>512: raise ValueError('Expressão demasiado complexa.')
    def walk(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int):
            try: v=float(n.value)
            except OverflowError: raise ValueError('Constante excessiva.')
            if not math.isfinite(v): raise ValueError('Constante não finita.')
            return lambda env: v
        if isinstance(n,ast.Name) and n.id in (*names,'pi'): return lambda env: np.pi if n.id=='pi' else env[n.id]
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            a,b=walk(n.left),walk(n.right); op=OPS[type(n.op)]; return lambda env: op(a(env),b(env))
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):
            a=walk(n.operand); sign=1 if isinstance(n.op,ast.UAdd) else -1; return lambda env: sign*a(env)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in FUN and len(n.args)==1 and not n.keywords:
            f=FUN[n.func.id]; a=walk(n.args[0]); return lambda env: f(a(env))
        raise ValueError('Operação não permitida.')
    fn=walk(tree.body)
    def evaluate(X):
        X=np.asarray(X,dtype=float)
        if X.ndim!=2 or X.shape[1]!=len(names) or len(X)>MAX_ROWS or not np.isfinite(X).all(): raise ValueError('Matriz inválida.')
        with np.errstate(all='ignore'):
            return np.broadcast_to(np.asarray(fn(dict(zip(names,X.T))),dtype=float),(len(X),)).copy()
    return evaluate

def evaluate(expr,names,X): return compile_expr(expr,names)(X)

def within(p,y,atol,rtol):
    p,y=np.asarray(p,float),np.asarray(y,float)
    with np.errstate(all="ignore"):
        scale=np.maximum(np.maximum(np.abs(p),np.abs(y)),np.maximum(atol,np.finfo(float).tiny))
        err=np.abs(p-y); tol=atol+rtol*np.abs(y)
        direct=np.isfinite(err)&np.isfinite(tol)
        return np.isfinite(p)&np.where(direct,err<=tol,np.abs(p/scale-y/scale)<=atol/scale+rtol*(np.abs(y)/scale))

def metrics(p,y,atol=1e-6,rtol=1e-5):
    p,y=np.asarray(p,float),np.asarray(y,float)
    if p.ndim!=1 or p.shape!=y.shape or not p.size or not np.isfinite(y).all() or not all(math.isfinite(v) and v>=0 for v in (atol,rtol)): raise ValueError('Métricas: dados incompatíveis.')
    with np.errstate(all='ignore'):
        err=np.abs(p-y); good=within(p,y,atol,rtol); finite=err[np.isfinite(err)]; mae=float(np.mean(finite)) if len(finite)==len(err) else None
    return {'acerto':float(good.mean()),'mae':mae if mae is None or math.isfinite(mae) else None,'n':len(y),'invalidos':int((~np.isfinite(p)).sum())}

def _fit(terms,names,X,y):
    try:
        A=np.column_stack([evaluate(t,names,X) for t in terms]);
        if not np.isfinite(A).all() or len(X)<2*len(terms): return None
        scale=np.maximum(np.max(np.abs(A),axis=0),1e-300); B=A/scale
        if np.linalg.matrix_rank(B)<len(terms): return None
        c=np.linalg.lstsq(B,y,rcond=None)[0]/scale
        if not np.isfinite(c).all(): return None
        # Eliminar só coeficientes cuja contribuição no treino é desprezível.
        threshold=max(float(np.max(np.abs(y))),1e-300)*1e-12
        pieces=[f'({float(v):.17g})*({t})' for v,t,s in zip(c,terms,scale) if abs(v)*s>threshold]
        return '+'.join(pieces) or '0'
    except (ValueError,np.linalg.LinAlgError,FloatingPointError,OverflowError): return None
