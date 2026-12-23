"""ESCALA: Monta a fila de trabalhos nas máquinas e prova até onde daria para melhorar."""
import heapq, time
import numpy as np
from p_util import num, lista
def ler(e):
    M = e.get("maquinas")
    if not isinstance(M, list) or not 1 <= len(M) <= 100: raise ValueError("'maquinas' precisa ter de 1 a 100 itens")
    M = [m if isinstance(m, dict) else {"nome": m} for m in M]; nm = [str(m.get("nome")) for m in M]
    if len(set(nm)) != len(nm): raise ValueError("há duas máquinas com o mesmo nome")
    J = []; ids = {}
    for i, j in enumerate(lista(e, "trabalhos", 1, 1000)):
        d = j.get("minutos"); q = j.get("maquinas"); q = nm if q is None else q; idd = str(j.get("nome", i + 1))
        if idd in ids: raise ValueError(f"há dois trabalhos chamados '{idd}'")
        if any(x not in nm for x in q) or not q: raise ValueError(f"'{idd}' pede uma máquina que não existe")
        D = {nm.index(x): num(d, x, 0, 1e6) if isinstance(d, dict) else num(j, "minutos", 0, 1e6) for x in q}; ids[idd] = i
        J.append(dict(nome=idd, d=D, prazo=None if j.get("prazo") is None else num(j, "prazo", 0, 1e9), livre=num(j, "a_partir_de", 0, 1e9, 0), peso=num(j, "importancia", 0, 1e6, 1), cor=j.get("troca"), dep=j.get("depois_de", [])))
    for j in J:
        for x in j["dep"]:
            if str(x) not in ids: raise ValueError(f"'{j['nome']}' espera por '{x}', que não existe")
        j["dep"] = [ids[str(x)] for x in j["dep"]]
    est = [0] * len(J)
    def v(i):
        if est[i] == 1: raise ValueError("há trabalhos esperando uns pelos outros em círculo")
        if est[i] == 0: est[i] = 1; [v(k) for k in J[i]["dep"]]; est[i] = 2
    for i in range(len(J)): v(i)
    return [dict(nome=n, livre=num(m, "livre_em", 0, 1e9, 0), cor=m.get("troca_agora")) for n, m in zip(nm, M)], J
def montar(M, J, ordem, troca, livre_maq=None):
    """Põe os trabalhos na ordem dada, cada um na máquina em que termina antes."""
    t = [m["livre"] for m in M]; c = [m["cor"] for m in M]; fim = [None] * len(J); out = []; fila = list(ordem)
    while fila:
        for k, i in enumerate(fila):
            if all(fim[d] is not None for d in J[i]["dep"]): break
        fila.pop(k); j = J[i]; r = max([j["livre"]] + [fim[d] for d in j["dep"]]); mel = None
        for m, d in (j["d"].items() if livre_maq is None or livre_maq.get(i) not in j["d"] else [(livre_maq[i], j["d"][livre_maq[i]])]):
            s = max(r, t[m] + (troca if c[m] is not None and j["cor"] is not None and c[m] != j["cor"] else 0)); f = s + d
            if mel is None or (f, s, m) < mel: mel = (f, s, m)
        f, s, m = mel; t[m] = f; c[m] = j["cor"] if j["cor"] is not None else c[m]; fim[i] = f; out.append((i, m, s, f))
    return out, fim
def nota(J, fim, meta): at = sum(j["peso"] * max(0, f - j["prazo"]) for j, f in zip(J, fim) if j["prazo"] is not None); mk = max(fim); so = sum(j["peso"] * f for j, f in zip(J, fim)); return (at, mk, so) if meta == "prazo" else (mk, at, so) if meta == "terminar_logo" else (so, at, mk)
def piso(M, J, meta, troca):
    """Prova de até onde dá para melhorar: nenhum plano termina antes disto."""
    memo = {}
    def cedo(i):
        if i not in memo: memo[i] = max([J[i]["livre"], min(M[m]["livre"] for m in J[i]["d"])] + [cedo(d) for d in J[i]["dep"]]) + min(J[i]["d"].values())
        return memo[i]
    C = [cedo(i) for i in range(len(J))]; carga = (sum(min(j["d"].values()) for j in J) + sum(m["livre"] for m in M)) / len(M)
    for q in {tuple(sorted(j["d"])) for j in J}:  # máquinas que só elas servem
        g = [j for j in J if set(j["d"]) <= set(q)]; carga = max(carga, (sum(min(j["d"].values()) for j in g) + sum(M[m]["livre"] for m in q)) / len(q))
    if meta == "prazo": return sum(j["peso"] * max(0, c - j["prazo"]) for j, c in zip(J, C) if j["prazo"] is not None)
    return max(max(C), carga) if meta == "terminar_logo" else sum(j["peso"] * c for j, c in zip(J, C))
