"""ESCADA: Escolhe a próxima tarefa na dificuldade em que o aluno mais está aprendendo."""
import numpy as np
from p_util import num, lista, vetor
def mistura(X, k, rng, voltas=40):
    """Mistura de gaussianas por EM, com piso na variância para não colapsar."""
    n, d = X.shape; esc = X.std(0) + 1e-9; Z = X / esc; mu = Z[rng.choice(n, k, replace=False)]; C = np.repeat(np.eye(d)[None], k, 0) * .3; w = np.full(k, 1 / k); ant = -np.inf
    for _ in range(voltas):
        L = np.empty((n, k))
        for j in range(k):
            ch = np.linalg.cholesky(C[j]); y = np.linalg.solve(ch, (Z - mu[j]).T); L[:, j] = np.log(w[j] + 1e-300) - .5 * (y ** 2).sum(0) - np.log(np.diag(ch)).sum() - d / 2 * np.log(2 * np.pi)
        t = np.logaddexp.reduce(L, 1); R = np.exp(L - t[:, None]); ll = t.sum()
        if ll - ant < 1e-4 * abs(ll): break
        ant = ll; N = R.sum(0) + 1e-9; w = N / n; mu = (R.T @ Z) / N[:, None]
        for j in range(k): q = Z - mu[j]; C[j] = (R[:, j, None] * q).T @ q / N[j] + 2e-2 * np.eye(d)
    return 2 * k * (d * (d + 3) / 2 + 1) - 2 * ll, w, mu * esc, C * np.outer(esc, esc)
def progresso(T, r):
    """Quanto a nota mudou perto de cada tarefa: compara com a tentativa anterior mais parecida."""
    a = np.zeros(len(T))
    for i in range(5, len(T)): j = np.argmin(((T[:i] - T[i]) ** 2).sum(1)); a[i] = abs(r[i] - r[j])
    return a
def propor(T, r, quantas, rng, acaso=.2, facil=.95, dificil=.05, janela=250):
    """T entre 0 e 1. Devolve tarefas onde o aluno está mudando mais, fora do que já domina ou do que é impossível."""
    d = T.shape[1]
    if len(T) < 20: return rng.random((quantas, d)), []
    a = progresso(T, r)[-janela:]; J = T[-janela:]; X = np.c_[J, a]; b = min((mistura(X, k, rng) for k in range(1, min(6, len(X) // 10) + 1)), key=lambda q: q[0]); _, w, mu, C = b
    al = np.maximum(mu[:, -1], 0); pr = al / al.sum() if al.sum() > 0 else np.full(len(al), 1 / len(al)); sai = []; rj = r[-janela:]
    def previsto(t): q = np.argsort(((J - t) ** 2).sum(1))[:5]; return rj[q].mean()
    while len(sai) < quantas:
        if rng.random() < acaso: sai.append(rng.random(d)); continue
        for _ in range(12):
            j = rng.choice(len(pr), p=pr); t = np.clip(rng.multivariate_normal(mu[j, :-1], C[j][:-1, :-1]), 0, 1); q = previsto(t)
            if dificil <= q <= facil: break
        sai.append(t)
    return np.array(sai), [{"centro": mu[j, :-1], "progresso": float(al[j]), "peso": float(pr[j])} for j in np.argsort(-pr)]
def calcular(e, p):
    L = np.array([vetor(v, "limites", 2) for v in lista(e, "limites", 1, 8)]); hist = e.get("tentativas", [])
    if not isinstance(hist, list) or len(hist) > 5000: raise ValueError("'tentativas' precisa ser uma lista de até 5000 itens")
    if (L[:, 1] <= L[:, 0]).any(): raise ValueError("em 'limites' o mínimo precisa ser menor que o máximo")
    lar = L[:, 1] - L[:, 0]; T = np.array([(np.array(vetor(h["tarefa"], "tarefa", len(L))) - L[:, 0]) / lar for h in hist]).reshape(-1, len(L)); r = np.array([num(h, "nota", 0, 1) for h in hist]); rng = np.random.default_rng(num(p, "semente", 0, None, 0, True))
    q, z = propor(T, r, num(e, "quantas", 1, 200, 5, True), rng, num(p, "acaso", 0, 1, .2)); ult = r[-20:].mean() if len(r) else None; ini = r[:20].mean() if len(r) else None
    return {"proximas_tarefas": [[round(float(x), 5) for x in L[:, 0] + t * lar] for t in q], "zonas": [{"centro": [round(float(x), 4) for x in L[:, 0] + c["centro"] * lar], "progresso": round(c["progresso"], 4), "chance": round(c["peso"], 3)} for c in z], "fase": "aquecimento: ainda sorteando" if not z else "treino dirigido", "nota_media_no_comeco": None if ini is None else round(float(ini), 4), "nota_media_agora": None if ult is None else round(float(ult), 4)}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
