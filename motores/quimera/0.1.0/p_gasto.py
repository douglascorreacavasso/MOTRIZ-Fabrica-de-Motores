"""Peças de xododesgaste-modelo: dano_por_minuto, PECAS, TERRENOS."""
from __future__ import annotations

import numpy as np

VIDA_REF_MIN = {'roda': 600, 'esteira': 900, 'perna': 500, 'braco': 700, 'garra': 400, 'motor': 800}

PECAS = list(VIDA_REF_MIN)

TERRENOS = {
 'liso':      dict(roda=1.0, esteira=1.0, perna=1.0, braco=1.0, garra=1.0, motor=1.0),   # piso de laje: referência
 'grama':     dict(roda=1.1, esteira=1.0, perna=1.0, braco=1.0, garra=1.0, motor=1.05),  # resistência leve
 'terra':     dict(roda=1.3, esteira=1.1, perna=1.1, braco=1.0, garra=1.1, motor=1.15),  # poeira entra nas juntas
 'areia':     dict(roda=1.7, esteira=1.2, perna=1.4, braco=1.1, garra=1.3, motor=1.3),   # abrasão; esteira é a melhor aqui
 'lama':      dict(roda=1.6, esteira=1.2, perna=1.5, braco=1.2, garra=1.4, motor=1.4),   # carga extra e umidade
 'gelo':      dict(roda=0.8, esteira=0.9, perna=1.3, braco=1.0, garra=1.0, motor=1.1),   # pouco atrito, mas escorrega e força as pernas
 'neve':      dict(roda=1.3, esteira=1.0, perna=1.4, braco=1.0, garra=1.1, motor=1.2),
 'cascalho':  dict(roda=2.0, esteira=1.5, perna=1.5, braco=1.1, garra=1.2, motor=1.3),   # impacto contínuo
 'pedra':     dict(roda=2.1, esteira=1.6, perna=1.8, braco=1.1, garra=1.2, motor=1.35),  # chão irregular
 'degraus':   dict(roda=2.6, esteira=1.7, perna=1.6, braco=1.1, garra=1.1, motor=1.4),   # rodas sofrem muito; pernas foram feitas para isso
 'rampa':     dict(roda=1.3, esteira=1.2, perna=1.3, braco=1.0, garra=1.0, motor=1.5),   # motor trabalha mais
 'ponte':     dict(roda=1.0, esteira=1.0, perna=1.1, braco=1.0, garra=1.0, motor=1.0),   # grade metálica
 'agua_rasa': dict(roda=1.4, esteira=1.2, perna=1.3, braco=1.2, garra=1.2, motor=1.6),   # corrosão
 'esteira_rolante': dict(roda=0.7, esteira=0.7, perna=0.8, braco=1.0, garra=1.0, motor=0.8),  # o chão ajuda
 'lava':      dict(roda=4.0, esteira=3.5, perna=3.8, braco=3.0, garra=3.2, motor=4.5),   # calor: desgaste altíssimo
}

V_REF = 1.0       # unidades por segundo

NIVEL_INI, NIVEL_CHEIO = 9, 31

def intensidade(nivel):
    """0 antes do nível 9 (bichinho de roda sem desgaste); sobe em linha reta até 1 no nível 31."""
    return np.clip((np.asarray(nivel, dtype=float) - NIVEL_INI) / (NIVEL_CHEIO - NIVEL_INI), 0, 1)

def dano_por_minuto(peca_i, fator_terreno, v, carga, incl, choque, bateria, manut, nivel):
    """Vida perdida (de 0 a 100) por MINUTO de movimento. Aceita números ou vetores numpy.
    v: velocidade (un/s). carga: peso carregado dividido pela capacidade da peça (0 = nada; 1 = no limite). incl: inclinação em graus.
    choque: 0 a 1 (quedas e batidas). bateria: 0 a 100. manut: 0 a 1 (1 = lubrificada e revisada; reduz até 40 %)."""
    base = 100.0 / np.array([VIDA_REF_MIN[p] for p in PECAS], dtype=float)[peca_i]
    f_v = np.maximum(v, 0.05) ** 1.5 / V_REF ** 1.5
    f_c = 1.0 + 1.2 * np.minimum(carga, 3.0) ** 2
    f_i = 1.0 + 0.8 * np.clip(incl, 0, 60) / 45.0
    f_ch = 1.0 + 0.5 * np.clip(choque, 0, 1)
    f_b = 1.0 + 0.4 * (np.clip(bateria, 0, 100) < 20)
    f_m = 1.0 - 0.4 * np.clip(manut, 0, 1)
    return base * fator_terreno * f_v * f_c * f_i * f_ch * f_b * f_m * intensidade(nivel)
