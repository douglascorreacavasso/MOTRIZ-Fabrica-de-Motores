# -*- coding: utf-8 -*-
"""MFO-28.1 — Motor de Fórmulas (Claude, 11/11/2026; parte do protótipo V28 de outra IA, ampliado).

O que mudou em relação ao protótipo V28 (formulas.py):
1. aceita resposta com ERRO: um modelo de IA erra às vezes, então a fórmula é escolhida pela maioria dos pontos (RANSAC +
   contagem de pontos que batem), e os pontos que não batem viram "exceções" registradas, não somem;
2. números reais e frações (Celsius→Fahrenheit dá 9/5), não só inteiros;
3. dois caminhos: ajuste de moldes (a·x+b, a·x²+b·x+c, a·x(x+1)...) e busca enumerativa de expressões (o motor antigo,
   agora vetorizado e com deduplicação por assinatura aproximada);
4. separa descoberta e prova: escolhe só no treino; o holdout decide se vira 'validado_holdout' ou fica 'candidato';
5. backend 'numpy' (CPU) ou 'torch' (CUDA), mesma resposta.
Nada aqui prova equivalência universal: valida em pontos inéditos."""
from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field
from fractions import Fraction

import numpy as np


def _xp(backend):
    if backend == 'torch':
        import torch
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        return torch, dev
    if backend != 'numpy':
        raise ValueError('backend desconhecido')
    return np, None


# --------------------------------------------------------------------------------------------- expressões
@dataclass(frozen=True)
class Expr:
    op: str                      # 'x', 'c', '+', '-', '*', '/'
    args: tuple = ()
    val: float = 0.0

    def __post_init__(self):
        if self.op not in ('x', 'c', '+', '-', '*', '/'):
            raise ValueError('operador desconhecido')
        if len(self.args) != (0 if self.op in ('x', 'c') else 2) or any(not isinstance(a, Expr) for a in self.args):
            raise ValueError('estrutura inválida')
        if self.op == 'c' and not math.isfinite(self.val):
            raise ValueError('constante não finita')

    @property
    def tamanho(self):
        return 1 + sum(a.tamanho for a in self.args)

    def texto(self):
        if self.op == 'x':
            return 'x'
        if self.op == 'c':
            f = Fraction(self.val).limit_denominator(1000)
            return str(f) if float(f) == self.val else repr(self.val)
        a, b = self.args
        return f'({a.texto()} {self.op} {b.texto()})'

    def avaliar(self, x):
        x = np.asarray(x, dtype=float)
        if self.op == 'x':
            return x
        if self.op == 'c':
            return np.full_like(x, self.val)
        a, b = (e.avaliar(x) for e in self.args)
        with np.errstate(all='ignore'):
            if self.op == '+':
                return a + b
            if self.op == '-':
                return a - b
            if self.op == '*':
                return a * b
            r = np.where(b == 0, np.nan, a / np.where(b == 0, 1, b))
            return r


def X():
    return Expr('x')


def C(v):
    return Expr('c', val=float(v))


def poly_expr(coefs):
    """coefs[i] multiplica x**i -> Expr simplificada."""
    termos = []
    for i, c in enumerate(coefs):
        if c == 0:
            continue
        if i == 0:
            termos.append(C(c))
            continue
        t = X()
        for _ in range(i - 1):
            t = Expr('*', (t, X()))
        termos.append(t if c == 1 else Expr('*', (C(c), t)))
    if not termos:
        return C(0)
    e = termos[-1]
    for t in reversed(termos[:-1]):
        e = Expr('+', (e, t))
    return e


@dataclass
class HipoteseFormula:
    expressao: Expr
    texto: str
    acerto_treino: float
    acerto_holdout: float | None
    estado: str                              # 'validado_holdout' | 'candidato' | 'rejeitado'
    excecoes: list = field(default_factory=list)   # pontos (x, y) que o modelo respondeu diferente da fórmula
    metodo: str = ''
    aviso: str = 'validação em pontos inéditos, não é prova de equivalência universal'


def _bate(pred, y, tol_abs, tol_rel):
    pred = np.asarray(pred, dtype=float)
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(pred) & np.isfinite(y)
    return ok & (np.abs(pred - y) <= tol_abs + tol_rel * np.abs(y))


