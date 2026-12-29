"""Peças de marketronutil: similaridade, normalizar."""
from __future__ import annotations

import re

import unicodedata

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

def similaridade(a: str, b: str) -> float:
    """Jaccard sobre palavras: 0 = nada em comum, 1 = idênticos em vocabulário."""
    conjunto_a, conjunto_b = set(tokens(a)), set(tokens(b))
    if not conjunto_a or not conjunto_b:
        return 0.0
    return len(conjunto_a & conjunto_b) / len(conjunto_a | conjunto_b)