def otimizar(M, J, troca, meta, voltas, rng):
    """Regras conhecidas para começar; depois tira um punhado de trabalhos e recoloca no melhor lugar, às vezes aceitando piorar."""
    n = len(J); md = [np.mean(list(j["d"].values())) for j in J]; pz = [j["prazo"] if j["prazo"] is not None else 1e12 for j in J]; cor = {c: i for i, c in enumerate(dict.fromkeys(str(j["cor"]) for j in J))}
    I = [sorted(range(n), key=k) for k in (lambda i: pz[i], lambda i: -md[i], lambda i: md[i] / max(J[i]["peso"], 1e-9), lambda i: (cor[str(J[i]["cor"])], pz[i], -md[i]), lambda i: pz[i] - md[i])]; av = lambda o, f=None: nota(J, montar(M, J, o, troca, f)[1], meta); S = [(av(o), o) for o in I]; at = min(S, key=lambda x: x[0]); mel = (at[0], at[1], {}); fx = {}; lb = piso(M, J, meta, troca); T0 = .05 * (at[0][0] + 1e-9)
    if n > 1:
        for v in range(voltas):
            if mel[0][0] <= lb + 1e-9 and v > voltas // 4: break
            o = list(at[1]); f = dict(fx); k = int(rng.integers(1, min(4, n) + 1)); T = T0 * (1 - v / voltas) ** 2; u = rng.random()
            for i in rng.choice(n, k, replace=False).tolist() if u < .7 else [o[a] for a in range(s, min(n, s + k))] if (s := int(rng.integers(n))) >= 0 else []:
                o.remove(i); o.insert(int(rng.integers(len(o) + 1)), i); q = rng.random()
                if q < .35: f[i] = int(rng.choice(list(J[i]["d"])))
                elif q < .6: f.pop(i, None)
            x = av(o, f); d = x[0] - at[0][0]
            if x <= at[0] or d > 0 and rng.random() < np.exp(-d / max(T, 1e-12)) or d == 0 and rng.random() < .3: at = (x, o); fx = f
            if x < mel[0]: mel = (x, o, dict(f))
    return montar(M, J, mel[1], troca, mel[2])[0], mel[0], lb, min(S)[0]
def calcular(e, p):
    M, J = ler(e); meta = e.get("objetivo", "prazo" if any(j["prazo"] is not None for j in J) else "terminar_logo")
    if meta not in ("prazo", "terminar_logo", "entregar_cedo"): raise ValueError("'objetivo' é prazo, terminar_logo ou entregar_cedo")
    tr = num(p, "minutos_de_troca", 0, 1e5, 0); P, n, lb, reg = otimizar(M, J, tr, meta, num(p, "voltas", 0, 100000, 12000, True), np.random.default_rng(num(p, "semente", 0, None, 0, True))); fim = {i: f for i, _, _, f in P}
    return {"plano": [{"trabalho": J[i]["nome"], "maquina": M[m]["nome"], "comeca": round(s, 3), "termina": round(f, 3)} for i, m, s, f in sorted(P, key=lambda x: (x[2], x[1]))], "termina_tudo_em": round(max(fim.values()), 3), "atrasados": [{"trabalho": j["nome"], "minutos": round(fim[i] - j["prazo"], 3)} for i, j in enumerate(J) if j["prazo"] is not None and fim[i] > j["prazo"] + 1e-9], "nota": round(n[0], 3), "impossivel_melhor_que": round(lb, 3), "e_o_melhor_possivel": bool(n[0] <= lb + 1e-6), "melhor_que_a_regra_simples_pct": round(100 * (1 - n[0] / reg[0]), 2) if reg[0] > 0 else 0.}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
