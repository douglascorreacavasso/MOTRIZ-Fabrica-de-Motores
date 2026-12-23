"""CARRASCO: Tenta quebrar uma regra e mostra o menor caso em que ela falha."""
import numpy as np
from p_util import num
from p_conta import compilar, LIS
TIPOS = {"inteiro", "numero", "texto", "lista_inteiros", "lista_numeros", "lista_textos", "sim_nao"}
CH = "ab zA09-,.;\n'\"<é☃"
def nascer(t, r, f, tam):
    m = 1 + int(tam * 100); lo, hi = f.get("min"), f.get("max")
    if t == "sim_nao": return bool(r.random() < .5)
    if t in ("inteiro", "numero"):
        u = r.random(); a, b = lo if lo is not None else -(10 ** 6), hi if hi is not None else 10 ** 6; v = [0, 1, -1, 2, a, b, 255, 256][r.integers(8)] if u < .3 else int(r.integers(-m, m + 1)) if u < .8 else int(r.integers(int(a), int(b) + 1)); v = v if t == "inteiro" or r.random() < .3 else v + float(np.round(r.normal(), int(r.integers(0, 6)))); return type(v)(min(max(v, a), b))
    n = int(min(r.integers(0, 2 + int(tam * 12)), f.get("tamanho_max", 30)))
    if t == "texto": return "".join(CH[r.integers(len(CH))] for _ in range(n))
    s = t[6:]; s = dict(inteiros="inteiro", numeros="numero", textos="texto")[s]; L = [nascer(s, r, {k: v for k, v in f.items() if k != "tamanho_max"}, tam) for _ in range(n)]
    if n > 1 and r.random() < .4: L[r.integers(n)] = L[r.integers(n)]
    return sorted(L) if r.random() < .15 else L
def menores(v, f):
    """Versões mais simples do mesmo valor, da mais simples para a menos."""
    lo, hi = f.get("min"), f.get("max")
    if isinstance(v, bool): return [False] if v else []
    if isinstance(v, (int, float)):
        a = min(max(0, lo if lo is not None else 0), hi if hi is not None else 0) if lo is not None or hi is not None else 0; c = [a]
        if v < 0: c.append(-v)
        if isinstance(v, float): c += [float(int(v)), round(v, 1), round(v, 2)]
        d = v - a; k = 2
        while abs(d) / k >= 1 and k < 2 ** 40: c.append(v - (int(d / k) if isinstance(v, int) else d / k)); k *= 2
        if abs(d) >= 1: c.append(v - (1 if d > 0 else -1))
        return [type(v)(x) for x in c if x != v and (lo is None or x >= lo) and (hi is None or x <= hi) and (abs(x - a) < abs(d) or x == -v)]
    n = len(v); c = [v[:0]] if n else []; k = n // 2
    while k: c += [v[:i] + v[i + k:] for i in range(0, n, k)]; k //= 2
    if isinstance(v, str): c += [v[:i] + "a" + v[i + 1:] for i in range(n) if v[i] != "a"]
    else: c += [v[:i] + [x] + v[i + 1:] for i in range(n) for x in menores(v[i], {k: q for k, q in f.items() if k != "tamanho_max"})[:8]] + ([sorted(v)] if n > 1 and sorted(v) != v else []) + [[x if y == q else y for y in v] for q in {repr(z): z for z in v}.values() if v.count(q) > 1 for x in menores(q, f)[:6]]
    return [x for x in c if x != v]
def complicado(e): f = lambda v: (1 + v,) if isinstance(v, bool) else (abs(v) * (1 if v >= 0 else 1.5) + (.5 if v != int(v) else 0),) if isinstance(v, (int, float)) else (len(v) * 1e6 + sum(f(x)[0] if not isinstance(x, str) or len(x) > 1 else (x != "a") for x in v),); return tuple(sorted((f(v)[0] for v in e.values()), reverse=True))
def cacar(prova, tipos, faixas, tentativas, rng):
    """Procura uma entrada que quebre a regra; quando acha, encolhe até a menor que ainda quebra."""
    n = 0; val = 0
    for i in range(tentativas * 5):
        if val >= tentativas: break
        n += 1; e = {k: nascer(t, rng, faixas.get(k, {}), min(1, (i + 1) / max(20, tentativas // 2))) for k, t in tipos.items()}; r = prova(e)
        if r is None: continue
        val += 1
        if r is True: continue
        o = e; pas = 0; vis = set(); mud = True
        while mud and pas < 3000:
            mud = False
            for k in e:
                for v in menores(e[k], faixas.get(k, {})):
                    c = dict(e, **{k: v}); q = repr(c)
                    if q in vis: continue
                    vis.add(q); pas += 1; x = prova(c)
                    if x is not None and x is not True: e = c; r = x; mud = True; break
            if not mud:  # duas entradas ligadas: diminui juntas
                ks = [k for k in e if isinstance(e[k], int) and not isinstance(e[k], bool)]
                for a in range(len(ks)):
                    for b in range(a + 1, len(ks)):
                        c = dict(e); s = 1 if c[ks[a]] > 0 else -1; z = 1 if c[ks[b]] > 0 else -1
                        if not c[ks[a]] or not c[ks[b]]: continue
                        c[ks[a]] -= s; c[ks[b]] -= z; x = prova(c) if all(faixas.get(k, {}).get("min", c[k]) <= c[k] <= faixas.get(k, {}).get("max", c[k]) for k in (ks[a], ks[b])) else None
                        if x is not None and x is not True and repr(c) not in vis: vis.add(repr(c)); e = c; r = x; mud = True; break
                    if mud: break
        return dict(achou=True, primeiro=o, menor=e, motivo=r, testadas=n, passos=pas, validas=val)
    return dict(achou=False, testadas=n, validas=val)
def regra(texto, so_se, nomes):
    f = compilar(texto, nomes, LIS); g = compilar(so_se, nomes, LIS) if so_se else None
    def prova(e):
        if g is not None:
            try:
                if not g(e): return None
            except (ArithmeticError, IndexError, TypeError, ValueError): return None
        try: r = f(e)
        except (ArithmeticError, IndexError, TypeError, ValueError, AttributeError) as x: return f"deu erro: {type(x).__name__}"
        return True if bool(np.all(r)) else "a regra deu falso"
    return prova
def calcular(e, p):
    T = e.get("entradas"); F = e.get("faixas", {})
    if not isinstance(T, dict) or not T or any(v not in TIPOS for v in T.values()): raise ValueError("'entradas' diz o tipo de cada variável: " + ", ".join(sorted(TIPOS)))
    n = num(p, "tentativas", 1, 50000, 1500, True); r = cacar(regra(e.get("regra"), e.get("so_se"), set(T)), T, F, n, np.random.default_rng(num(p, "semente", 0, None, 0, True)))
    if r["validas"] == 0: raise ValueError("nenhuma entrada sorteada passou no 'so_se'; afrouxe a condição")
    return {"quebrou": r["achou"], "menor_caso": r.get("menor"), "primeiro_caso": r.get("primeiro"), "motivo": r.get("motivo"), "entradas_testadas": r["validas"], "passos_para_encolher": r.get("passos", 0), "conclusao": "a regra está errada: veja o menor caso" if r["achou"] else f"não achei falha em {r['validas']} entradas; isso não prova que não exista"}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
