"""Typed dimensional expression validator; no eval, no execution or physical certification."""
import ast, math
class Abstain(Exception):pass
class Incompatible(Exception):pass
# length, mass, time, current, temperature, amount, luminous intensity
Z=(0,)*7
U={"1":(Z,1),"m":((1,0,0,0,0,0,0),1),"cm":((1,0,0,0,0,0,0),.01),"mm":((1,0,0,0,0,0,0),.001),"km":((1,0,0,0,0,0,0),1000),"kg":((0,1,0,0,0,0,0),1),"g":((0,1,0,0,0,0,0),.001),"s":((0,0,1,0,0,0,0),1),"ms":((0,0,1,0,0,0,0),.001),"min":((0,0,1,0,0,0,0),60),"h":((0,0,1,0,0,0,0),3600),"A":((0,0,0,1,0,0,0),1),"K":((0,0,0,0,1,0,0),1),"mol":((0,0,0,0,0,1,0),1),"cd":((0,0,0,0,0,0,1),1),"N":((1,1,-2,0,0,0,0),1),"Pa":((-1,1,-2,0,0,0,0),1),"J":((2,1,-2,0,0,0,0),1),"W":((2,1,-3,0,0,0,0),1),"Hz":((0,0,-1,0,0,0,0),1)}
def unit(u):
    if not isinstance(u,str) or u not in U:raise Abstain("unidade_nao_suportada")
    return U[u]
def power(n):
    sign=1
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):sign=-1;n=n.operand
    if not isinstance(n,ast.Constant) or type(n.value) is not int or abs(n.value)>8:raise Abstain("potencia_nao_inteira_ou_limite")
    return sign*n.value
def checked(dim,s):
    if any(abs(x)>16 for x in dim) or not math.isfinite(s) or not 1e-60<=abs(s)<=1e60:raise Abstain("limite_dimensional")
    return dim,s
def walk(n,variables,notes):
    if isinstance(n,ast.Name):
        if n.id not in variables:raise Abstain("variavel_sem_unidade")
        return unit(variables[n.id])
    if isinstance(n,ast.Constant) and type(n.value) in (int,float):
        if not math.isfinite(n.value) or abs(n.value)>1e100:raise Abstain("constante_invalida")
        return Z,1
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):return walk(n.operand,variables,notes)
    if isinstance(n,ast.BinOp):
        a,x=walk(n.left,variables,notes)
        if isinstance(n.op,ast.Pow):
            p=power(n.right);return checked(tuple(v*p for v in a),x**p)
        b,y=walk(n.right,variables,notes)
        if isinstance(n.op,(ast.Add,ast.Sub)):
            if a!=b:raise Incompatible("soma_subtracao_dimensoes_distintas")
            if not math.isclose(x,y,rel_tol=1e-10,abs_tol=0):notes.add("converter_escalas_antes_da_soma")
            return checked(a,x)
        if isinstance(n.op,ast.Mult):return checked(tuple(i+j for i,j in zip(a,b)),x*y)
        if isinstance(n.op,ast.Div):return checked(tuple(i-j for i,j in zip(a,b)),x/y)
    raise Abstain("operacao_nao_suportada")
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    expr=d.get("expressao");vs=d.get("variaveis");target=d.get("esperada")
    if not isinstance(expr,str) or not 1<=len(expr)<=300 or not isinstance(vs,dict) or len(vs)>32 or any(not isinstance(k,str) or not k.isidentifier() or len(k)>32 for k in vs):return {"erro":"entrada"}
    notes=set()
    try:
        tree=ast.parse(expr,mode="eval")
        if sum(1 for _ in ast.walk(tree))>100:raise Abstain("expressao_complexa")
        dim,scale=walk(tree.body,vs,notes);expected,expected_scale=unit(target)
        if dim!=expected:raise Incompatible("resultado_dimensional_incompativel")
        if notes:
            return {"resultado":{"estado":"converter","avisos":sorted(notes),"avaliou_valores":False,"dimensao":list(dim)}}
        factor=scale/expected_scale
        return {"resultado":{"estado":"compatível" if math.isclose(factor,1,rel_tol=1e-10,abs_tol=0) else "converter","fator_para_unidade_esperada":float(format(factor,'.15g')),"avaliou_valores":False,"dimensao":list(dim)}}
    except Incompatible as ex:return {"resultado":{"estado":"incompatível","motivo":str(ex),"avaliou_valores":False}}
    except (Abstain,SyntaxError,OverflowError,ZeroDivisionError,ValueError,RecursionError) as ex:return {"resultado":{"estado":"abstencao","motivo":str(ex) if isinstance(ex,Abstain) else "expressao_invalida","avaliou_valores":False}}

