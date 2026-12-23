"""MESTRE: Aprende um movimento vendo você fazer algumas vezes e refaz com outro começo e outro fim."""
import numpy as np
from p_util import num, vetor, lista, arr
def alinhar(D, T):
    """Cada demonstração vira T instantes, pela fração do caminho andado e do tempo (gente faz em velocidade diferente)."""
    R = []
    for d in D:
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))]; t = np.linspace(0, 1, len(d)); s = (.5 * L / L[-1] + .5 * t) if L[-1] > 0 else t; R.append(np.stack([np.interp(np.linspace(0, 1, T), s, d[:, j]) for j in range(d.shape[1])], 1))
    return np.array(R)
def tirar_ruins(X, corte=4.):
    """Tira a demonstração que foge do jeito das outras, depois de descontar início e fim diferentes."""
    if len(X) < 4: return np.ones(len(X), bool)
    t = np.linspace(0, 1, X.shape[1])[None, :, None]; F = X - X[:, :1] * (1 - t) - X[:, -1:] * t; e = np.sqrt(((F - np.median(F, 0)) ** 2).sum(2).mean(1)); m = np.median(e); return e <= max(corte * m, 1e-9)
def generalizar(X, ini, fim, passa=None, base=12):
    """Primitiva de movimento probabilística: a forma vem das demonstrações, as pontas obedecem ao pedido."""
    n, T, d = X.shape; t = np.linspace(0, 1, T); c = np.linspace(-.05, 1.05, base); B = np.exp(-.5 * ((t[:, None] - c) / (1.1 / base)) ** 2); B /= B.sum(1, keepdims=True); lin = np.stack([1 - t, t], 1)
    E = X[:, [0, -1]].transpose(0, 2, 1).reshape(n, -1); novo = np.r_[np.stack([ini, fim], 1).ravel()]; Y = X - np.einsum("tk,nkd->ntd", lin, X[:, [0, -1]]); W = np.einsum("bt,ntd->nbd", np.linalg.pinv(B), Y).reshape(n, -1); mu = W.mean(0)
    # a forma muda com as pontas quando as demonstrações mostram isso (regressão com freio)
    dE = E - E.mean(0); w = mu.copy(); s2 = (dE ** 2).sum()
    if n >= 4 and s2 > 1e-12: K = dE @ dE.T; al = np.linalg.solve(K + .05 * np.trace(K) / n * np.eye(n), W - mu); passo = (novo - E.mean(0)); w = mu + np.clip(dE @ passo, -2 * np.diag(K).max(), 2 * np.diag(K).max()) @ al
    S = np.cov((W).T) + 1e-8 * np.eye(W.shape[1]) if n > 1 else 1e-6 * np.eye(W.shape[1]); res = lin @ np.stack([ini, fim])
    for tt, pt in passa or []:
        i = int(round(tt * (T - 1))); H = np.zeros((d, W.shape[1]))
        for j in range(d): H[j, j::d] = B[i]
        q = np.trace(S) / len(S) + 1e-9; Sr = S + q * np.eye(len(S)); K = Sr @ H.T @ np.linalg.inv(H @ Sr @ H.T + 1e-10 * np.eye(d)); w = w + K @ (pt - res[i] - H @ w); S = Sr - K @ H @ Sr
    Z = B @ w.reshape(base, d); Z -= np.linspace(1, 0, T)[:, None] * Z[0] + np.linspace(0, 1, T)[:, None] * Z[-1]; dp = np.sqrt(np.maximum(np.stack([np.einsum("tb,bc,tc->t", B, S.reshape(base, d, base, d)[:, j, :, j], B) for j in range(d)], 1), 0))
    return res + Z, dp
def calcular(e, p):
    D = [arr(x, "demonstracoes") for x in lista(e, "demonstracoes", 1, 200)]; d = D[0].shape[1]
    if any(x.shape[1] != d or len(x) < 3 for x in D): raise ValueError("cada demonstração precisa de 3 ou mais pontos, todos com as mesmas medidas")
    T = num(p, "pontos", 5, 2000, 60, True); X = alinhar(D, T); ok = tirar_ruins(X, num(p, "rigor_com_erro", 1.5, 50, 4.)); Y = X[ok]; ini = np.array(vetor(e.get("inicio", Y[:, 0].mean(0).tolist()), "inicio", d)); fim = np.array(vetor(e.get("fim", Y[:, -1].mean(0).tolist()), "fim", d))
    ps = [(num(q, "quando", .02, .98), np.array(vetor(q["ponto"], "ponto", d))) for q in e.get("passar_por", [])]; Q, dp = generalizar(Y, ini, fim, ps); dur = float(np.median([len(x) for x, o in zip(D, ok) if o])); E = np.c_[Y[:, 0], Y[:, -1]]; esc = E.std(0).max() * 3 + np.abs(Y).std() * .3 + 1e-9; longe = float(np.min(np.abs(E - np.r_[ini, fim]).max(1)) / esc)
    return {"movimento": [[round(float(v), 5) for v in q] for q in Q], "variacao_permitida": [[round(float(v), 5) for v in q] for q in dp], "demonstracoes_descartadas": [int(i) for i in np.flatnonzero(~ok)], "duracao_em_leituras": dur, "longe_do_que_foi_mostrado": bool(longe > 1.5)}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
