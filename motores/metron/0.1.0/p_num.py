"""Peças de marketronutil: media, mediana, desvio_padrao, inclinacao, tokens, tf_idf."""
from __future__ import annotations

import math

import re

import unicodedata

from collections import Counter

from typing import Iterable

PALAVRAS_VAZIAS = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "para",
    "por", "com", "sem", "um", "uma", "uns", "umas", "no", "na", "nos", "nas",
    "que", "se", "ao", "aos", "à", "às", "é", "são", "como", "mais", "mas",
    "seu", "sua", "seus", "suas", "ou", "já", "muito", "bem", "também",
    "sobre", "entre", "pelo", "pela", "pelos", "pelas", "este", "esta", "isso",
    "the", "of", "and", "for", "with", "a", "to", "in", "on", "is",
}

def normalizar(texto: str) -> str:
    """Minúsculas, sem acento, apenas letras e números separados por espaço."""
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    limpo = re.sub(r"[^a-z0-9\s]", " ", sem_acento.lower())
    return re.sub(r"\s+", " ", limpo).strip()

def tokens(texto: str) -> list[str]:
    return [t for t in normalizar(texto).split() if len(t) > 2 and t not in PALAVRAS_VAZIAS]

def media(valores: Iterable[float]) -> float:
    lista = [float(v) for v in valores]
    return sum(lista) / len(lista) if lista else 0.0

def mediana(valores: Iterable[float]) -> float:
    lista = sorted(float(v) for v in valores)
    if not lista:
        return 0.0
    meio = len(lista) // 2
    if len(lista) % 2:
        return lista[meio]
    return (lista[meio - 1] + lista[meio]) / 2

def desvio_padrao(valores: Iterable[float]) -> float:
    lista = [float(v) for v in valores]
    if len(lista) < 2:
        return 0.0
    m = media(lista)
    return math.sqrt(sum((v - m) ** 2 for v in lista) / (len(lista) - 1))

def inclinacao(serie: Iterable[float]) -> float:
    """Coeficiente angular de uma regressão linear simples (y por passo)."""
    lista = [float(v) for v in serie]
    n = len(lista)
    if n < 2:
        return 0.0
    x_medio = (n - 1) / 2
    y_medio = media(lista)
    numerador = sum((i - x_medio) * (v - y_medio) for i, v in enumerate(lista))
    denominador = sum((i - x_medio) ** 2 for i in range(n)) or 1.0
    return numerador / denominador

def tf_idf(documentos: list[str], minimo: int = 1) -> list[tuple[str, float]]:
    """Palavras mais características do conjunto, por TF-IDF."""
    lista_tokens = [tokens(d) for d in documentos]
    total = len(lista_tokens) or 1
    frequencia_documentos: Counter[str] = Counter()
    for tk in lista_tokens:
        frequencia_documentos.update(set(tk))
    pontuacoes: dict[str, float] = {}
    for tk in lista_tokens:
        contagem = Counter(tk)
        for termo, qtd in contagem.items():
            idf = math.log((1 + total) / (1 + frequencia_documentos[termo])) + 1
            pontuacoes[termo] = pontuacoes.get(termo, 0.0) + (qtd / len(tk)) * idf
    ordenado = sorted(pontuacoes.items(), key=lambda par: par[1], reverse=True)
    return [(termo, round(valor, 3)) for termo, valor in ordenado][:minimo if minimo > 1 else 30]
