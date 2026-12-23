"""Cold extraction: numeric expression IR for explicitly supplied own-source snippets.

No import, eval, exec, file reads, subprocess, network, or dynamic calls. A candidate
does not imply equivalence to arbitrary Python; floats and bounded domains only.
"""
import ast
import hashlib
import json
import math
import operator
import random
import unittest

MAX_SOURCE = 8192
MAX_NODES = 128
MAX_DEPTH = 24
LIMIT = 1e12
OPS = {ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul", ast.Div: "div"}
ARITH = {"add": operator.add, "sub": operator.sub, "mul": operator.mul, "div": operator.truediv}

def number(value):
    if type(value) not in (int, float):
        raise ValueError("numeric scalar required")
    if abs(value) > LIMIT:
        raise ValueError("outside numeric bound")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("nonfinite value")
    return result

def lower(source, name):
    if type(source) is not str or len(source) > MAX_SOURCE:
        raise ValueError("source bound")
    if type(name) is not str or not name.isidentifier():
        raise ValueError("function identifier required")
    try:
        tree = ast.parse(source)
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError("unsupported source") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ValueError("AST node bound")
    # Every top-level statement must be the one explicitly requested function.
    # No imports, globals, annotations, decorators, defaults, executable statements.
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("one function only")
    f = tree.body[0]
    if f.name != name or f.decorator_list or f.returns or f.type_comment or getattr(f, "type_params", []):
        raise ValueError("function definition rejected")
    args = f.args
    parameters = args.posonlyargs + args.args
    names = [p.arg for p in parameters]
    if not 1 <= len(names) <= 3 or len(set(names)) != len(names) or any(p.annotation for p in parameters):
        raise ValueError("simple positional scalar arguments only")
    if args.defaults or args.kwonlyargs or args.vararg or args.kwarg:
        raise ValueError("defaults and variadic arguments rejected")
    body = f.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and type(body[0].value.value) is str:
        body = body[1:]
    if len(body) != 1 or not isinstance(body[0], ast.Return) or body[0].value is None:
        raise ValueError("one numeric return only")
    def walk(node, depth):
        if depth > MAX_DEPTH:
            raise ValueError("expression depth bound")
        if isinstance(node, ast.Constant):
            return ["constant", number(node.value)]
        if isinstance(node, ast.Name) and node.id in names:
            return ["input", names.index(node.id)]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            return ["pos" if isinstance(node.op, ast.UAdd) else "neg", walk(node.operand, depth+1)]
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return [OPS[type(node.op)], walk(node.left, depth+1), walk(node.right, depth+1)]
        raise ValueError("operation not in allow-list")
    return {"schema":"motriz.numeric-ir/1", "source_sha256":hashlib.sha256(source.encode("utf-8")).hexdigest(),
            "arity": len(names), "inputs": names, "expr":walk(body[0].value, 0), "status":"candidate_not_activated"}

def evaluate(ir, values):
    if type(ir) is not dict or ir.get("schema") != "motriz.numeric-ir/1" or ir.get("status") != "candidate_not_activated":
        raise ValueError("invalid IR schema")
    arity = ir.get("arity")
    if type(arity) is not int or not 1 <= arity <= 3 or type(values) is not list or len(values) != arity:
        raise ValueError("invalid input arity")
    values = list(map(number, values))
    visited = 0
    def run(node, depth):
        nonlocal visited
        visited += 1
        if visited > MAX_NODES or depth > MAX_DEPTH or type(node) is not list or not node or type(node[0]) is not str:
            raise ValueError("invalid or excessive IR")
        tag = node[0]
        if tag == "constant" and len(node) == 2:
            return number(node[1])
        if tag == "input" and len(node) == 2 and type(node[1]) is int and 0 <= node[1] < arity:
            return values[node[1]]
        if tag in ("pos", "neg") and len(node) == 2:
            v = run(node[1], depth+1)
            return number(v if tag == "pos" else -v)
        if tag in ARITH and len(node) == 3:
            l,r=run(node[1],depth+1),run(node[2],depth+1)
            if tag == "div" and r == 0:
                raise ValueError("division by zero")
            return number(ARITH[tag](l,r))
        raise ValueError("unknown or malformed IR node")
    return run(ir.get("expr"), 0)

class Tests(unittest.TestCase):
    def ok(self, source, name, values, expected):
        ir=lower(source,name)
        self.assertEqual(ir["status"],"candidate_not_activated")
        self.assertAlmostEqual(evaluate(json.loads(json.dumps(ir)),values),expected)
    def test_arithmetic(self):
        self.ok("def f(a,b,c):\\n return (a+b)*c/2".replace("\\n","\n"),"f",[2,4,3],9)
    def test_positional_and_docstring(self):
        self.ok('def f(a,/,b):\n "doc"\n return -a + b',"f",[3,5],2)
    def test_injected_globals(self):
        for s in ["import os\ndef f(x): return x", "open('bad','w')\ndef f(x): return x", "def f(x): return global_value+x"]:
            with self.subTest(s=s), self.assertRaises(ValueError): lower(s,"f")
    def test_calls_and_attributes(self):
        for expr in ["__import__('os')","x.__class__","abs(x)","[x][0]","x**2","[v for v in [x]]"]:
            with self.subTest(expr=expr), self.assertRaises(ValueError): lower("def f(x): return "+expr,"f")
    def test_default_annotation_decorator(self):
        for s in ["def f(x=7): return x","def f(x:int): return x","@decorator\ndef f(x): return x","def f(*x): return 0","def f(x):\n x=2\n return x"]:
            with self.subTest(s=s), self.assertRaises(ValueError): lower(s,"f")
    def test_domain(self):
        ir=lower("def f(a,b): return a/b","f")
        for values in [[1,0],[1],[True,1],[float("nan"),1],[LIMIT*2,1],["1",2]]:
            with self.subTest(values=values), self.assertRaises(ValueError): evaluate(ir,values)
    def test_overflow(self):
        with self.assertRaises(ValueError): evaluate(lower("def f(a):return a*a","f"),[LIMIT])
    def test_forged_ir(self):
        ir=lower("def f(x):return x","f")
        for expr in [["exec","bad"],["input",-1],["input",True],["constant",float("inf")],["add",["constant",1]],["div",["input",0],["constant",0]]]:
            with self.subTest(expr=expr), self.assertRaises(ValueError): evaluate(dict(ir,expr=expr),[1])
    def test_bounded(self):
        with self.assertRaises(ValueError): lower("def f(a): return "+"1+"*8192+"a","f")
        with self.assertRaises(ValueError): lower("def f(a): return "+"1+"*250+"a","f")
        ir=lower("def f(x): return x","f"); x=["input",0]
        for _ in range(MAX_DEPTH+5): x=["neg",x]
        with self.assertRaises(ValueError): evaluate(dict(ir,expr=x),[1])
    def test_reproducibility(self):
        source="def f(a,b,c):return (a+b)*c/2"
        ir=lower(source,"f")
        self.assertEqual(ir,lower(source,"f"))
        rng=random.Random(6151)
        for _ in range(500):
            a,b,c=[rng.uniform(-10,10) for _ in range(3)]
            self.assertAlmostEqual(evaluate(ir,[a,b,c]),(a+b)*c/2,places=12)
if __name__ == "__main__":
    unittest.main(verbosity=2)