def _racionaliza(c, max_den=20):
    f = Fraction(c).limit_denominator(max_den)
    return float(f)


class MotorFormulas:
    def __init__(self, backend='numpy', tol_abs=0.05, tol_rel=1e-6, semente=7):
        if backend not in ('numpy', 'torch'):
            raise ValueError('backend desconhecido')
        if not all(math.isfinite(v) and v >= 0 for v in (tol_abs, tol_rel)):
            raise ValueError('tolerância inválida')
        self.backend = backend
        self.tol_abs, self.tol_rel = tol_abs, tol_rel
        self.rng = random.Random(semente)

    # ---------------------------------------------------------------- moldes com RANSAC (aguenta pontos errados)
    MOLDES = {
        'linear': lambda x: np.stack([np.ones_like(x), x], 1),
        'quadratico': lambda x: np.stack([np.ones_like(x), x, x * x], 1),
        'cubico': lambda x: np.stack([np.ones_like(x), x, x * x, x ** 3], 1),
    }

    def _ransac(self, x, y, molde, iters=60):
        A = self.MOLDES[molde](x)
        k = A.shape[1]
        if len(x) < k + 1:
            return None
        melhor = None
        idx = list(range(len(x)))
        for _ in range(iters):
            amostra = self.rng.sample(idx, k)
            try:
                coef = np.linalg.solve(A[amostra], y[amostra])
            except np.linalg.LinAlgError:
                continue
            ok = _bate(A @ coef, y, self.tol_abs * 4 + 1e-9, self.tol_rel)
            if ok.sum() >= k + 1:
                coef, *_ = np.linalg.lstsq(A[ok], y[ok], rcond=None)
                for cand in (np.array([_racionaliza(c) for c in coef]), np.array([_racionaliza(c, 1000) for c in coef]), coef):
                    ok2 = _bate(A @ cand, y, self.tol_abs, self.tol_rel)
                    if melhor is None or ok2.sum() > melhor[1]:
                        melhor = (cand, int(ok2.sum()))
                if melhor and melhor[1] == len(x):
                    break
        if not melhor:
            return None
        return poly_expr(list(melhor[0])), melhor[1]

    # ---------------------------------------------------------------- busca enumerativa (motor V28, vetorizado)
    def _enumerar(self, x, y, max_nos=7, max_banco=40000, constantes=(-1, 1, 2, 3, 4, 5, 7, 9, 10, 12, 32, 60, 100, 0.5)):
        xp, dev = _xp(self.backend)
        if xp is np:
            xs = np.asarray(x, dtype=float)
            ys = np.asarray(y, dtype=float)
        else:
            xs = xp.tensor(x, dtype=xp.float64, device=dev)
            ys = xp.tensor(y, dtype=xp.float64, device=dev)
        banco = {1: []}
        vistos = set()

        def assin(v):
            arr = v if xp is np else v.cpu().numpy()
            if not np.all(np.isfinite(arr)) or np.max(np.abs(arr)) > 1e9:
                return None
            return tuple(np.round(arr, 6))

        melhor = (None, -1)

        def considera(e, v):
            nonlocal melhor
            arr = v if xp is np else v.cpu().numpy()
            n = int(_bate(arr, y, self.tol_abs, self.tol_rel).sum())
            if n > melhor[1] or (n == melhor[1] and melhor[0] is not None and e.tamanho < melhor[0].tamanho):
                melhor = (e, n)

        for e, v in [(X(), xs)] + [(C(c), xs * 0 + c) for c in constantes]:
            s = assin(v)
            if s is not None and s not in vistos:
                vistos.add(s)
                banco[1].append((e, v))
                considera(e, v)
        total = len(banco[1])
        for custo in range(3, max_nos + 1, 2):
            novos = []
            for ce in range(1, custo - 1, 2):
                cd = custo - 1 - ce
                for (a, va), (b, vb) in itertools.product(banco.get(ce, []), banco.get(cd, [])):
                    for op in '+-*/':
                        if op in '+*' and a.texto() > b.texto():
                            continue
                        if op == '+':
                            v = va + vb
                        elif op == '-':
                            v = va - vb
                        elif op == '*':
                            v = va * vb
                        else:
                            if (xp.abs(vb) < 1e-12).any():
                                continue
                            v = va / vb
                        s = assin(v)
                        if s is None or s in vistos:
                            continue
                        vistos.add(s)
                        e = Expr(op, (a, b))
                        novos.append((e, v))
                        considera(e, v)
                        total += 1
                        if melhor[1] == len(y) or total > max_banco:
                            return melhor
            banco[custo] = novos
        return melhor

    # ---------------------------------------------------------------- fluxo completo
    def descobrir(self, pares, frac_holdout=0.33, min_acerto=0.8, max_nos=7):
        if not 0 < frac_holdout < 1 or not 0 < min_acerto <= 1 or not isinstance(max_nos, int) or not 1 <= max_nos <= 11:
            raise ValueError('parâmetros inválidos')
        grupos = {}
        for a, b in pares:
            if b is None:
                continue
            a, b = float(a), float(b)
            if not math.isfinite(a) or not math.isfinite(b):
                raise ValueError('entrada não finita')
            grupos.setdefault(a, []).append(b)
        if len(grupos) < 4:
            return None
        chaves = list(grupos)
        self.rng.shuffle(chaves)
        corte = min(len(chaves)-1, max(3, int(len(chaves) * (1 - frac_holdout))))
        tr = [(a, float(np.median(grupos[a]))) for a in chaves[:corte]]
        ho = [(a, float(np.median(grupos[a]))) for a in chaves[corte:]]
        pares = [(a,b) for a, ys in grupos.items() for b in ys]
        x = np.array([p[0] for p in tr])
        y = np.array([p[1] for p in tr])
        cands = []
        for molde in ('linear', 'quadratico', 'cubico'):
            r = self._ransac(x, y, molde)
            if r:
                cands.append((r[0], r[1], 'molde_' + molde))
        melhor_molde = max((c[1] for c in cands), default=0)
        if melhor_molde < 0.9 * len(x):  # molde não explicou: só então paga a busca enumerativa (cara)
            e, n = self._enumerar(x, y, max_nos=max_nos)
            if e is not None:
                cands.append((e, n, 'enumerativa'))
        if not cands:
            return None
        # mais pontos explicados vence; empate (ou diferença de 1 ponto) -> expressão menor (navalha de Occam)
        topo = max(c[1] for c in cands)
        e, n, metodo = min([c for c in cands if c[1] >= topo - (1 if len(x) >= 15 else 0)], key=lambda c: (c[0].tamanho, -c[1]))
        acc_tr = float(_bate(e.avaliar(x), y, self.tol_abs, self.tol_rel).mean())
        acc_ho = None
        if ho:
            xh = np.array([p[0] for p in ho])
            yh = np.array([p[1] for p in ho])
            acc_ho = float(_bate(e.avaliar(xh), yh, self.tol_abs, self.tol_rel).mean())
        todos_x = np.array([p[0] for p in pares])
        todos_y = np.array([p[1] for p in pares])
        ok = _bate(e.avaliar(todos_x), todos_y, self.tol_abs, self.tol_rel)
        exc = [(float(a), float(b)) for a, b, k in zip(todos_x, todos_y, ok) if not k]
        if acc_tr < min_acerto:
            estado = 'rejeitado'
        elif acc_ho is not None and acc_ho >= min_acerto:
            estado = 'validado_holdout'
        else:
            estado = 'candidato'
        return HipoteseFormula(e, e.texto(), round(acc_tr, 4), None if acc_ho is None else round(acc_ho, 4), estado, exc, metodo)


def equivalentes(e1: Expr, f, xs, tol=1e-6):
    """compara a expressão achada com a verdadeira em pontos inéditos (não é prova simbólica)."""
    xs = np.asarray(xs, dtype=float)
    a = e1.avaliar(xs)
    b = np.array([f(v) for v in xs], dtype=float)
    return bool(np.all(np.isfinite(a)) and np.all(np.abs(a - b) <= tol + 1e-6 * np.abs(b)))
