# -*- coding: utf-8 -*-
"""RECEITAS ENCADEADAS DA REMOÇÃO DE MARCA D'ÁGUA (15/11, pedido do Douglas na "Lista de Domingo" v5/v6).

O pedido, nas palavras dele: "em vez de só usar 1 por vez, usar o 1, depois o 3 sobre o resultado do 1 e novamente
o 1 mais uma vez se detectar melhora, ou até usar partes da receita da ordem dos 3 para criar um novo que fosse
melhor. Cada letra seria uma variável; em milhares de testes mudar de ordem, repetir, até chegar a 100% de
extração com qualidade da imagem."

Como ficou:
  LETRA  = um motor que já existe no CIS (restaurador.py / carimbo.py). Nenhum motor novo foi inventado aqui.
  ÁREA   = onde o passo age, medida na foto do passo anterior:
             m  a marca inteira
             r  o RESTO: onde ainda sobra marca depois dos passos anteriores (medido de novo a cada passo)
             o  o OPACO: onde a marca era quase opaca e a foto de baixo se perdeu (só dá para inventar)
             b  a BORDA da marca (degrau/halo que costuma sobrar)
  PASSO  = "LETRA:ÁREA", por exemplo "C:m".
  RECEITA = passos em ordem, cada um sobre o resultado do anterior: "C:m>G:o>C:r" (= 1, depois 3, depois 1 de novo).

  JUIZ (sem ver a resposta): aprende no laboratório sintético (testar_receitas_marca.py), onde a foto verdadeira é
  conhecida, a prever a qualidade (PSNR na área da marca) a partir das medidas que o auditor do CIS já tira.
  LIVRO DE RECEITAS: o laboratório troca a ordem, repete, insere, tira e cruza pedaços de receitas (mutação e
  cruzamento) em milhares de cenários e guarda, por situação (força da marca × fundo × traço), as que mais
  recuperam a foto. Só entra no livro a receita que ganha do motor único na mesma situação.
  NA FOTO DO USUÁRIO: roda as receitas do livro para a situação, depois tenta estender a melhor com mais um passo
  (repetir o 1 se o juiz vir melhora) e só fica a extensão que sobe. 👍/👎 do usuário contam na receita.

Regras fixas (as mesmas do restaurador): nada muda fora da área autorizada da marca; a área protegida não muda.
Arquivos: aprendizado/marca_receitas.json (livro + votos), aprendizado/marca_juiz.npz (exemplos do juiz).
"""
import json
import os
import time

import cv2
import numpy as np

import marca_dagua as MD
import restaurador as RS
import variaveis_marca as VM

RAIZ = os.path.dirname(os.path.abspath(__file__))
ARQ_LIVRO = os.path.join(RS.APR, "marca_receitas.json")
ARQ_JUIZ = os.path.join(RS.APR, "marca_juiz.npz")

# letra -> (nome para a tela, motor do restaurador)
LETRAS = {
    "C": ("tirar a camada", "camada"),
    "F": ("frequências", "frequencias"),
    "P": ("partículas", "particulas"),
    "T": ("Telea", "telea"),
    "N": ("Navier-Stokes", "ns"),
    "X": ("clonagem", "clonagem"),
    "O": ("tons e cores", "tons"),
    "G": ("grupos de pixels", "grupos"),
    "L": ("LaMa", "lama"),
    "K": ("carimbo (logo achada; no resto = de novo sobre o resultado)", None),
}
AREAS = {"m": "a marca inteira", "r": "o que ainda sobrou", "o": "a parte opaca", "b": "a borda"}
LIMIAR_RESTO = 0.06          # quanto de "marca" um pixel precisa ter para contar como resto
MIN_PIXELS = 6


def _passos(receita):
    return [p for p in str(receita or "").split(">") if p]


def descrever(receita):
    """Texto para a tela: 'tirar a camada (marca inteira) → grupos (parte opaca; patch=3) → ...'."""
    out = []
    for p in _passos(receita):
        l, a, vals = VM.ler_passo(p)
        extra = "; " + ", ".join("%s=%s" % (k, ("%.3g" % v) if isinstance(v, float) else v) for k, v in sorted(vals.items())) if vals else ""
        out.append("%s (%s%s)" % (LETRAS.get(l, (l,))[0], AREAS.get(a, a), extra))
    return " → ".join(out)


