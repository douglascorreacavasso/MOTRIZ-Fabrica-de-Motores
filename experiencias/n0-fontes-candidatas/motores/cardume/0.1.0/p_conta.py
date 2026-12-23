"""Contas escritas em texto, avaliadas sem executar código: só números, variáveis e uma lista fechada de funções."""
import ast, math, operator as op
import numpy as np
_B = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Mod: op.mod, ast.FloorDiv: op.floordiv}
_C = {ast.Lt: op.lt, ast.LtE: op.le, ast.Gt: op.gt, ast.GtE: op.ge, ast.Eq: op.eq, ast.NotEq: op.ne}
NUM = {"sin": np.sin, "cos": np.cos, "exp": lambda x: np.exp(np.minimum(x, 50)), "sqrt": lambda x: np.sqrt(np.maximum(x, 0)), "abs": np.abs, "tanh": np.tanh, "log": lambda x: np.log(np.maximum(x, 1e-12)), "min": np.minimum, "max": np.maximum}
LIS = {"len": len, "sum": sum, "abs": abs, "min": min, "max": max, "sorted": sorted, "round": round, "set": lambda x: sorted(set(x)), "reversed": lambda x: x[::-1], "int": int, "str": str, "lower": lambda s: s.lower(), "upper": lambda s: s.upper(), "strip": lambda s: s.strip()}
def compilar(texto, nomes, funcoes=NUM):
    if not isinstance(texto, str) or not 0 < len(texto) <= 400: raise ValueError("a conta precisa ser um texto de até 400 letras")
    try: a = ast.parse(texto.replace("^", "**"), mode="eval").body
    except SyntaxError: raise ValueError(f"não entendi a conta '{texto}'")
    def ver(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float, str, bool)): return
        if isinstance(n, ast.Name):
            if n.id in nomes or n.id == "pi": return
            raise ValueError(f"'{n.id}' não é uma variável conhecida")
        if isinstance(n, ast.BinOp) and (type(n.op) in _B or isinstance(n.op, ast.Pow)): return ver(n.left), ver(n.right)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd, ast.Not)): return ver(n.operand)
        if isinstance(n, ast.BoolOp): return [ver(x) for x in n.values]
        if isinstance(n, ast.Compare) and all(type(o) in _C for o in n.ops): return [ver(x) for x in [n.left] + n.comparators]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in funcoes and not n.keywords: return [ver(x) for x in n.args]
        if isinstance(n, ast.Subscript) and funcoes is LIS and isinstance(n.slice, (ast.Constant, ast.UnaryOp)): return ver(n.value), ver(n.slice)
        raise ValueError(f"'{ast.unparse(n)}' não é permitido na conta")
    ver(a)
    def av(n, v):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.Name): return math.pi if n.id == "pi" and "pi" not in v else v[n.id]
        if isinstance(n, ast.BinOp):
            x, y = av(n.left, v), av(n.right, v)
            if isinstance(n.op, ast.Pow):
                if np.max(np.abs(y)) > 12: raise ValueError("expoente grande demais")
                return x ** y
            if isinstance(n.op, ast.Mult) and (isinstance(x, (str, list)) or isinstance(y, (str, list))): raise ValueError("não repita lista ou texto")
            return _B[type(n.op)](x, y)
        if isinstance(n, ast.UnaryOp): x = av(n.operand, v); return (not x) if isinstance(n.op, ast.Not) else -x if isinstance(n.op, ast.USub) else x
        if isinstance(n, ast.BoolOp):
            for q in n.values:
                x = av(q, v)
                if isinstance(n.op, ast.And) != bool(x): return x
            return x
        if isinstance(n, ast.Compare):
            e = av(n.left, v)
            for o, c in zip(n.ops, n.comparators):
                d = av(c, v)
                if not _C[type(o)](e, d): return False
                e = d
            return True
        if isinstance(n, ast.Subscript): return av(n.value, v)[av(n.slice, v)]
        return funcoes[n.func.id](*[av(x, v) for x in n.args])
    return lambda v: av(a, v)