# ------------------------------------------------------------------ áreas
def resto(J, M, cor=None, raio=None, inverso=False, lim_min=None, anel_pct=90, raio_fator=1.3):
    """Onde ainda sobra marca em J (dentro da marca + 1 px). Conta rápida (sem inpaint): o quanto cada pixel está
    mais claro (marca clara) ou mais escuro (marca escura) que o fundo aberto/fechado em volta, dividido pela
    distância até a cor da marca = 'quanto de marca' (0..1), como no escaneamento."""
    reg = cv2.dilate(M, MD._ker(1))
    if not reg.any():
        return np.zeros_like(M)
    ys, xs = np.nonzero(reg)
    y0, y1 = max(0, ys.min() - 20), min(M.shape[0], ys.max() + 21)
    x0, x1 = max(0, xs.min() - 20), min(M.shape[1], xs.max() + 21)
    L = cv2.cvtColor(np.clip(J[y0:y1, x0:x1], 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    if raio is None:
        per = sum(len(c) for c in cv2.findContours(M, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]) + 1
        raio = int(np.clip(round(2.0 * (M > 0).sum() / per * raio_fator + 2), 3, 14))
    clara = cor is None or float(np.mean(cor)) >= 128
    if inverso:                           # mancha do lado contrário (conta passou do ponto: fantasma escuro)
        clara = not clara
    k = MD._ker(raio)
    if clara:
        B = cv2.morphologyEx(L, cv2.MORPH_OPEN, k)
        a = (L - B) / np.maximum(255.0 - B, 30.0)
    else:
        B = cv2.morphologyEx(L, cv2.MORPH_CLOSE, k)
        a = (B - L) / np.maximum(B, 30.0)
    # régua relativa: textura da própria foto (no anel em volta da marca) também dá "sobra"; só conta o que passa dela
    rg = reg[y0:y1, x0:x1] > 0
    anel = (cv2.dilate(rg.astype(np.uint8), MD._ker(6)) > 0) & ~(cv2.dilate(rg.astype(np.uint8), MD._ker(2)) > 0)
    base = LIMIAR_RESTO if lim_min is None else lim_min
    lim = max(base, float(np.percentile(a[anel], anel_pct)) if anel.sum() > 30 else base)
    R = np.zeros_like(M)
    R[y0:y1, x0:x1] = ((a > lim) & rg).astype(np.uint8) * 255
    return cv2.morphologyEx(R, cv2.MORPH_OPEN, MD._ker(1)) if R.sum() > 255 * 40 else R


def recorte(M, H, W, folga=24):
    """Caixa em volta da marca (todos os motores são locais: não precisam da foto inteira)."""
    ys, xs = np.nonzero(M)
    if not len(ys):
        return 0, 0, W, H
    return max(0, xs.min() - folga), max(0, ys.min() - folga), min(W, xs.max() + 1 + folga), min(H, ys.max() + 1 + folga)


def tirar_carimbo(img, carimbo, proteger=None, pronto=None):
    """(foto sem a logo, máscara da logo) na foto inteira, ou None. pronto = (J, M) da 1ª passada já feita."""
    if not carimbo:
        return None
    if pronto is not None:
        Jk, Mk = pronto
    else:
        import carimbo as CB
        try:
            Jk, info = CB.tirar(img, carimbo, proteger=proteger)
        except Exception as ex:
            print("receita: carimbo falhou:", ex)
            return None
        Mk = info.get("mascara")
    if Mk is None or not Mk.any():
        return None
    # 2ª forma do carimbo (passo "K:r"): o mesmo carimbo de novo sobre a foto já limpa, até não achar cópia nova
    try:
        import rede_copias as RC
        J2, M2, novas = RC.de_novo(img, Jk, carimbo, Mk)
        if proteger is not None and proteger.any():
            J2 = np.where((proteger > 0)[..., None], img, J2)
    except Exception as ex:
        print("receita: carimbo de novo falhou:", ex)
        J2, M2, novas = Jk, Mk, []
    # o que o carimbo mexeu de verdade (ele também preenche o que era opaco, um pouco além da máscara)
    mud1 = ((np.abs(Jk.astype(np.int16) - img.astype(np.int16)).max(2) > 0) | (Mk > 0)).astype(np.uint8) * 255
    mud2 = ((np.abs(J2.astype(np.int16) - Jk.astype(np.int16)).max(2) > 0) | ((M2 > 0) & (Mk == 0))).astype(np.uint8) * 255
    return dict(J=Jk, M=Mk, J2=J2, M2=M2, mud1=mud1, mud2=mud2, novas=len(novas), copias=len(carimbo.get("ach") or []))


def preparar(img, M, cor=None, proteger=None, outras=None, carimbo=None, caixa=None, K=None):
    img_full, prot_full = img, proteger
    """Contexto da foto (vale para todas as receitas): áreas fixas, autorização, medidas do problema.
    caixa = (x0, y0, x1, y1): trabalha só no recorte (o carimbo roda antes na foto inteira).
    K = resultado do carimbo já feito na foto inteira (senão é feito aqui, se houver carimbo)."""
    Kfull = K if K is not None else tirar_carimbo(img, carimbo, proteger)
    if caixa is not None:
        x0, y0, x1, y1 = caixa
        img, M = img[y0:y1, x0:x1], M[y0:y1, x0:x1]
        proteger = None if proteger is None else proteger[y0:y1, x0:x1]
        outras = None
        if Kfull is not None:
            Kfull = dict(Kfull, **{c: Kfull[c][y0:y1, x0:x1] for c in ("J", "M", "J2", "M2", "mud1", "mud2")})
    M = M.copy()
    if proteger is not None and proteger.any():
        M[proteger > 0] = 0
    aut = cv2.dilate(M, MD._ker(4)) > 0
    if proteger is not None and proteger.any():
        aut &= proteger == 0
    reg = cv2.dilate(M, MD._ker(1))
    a0, W0, _ = MD._mapa_a(img, reg, None if cor is None else np.asarray(cor, np.float32))
    if cor is None:
        cor = [float(v) for v in W0]
    opaco = ((a0 > 0.75) & (M > 0)).astype(np.uint8) * 255
    borda = ((cv2.dilate(M, MD._ker(2)) > 0) & (cv2.erode(M, MD._ker(1)) == 0)).astype(np.uint8) * 255
    return dict(img=img, M=M, cor=cor, aut=aut, proteger=proteger, outras=outras, K=Kfull, a0=a0,
                areas=dict(m=M, o=opaco, b=borda), cv=RS.contexto(img, M) if M.any() else None, cache={},
                carimbo=carimbo, img_full=img_full, prot_full=prot_full, caixa=caixa)


def _area(P, J, a, V=None):
    """Área do passo, medida com as variáveis do passo (V); sem V = os padrões de sempre."""
    if not V:
        if a == "r":
            return resto(J, P["M"], P["cor"])
        return P["areas"].get(a, P["M"])
    M = P["M"]
    if a == "r":
        return resto(J, M, P["cor"], lim_min=V["resto_lim"], anel_pct=V["resto_anel"], raio_fator=V["resto_raio"])
    if a == "o":
        return ((P["a0"] > V["opaco_lim"]) & (M > 0)).astype(np.uint8) * 255
    if a == "b":
        dentro = cv2.erode(M, MD._ker(V["borda_dentro"])) if V["borda_dentro"] else M
        return ((cv2.dilate(M, MD._ker(V["borda_fora"])) > 0) & (dentro == 0)).astype(np.uint8) * 255
    return M


def _carimbo_variante(P, vals):
    """K com variáveis próprias: refaz o carimbo (foto inteira) com as variáveis do passo; guarda por variante."""
    chave = repr(sorted(vals.items()))
    cache = P.setdefault("Kvar", {})
    if chave in cache:
        return cache[chave]
    ac = P.get("carimbo")
    if not ac:
        cache[chave] = None
        return None
    import carimbo as CB
    import rede_copias as RC
    V = VM.valores("K", vals)
    img, prot = P["img_full"], P["prot_full"]
    with VM.configurado("K", V):
        try:
            Jk, info = CB.tirar(img, ac, proteger=prot)
            Mk = info.get("mascara")
            if Mk is None or not Mk.any():
                cache[chave] = None
                return None
            J2, M2, novas = RC.de_novo(img, Jk, ac, Mk, voltas=int(V["voltas"]), sobrepor=float(V["sobrepor"])) if V["voltas"] else (Jk, Mk, [])
        except Exception as ex:
            print("receita: carimbo com variáveis falhou:", ex)
            cache[chave] = None
            return None
    mud1 = ((np.abs(Jk.astype(np.int16) - img.astype(np.int16)).max(2) > 0) | (Mk > 0)).astype(np.uint8) * 255
    mud2 = ((np.abs(J2.astype(np.int16) - Jk.astype(np.int16)).max(2) > 0) | ((M2 > 0) & (Mk == 0))).astype(np.uint8) * 255
    k = dict(J=Jk, M=Mk, J2=J2, M2=M2, mud1=mud1, mud2=mud2, novas=len(novas))
    if P.get("caixa") is not None:
        x0, y0, x1, y1 = P["caixa"]
        k = dict(k, **{c: k[c][y0:y1, x0:x1] for c in ("J", "M", "J2", "M2", "mud1", "mud2")})
    cache[chave] = k
    return k


# ------------------------------------------------------------------ aplicar
def _passo(P, J, tipo, passo):
    l, a, vals = VM.ler_passo(passo)
    if l == "K":
        # carimbo: a logo achada na foto inteira (feito uma vez em preparar, sobre a foto original);
        # com variáveis próprias, refaz o carimbo com elas
        k = _carimbo_variante(P, vals) if vals else P.get("K")
        if k is None:
            return None
        if a == "r":                          # K:r = o carimbo de novo sobre o resultado (pega as cópias fracas)
            if not k.get("novas"):
                return None
            Jk, Mk = k["J2"], k["mud2"]
        else:
            Jk, Mk = k["J"], k["mud1"]
        Jn = np.where((Mk > 0)[..., None], Jk, J)
        t2 = tipo.copy()
        t2[(Mk > 0) & (t2 == 0)] = RS.RECUP
        return Jn, t2
    motor = LETRAS.get(l, (None, None))[1]
    if motor is None or motor not in RS.FUNCS:
        return None
    V = VM.valores(l, vals)
    A = _area(P, J, a, V if vals else None)
    if A is None or (A > 0).sum() < MIN_PIXELS:
        return None
    ctx = dict(cor=P["cor"], outras=P.get("outras"))
    try:
        r = VM.motor(l, J, A, ctx, vals) if vals or l != "L" else RS.FUNCS[motor](J, A, ctx)
    except Exception as ex:                 # um passo que falha não derruba a receita: ela só para ali
        print("receita: passo", passo, "falhou:", ex)
        return None
    if r is None:
        return None
    Jn, tn = r
    if V["mistura"] < 0.999:                # mistura: só parte do passo entra (o resto fica como estava)
        Jn = np.clip(V["mistura"] * Jn.astype(np.float32) + (1 - V["mistura"]) * J.astype(np.float32), 0, 255).astype(np.uint8)
    Jn = np.where(P["aut"][..., None], Jn, J)        # nada muda fora da área autorizada
    t2 = tipo.copy()
    sel = (tn > 0) & P["aut"]
    t2[sel] = tn[sel]
    return Jn, t2


def aplicar(P, receita):
    """Roda a receita passo a passo (cada passo sobre o resultado do anterior). Guarda os prefixos já feitos:
    receitas que começam igual não refazem o começo. Devolve (J, tipo, passos_que_rodaram) ou None."""
    cache = P["cache"]
    J, tipo, feitos = P["img"], np.zeros(P["M"].shape, np.uint8), []
    chave = ""
    for p in _passos(receita):
        chave = chave + ">" + p if chave else p
        if chave in cache:
            r = cache[chave]
        else:
            r = _passo(P, J, tipo, p)
            cache[chave] = r
        if r is None:
            continue                         # passo sem efeito (ex.: nada sobrou): segue com o mesmo J
        J, tipo = r
        feitos.append(p)
    if not feitos:
        return None
    return J, tipo, ">".join(feitos)


# ------------------------------------------------------------------ juiz (não conhece a resposta)
def medidas(P, J, tipo):
    """Medidas do resultado para o juiz: problema (7) + auditor (5) + confiança e resto (3)."""
    M = P["M"]
    aud = RS.auditar(P["img"], J, M)
    tot = max(1, (tipo > 0).sum())
    n = max(1, (M > 0).sum())
    R = resto(J, M, P["cor"])
    # fantasma ao contrário: onde a conta tirou demais (marca clara virou mancha escura), descontado o que a foto
    # original já tinha de escuro ali (sombra de verdade não conta)
    Ri = resto(J, M, P["cor"], inverso=True)
    if "inv0" not in P:
        P["inv0"] = resto(P["img"], M, P["cor"], inverso=True)
    Ri = (Ri > 0) & (P["inv0"] == 0)
    return np.concatenate([P["cv"], aud, [float((tipo == RS.INVENT).sum()) / tot, float((tipo == RS.ESTIM).sum()) / tot,
                                          float((R > 0).sum()) / n, float(Ri.sum()) / n]]).astype(np.float32)


N_MEDIDAS = 16


class Juiz:
    def __init__(self, X=None, y=None):
        if X is None and os.path.isfile(ARQ_JUIZ):
            d = np.load(ARQ_JUIZ)
            X, y = d["X"], d["y"]
            if X.ndim != 2 or X.shape[1] != N_MEDIDAS:
                X, y = None, None
        # (15/11) + os exemplos que a oficina interna mede sozinha enquanto o CIS está aberto
        arq_of = os.path.join(RS.APR, "oficina_juiz.npz")
        if os.path.isfile(arq_of):
            try:
                d2 = np.load(arq_of)
                if d2["X"].ndim == 2 and d2["X"].shape[1] == N_MEDIDAS:
                    X = d2["X"] if X is None else np.concatenate([X, d2["X"]])
                    y = d2["y"] if y is None else np.concatenate([y, d2["y"]])
            except Exception:
                pass
        self.X = None if X is None else np.asarray(X, np.float32)
        self.y = None if y is None else np.asarray(y, np.float32)
        if self.X is not None and len(self.X):
            self.mu, self.sd = self.X.mean(0), self.X.std(0) + 1e-3
            self.Z = (self.X - self.mu) / self.sd

    @property
    def pronto(self):
        return self.X is not None and len(self.X) >= 50

    def nota(self, x, viz=12):
        """PSNR previsto na área da marca (≈ dB)."""
        if not self.pronto:
            fant, deg, tex, tom, cost = x[7:12]
            return float(30 - 25 * abs(fant) - 6 * deg - 4 * abs(tex) - 3 * tom - 2 * abs(cost - 1) - 8 * x[14] - 12 * x[15])
        d = (((x - self.mu) / self.sd - self.Z) ** 2).sum(1)
        i = np.argpartition(d, min(viz, len(d) - 1))[:viz]
        w = 1.0 / (0.05 + d[i])
        return float((self.y[i] * w).sum() / w.sum())


_JUIZ = None


def juiz(recarregar=False):
    global _JUIZ
    if _JUIZ is None or recarregar:
        _JUIZ = Juiz()
    return _JUIZ


# ------------------------------------------------------------------ juiz v2 (15/11 noite): comparar dentro da MESMA foto
# O juiz de antes previa a nota absoluta (dB) por vizinhos; mas fotos difíceis têm nota baixa para todas as receitas,
# e o que importa é qual receita é melhor NESTA foto. O v2 aprende o GANHO sobre a foto sem nada feito, olhando as
# medidas do resultado e a diferença para as medidas da foto original. Três jeitos concorrem nos ciclos
# (testar_receitas_marca.py ciclos); fica o que escolhe melhor em cenários que nunca viu.
ARQ_JUIZ2 = os.path.join(RS.APR, "marca_juiz_v2.npz")
TIPOS_JUIZ = ["knn_abs", "knn_rel", "ridge_rel"]


def _feat(X, X0, quad=False):
    F = np.concatenate([X, X - X0], 1)
    if quad:
        F = np.concatenate([F, F * F], 1)
    return F


class Juiz2:
    def __init__(self, tipo, X, X0, y, y0, lam=3.0, viz=12):
        self.tipo, self.viz = tipo, viz
        self.X, self.X0 = np.asarray(X, np.float32), np.asarray(X0, np.float32)
        self.y, self.y0 = np.asarray(y, np.float32), np.asarray(y0, np.float32)
        if tipo == "knn_abs":
            F, t = self.X, self.y
        else:
            F, t = _feat(self.X, self.X0, tipo == "ridge_rel"), self.y - self.y0
        self.mu, self.sd = F.mean(0), F.std(0) + 1e-3
        Z = (F - self.mu) / self.sd
        if tipo == "ridge_rel":
            Z1 = np.concatenate([Z, np.ones((len(Z), 1), np.float32)], 1)
            A = Z1.T @ Z1 + lam * np.eye(Z1.shape[1], dtype=np.float32)
            A[-1, -1] -= lam
            self.w = np.linalg.solve(A.astype(np.float64), (Z1.T @ t).astype(np.float64)).astype(np.float32)
        else:
            self.Z, self.t = Z, t

    @classmethod
    def treinar(cls, tipo, X, X0, y, y0, g=None):
        return cls(tipo, X, X0, y, y0)

    @property
    def pronto(self):
        return len(self.y) >= 200

    def notas(self, Xs, x0):
        """Nota de cada resultado (só serve para comparar resultados da MESMA foto; maior = melhor)."""
        Xs = np.atleast_2d(np.asarray(Xs, np.float32))
        X0 = np.repeat(np.atleast_2d(np.asarray(x0, np.float32)), len(Xs), 0)
        if self.tipo == "knn_abs":
            F = Xs
        else:
            F = _feat(Xs, X0, self.tipo == "ridge_rel")
        Z = (F - self.mu) / self.sd
        if self.tipo == "ridge_rel":
            return Z @ self.w[:-1] + self.w[-1]
        out = np.empty(len(Z), np.float32)
        for i, z in enumerate(Z):
            d = ((z - self.Z) ** 2).sum(1)
            j = np.argpartition(d, min(self.viz, len(d) - 1))[:self.viz]
            w = 1.0 / (0.05 + d[j])
            out[i] = (self.t[j] * w).sum() / w.sum()
        return out

    def gravar(self, arq=ARQ_JUIZ2, margem=0.25, extra=None):
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        np.savez_compressed(arq + ".tmp.npz", tipo=self.tipo, X=self.X, X0=self.X0, y=self.y, y0=self.y0, margem=margem,
                            extra=json.dumps(extra or {}, ensure_ascii=False))
        os.replace(arq + ".tmp.npz", arq)

    @classmethod
    def carregar(cls, arq=ARQ_JUIZ2):
        if not os.path.isfile(arq):
            return None
        d = np.load(arq)
        j = cls(str(d["tipo"]), d["X"], d["X0"], d["y"], d["y0"])
        j.margem = float(d["margem"])
        j.extra = json.loads(str(d["extra"])) if "extra" in d else {}
        return j


Juiz.treinar = staticmethod(lambda tipo, X, X0, y, y0, g=None: Juiz2(tipo, X, X0, y, y0))
_JUIZ2 = [None, None]


def juiz2(recarregar=False):
    """O juiz v2 gravado pelos ciclos (None se ainda não existe; aí vale o juiz de antes)."""
    m = os.path.getmtime(ARQ_JUIZ2) if os.path.isfile(ARQ_JUIZ2) else None
    if recarregar or _JUIZ2[1] != m:
        _JUIZ2[0] = Juiz2.carregar() if m else None
        _JUIZ2[1] = m
    return _JUIZ2[0]


# ------------------------------------------------------------------ juiz pela RÉGUA DO OLHO (Opus 24/11)
# O juiz de dB escolhia a receita que mais sobe o PSNR; na régua do olho (fantasma, borrão, mancha escura, mexeu fora)
# isso derrubava o resultado: na prova de 300, só o motor do carimbo dava 40,6% e o app (motor + receitas) 31,6%,
# porque a receita trocava o motor em 238 de 300 cenários. Este juiz aprende, em cenários de TREINO (sementes
# < 900000, nunca a prova), quanto cada resultado GANHA do resultado do motor na régua do olho, pelas medidas que o
# juiz já vê (as do resultado e a diferença para as do motor; as 7 primeiras são a situação da foto). Na foto do
# usuário, a receita só substitui o motor se, nas situações parecidas (vizinhos), ela ganhou dele por mais que a
# margem; senão fica o motor. Arquivo próprio (aprendizado/marca_juiz_olho.npz): o livro e o marca_juiz.npz do treino
# massivo continuam no formato de sempre. Sem o arquivo, vale o jeito de antes (juiz por dB).
ARQ_JUIZ_OLHO = os.path.join(RS.APR, "marca_juiz_olho.npz")


def _feat_olho(x, xb):
    x, xb = np.asarray(x, np.float32), np.asarray(xb, np.float32)
    return np.concatenate([x, x - xb], -1)


class JuizOlho:
    """Ganho previsto na régua do olho sobre o resultado do motor (vizinhos ponderados; >0 = a receita é melhor)."""
    def __init__(self, X, y, viz=16, margem=0.02, extra=None):
        self.X, self.y = np.asarray(X, np.float32), np.asarray(y, np.float32)
        self.viz, self.margem, self.extra = int(viz), float(margem), extra or {}
        self.mu, self.sd = self.X.mean(0), self.X.std(0) + 1e-3
        self.Z = (self.X - self.mu) / self.sd
        self.z2 = (self.Z ** 2).sum(1)

    @property
    def pronto(self):
        return len(self.y) >= 200

    def ganhos(self, Xs, xb):
        """Xs = medidas de cada resultado; xb = medidas do resultado do motor."""
        q = (_feat_olho(np.atleast_2d(Xs), np.atleast_2d(xb)) - self.mu) / self.sd
        d = np.maximum((q ** 2).sum(1)[:, None] + self.z2[None] - 2 * q @ self.Z.T, 0)
        v = min(self.viz, d.shape[1] - 1)
        j = np.argpartition(d, v, 1)[:, :v]
        w = 1.0 / (0.05 + np.take_along_axis(d, j, 1))
        return (self.y[j] * w).sum(1) / w.sum(1)

    def gravar(self, arq=None):
        arq = arq or ARQ_JUIZ_OLHO
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        np.savez_compressed(arq + ".tmp.npz", X=self.X, y=self.y, viz=self.viz, margem=self.margem, versao=1,
                            extra=json.dumps(self.extra, ensure_ascii=False))
        os.replace(arq + ".tmp.npz", arq)

    @classmethod
    def carregar(cls, arq=None):
        arq = arq or ARQ_JUIZ_OLHO
        if not os.path.isfile(arq):
            return None
        try:
            d = np.load(arq)
            if d["X"].ndim != 2 or d["X"].shape[1] != 2 * N_MEDIDAS:
                return None
            return cls(d["X"], d["y"], int(d["viz"]), float(d["margem"]),
                       json.loads(str(d["extra"])) if "extra" in d else {})
        except Exception as ex:
            print("juiz do olho não carregou:", ex)
            return None


_JUIZ_OLHO = [None, None, None]


def juiz_olho():
    """O juiz da régua do olho gravado (None se não existe ou não está pronto: aí vale o juiz por dB)."""
    arq = ARQ_JUIZ_OLHO
    m = os.path.getmtime(arq) if os.path.isfile(arq) else None
    if _JUIZ_OLHO[1] != m or _JUIZ_OLHO[2] != arq:
        _JUIZ_OLHO[0] = JuizOlho.carregar(arq) if m else None
        _JUIZ_OLHO[1], _JUIZ_OLHO[2] = m, arq
    j = _JUIZ_OLHO[0]
    return j if j is not None and j.pronto else None


# ------------------------------------------------------------------ livro de receitas
def livro():
    try:
        return json.load(open(ARQ_LIVRO, encoding="utf-8"))
    except Exception:
        return dict(por_situacao={}, geral=[], votos={}, versao=1)


def gravar_livro(d):
    os.makedirs(RS.APR, exist_ok=True)
    tmp = ARQ_LIVRO + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ_LIVRO)


def candidatas(sit, com_carimbo=False, n=4):
    """Receitas a tentar nesta situação: as do livro para ela + as melhores no geral + as que o usuário aprovou."""
    d = livro()
    out = []
    for r in (d.get("por_situacao", {}).get(sit) or [])[:n]:
        out.append(r["receita"])
    for r in (d.get("geral") or [])[:n]:
        out.append(r["receita"])
    votos = d.get("votos", {}).get(sit, {})
    out += [k for k, v in sorted(votos.items(), key=lambda kv: -(kv[1].get("bom", 0) - kv[1].get("ruim", 0)))
            if v.get("bom", 0) > v.get("ruim", 0)][:2]
    if not out:
        out = ["C:m>C:r", "C:m>G:o", "C:m>P:o>C:r", "O:m>C:r"]
    # receita que você marcou como errada nesta situação (mais 👎 que 👍) não volta
    ruins = {k for k, v in votos.items() if v.get("ruim", 0) > v.get("bom", 0)}
    out = [r for r in out if r not in ruins] or out
    if com_carimbo:
        out = (["K:m>K:r", "K:m", "K:m>K:r>C:r"] + ["K:m>K:r>" + r if not r.startswith("K:") else r for r in out[:3]] +
               ["K:m>C:r", "K:m>G:o"] + out)
    if not any(p.startswith("L:") for r in out for p in _passos(r)) and RS.lama_disponivel() is not None:
        out.append("C:m>L:o")
    vistos, final = set(), []
    for r in out:
        if r not in vistos:
            vistos.add(r)
            final.append(r)
    return final


# extensões = os padrões que já existem para a "rebarba" que sobra depois da retirada: inverter a camada de novo no que
# sobrou (alpha inversion, sem perda), preencher só o resto com Telea / Navier-Stokes (inpainting clássico do OpenCV),
# grupos/partículas (textura) e, na parte opaca, o LaMa (o mesmo modelo do IOPaint e do WatermarkRemover-AI)
EXTENSOES = ["C:r", "T:r", "N:r", "G:r", "P:r", "O:r", "T:o", "G:o", "P:o", "F:b", "N:b"]


def melhorar(img, M, cor=None, proteger=None, outras=None, carimbo=None, base=None, max_passos=5, margem=0.25, tempo_max=25.0,
             carimbo_pronto=None):
    """Na foto do usuário: tenta as receitas do livro, estende a melhor com mais um passo enquanto o juiz vir
    melhora (o "novamente o 1 se detectar melhora") e devolve a melhor. base = (J, tipo, nome) do jeito atual,
    para a receita só ganhar se subir."""
    t = time.time()
    H, W = img.shape[:2]
    K = tirar_carimbo(img, carimbo, proteger, pronto=carimbo_pronto)
    if K is not None:
        M = M | K["M2"]                  # as cópias da logo que o carimbo achou fora da pincelada também contam
    caixa = recorte(M, H, W)
    P = preparar(img, M, cor, proteger, outras, caixa=caixa, K=K)
    if not P["M"].any():
        return None
    x0, y0, x1, y1 = caixa
    jz = juiz()
    sit = RS.situacao(P["cv"])
    tentadas = []
    todas = {}                         # receita -> (medidas, J, tipo, nota em dB): o juiz do olho escolhe entre todas
    melhor = None
    for rec in candidatas(sit, com_carimbo=P.get("K") is not None):
        if melhor is not None and time.time() - t > tempo_max:
            break
        r = aplicar(P, rec)
        if r is None:
            continue
        J, tipo, feito = r
        x = medidas(P, J, tipo)
        n = jz.nota(x)
        tentadas.append(dict(receita=feito, nota=round(n, 2)))
        todas.setdefault(feito, (x, J, tipo, n))
        if melhor is None or n > melhor[0]:
            melhor = (n, J, tipo, feito)
    if melhor is None:
        return None
    # estender: mais um passo sobre o resultado, só fica se subir
    exts = EXTENSOES + (["L:o", "L:r"] if RS.lama_disponivel() is not None else [])
    while len(_passos(melhor[3])) < max_passos and time.time() - t < tempo_max:
        ganhou = None
        for ext in exts:
            rec = melhor[3] + ">" + ext
            r = aplicar(P, rec)
            if r is None or r[2] == melhor[3]:
                continue
            J, tipo, feito = r
            x = medidas(P, J, tipo)
            n = jz.nota(x)
            tentadas.append(dict(receita=feito, nota=round(n, 2)))
            todas.setdefault(feito, (x, J, tipo, n))
            if n > melhor[0] + margem and (ganhou is None or n > ganhou[0]):
                ganhou = (n, J, tipo, feito)
        if ganhou is None:
            break
        melhor = ganhou
    n, Jc, tc, feito = melhor
    nota_base = None
    ganho_olho, jo = None, None
    if base is not None:
        Jb, tb = base[0][y0:y1, x0:x1], base[1][y0:y1, x0:x1]
        xb = medidas(P, Jb, tb)
        nota_base = jz.nota(xb)
        jo = juiz_olho()
        if jo is not None and todas:
            # (Opus 24/11) RÉGUA DO OLHO: entre TODAS as receitas tentadas, a que mais ganha do motor nas situações
            # parecidas; só substitui o motor se o ganho previsto passar a margem (senão fica o motor)
            nomes = list(todas)
            g = jo.ganhos(np.stack([todas[k][0] for k in nomes]), xb)
            i = int(np.argmax(g))
            ganho_olho = float(g[i])
            x_, Jc, tc, n = todas[nomes[i]]
            feito = nomes[i]
            for t_ in tentadas:
                t_["ganho_olho"] = round(float(g[nomes.index(t_["receita"])]), 4) if t_["receita"] in todas else None
    J = img.copy()
    J[y0:y1, x0:x1] = Jc
    tipo = np.zeros(img.shape[:2], np.uint8)
    tipo[y0:y1, x0:x1] = tc
    tot = max(1, (tipo > 0).sum())
    kinfo = P.get("K") or {}
    return dict(J=J, tipo=tipo, receita=feito, texto=descrever(feito), copias_carimbo=kinfo.get("copias"),
                copias_de_novo=kinfo.get("novas"), nota=round(n, 2),
                nota_base=None if nota_base is None else round(nota_base, 2), situacao=sit,
                ganhou=(nota_base is None or n > nota_base + margem) if ganho_olho is None else ganho_olho > jo.margem,
                juiz_treinado=jz.pronto, regua="olho" if ganho_olho is not None else "dB",
                ganho_olho=None if ganho_olho is None else round(ganho_olho, 4),
                tentadas=sorted(tentadas, key=lambda d: -d["nota"])[:12],
                confianca=dict(recuperado=round(float((tipo == RS.RECUP).sum()) / tot, 3),
                               estimado=round(float((tipo == RS.ESTIM).sum()) / tot, 3),
                               inventado=round(float((tipo == RS.INVENT).sum()) / tot, 3)),
                segundos=round(time.time() - t, 2))


def votar(sit, receita, bom):
    """👍/👎 do usuário numa receita: conta para a situação (pesa mais que o laboratório). Nunca apaga."""
    if not receita:
        return
    d = livro()
    v = d.setdefault("votos", {}).setdefault(sit or "?", {}).setdefault(receita, dict(bom=0, ruim=0))
    v["bom" if bom else "ruim"] += 1
    gravar_livro(d)
