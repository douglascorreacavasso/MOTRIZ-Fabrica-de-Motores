# -*- coding: utf-8 -*-
"""Regras de desgaste do XODÓ (pedido do doug, 07/12/2026).
Cada peça que se move tem VIDA de 0 a 100. A vida cai com o uso conforme: o terreno, a velocidade, o peso que carrega, a inclinação, os choques e a bateria baixa.
Vida zero = a peça estraga e para de funcionar (a roda quebrada não gira mais). Só começa a valer a partir do nível 9 e chega à intensidade cheia no nível 31.
Autor: Claude (infraestrutura do programa, não aprendizado autônomo do Nerael). Os números são PROPOSTAS de equilíbrio, testadas só por simulação.
Gera: desgaste_regras.json (fonte única) e web/desgaste.js (a mesma conta em JavaScript, conferida contra esta)."""
import json, math, os, sys
import numpy as np

# vida de referência: minutos de movimento até a peça estragar em piso liso, velocidade 1, sem carga
VIDA_REF_MIN = {'roda': 600, 'esteira': 900, 'perna': 500, 'braco': 700, 'garra': 400, 'motor': 800}
PECAS = list(VIDA_REF_MIN)
# fator do terreno por peça (1 = piso liso). Razões no comentário.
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
# ligação com os 12 tipos de zona dos meus terrenos (gerador-terrenos.py)
ZONA_PARA_TERRENO = {'z_escadaria': 'degraus', 'z_rampas': 'rampa', 'z_irregular': 'pedra', 'z_ponte': 'ponte', 'z_pedras': 'pedra', 'z_vala': 'lama',
                     'z_zigurate': 'degraus', 'z_espiral': 'rampa', 'z_pisos': 'gelo', 'z_tunel': 'liso', 'z_labirinto': 'liso', 'z_obstaculos': 'cascalho'}
V_REF = 1.0       # unidades por segundo
CAP_PADRAO = 1.0  # capacidade de carga de cada peça (fração do peso do corpo que a peça aguenta sem sofrer)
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

def estado_da_vida(vida):
    return 'quebrada' if vida <= 0 else ('quase quebrando' if vida <= 10 else ('desgastada' if vida <= 25 else 'boa'))

def matriz():
    nomes = list(TERRENOS)
    return nomes, np.array([[TERRENOS[t][p] for p in PECAS] for t in nomes])

def simular(n_total, bloco=2_000_000, semente=7):
    """n_total cenários aleatórios, em blocos. Confere as invariantes e guarda estatísticas de vida (em horas) por peça e terreno."""
    r = np.random.default_rng(semente)
    nomes, M = matriz(); nt = len(nomes); np_ = len(PECAS)
    feitos = 0; viol = dict(nao_finito=0, nao_positivo=0, monotonia_v=0, monotonia_carga=0, monotonia_incl=0, monotonia_choque=0, nivel_baixo_com_dano=0, vida_menor_1min=0, vida_muito_longa_info=0)
    soma = np.zeros((nt, np_)); soma2 = np.zeros((nt, np_)); cont = np.zeros((nt, np_)); minimo = np.full((nt, np_), np.inf); maximo = np.zeros((nt, np_))
    while feitos < n_total:
        n = min(bloco, n_total - feitos)
        pi = r.integers(0, np_, n); ti = r.integers(0, nt, n)
        v = r.uniform(0.2, 3.0, n); carga = r.uniform(0, 2.0, n); incl = r.uniform(0, 45, n); choque = r.uniform(0, 1, n); bat = r.uniform(0, 100, n); man = r.uniform(0, 1, n)
        nivel = r.integers(31, 121, n)   # intensidade cheia
        ft = M[ti, pi]
        d = dano_por_minuto(pi, ft, v, carga, incl, choque, bat, man, nivel)
        viol['nao_finito'] += int((~np.isfinite(d)).sum()); viol['nao_positivo'] += int((d <= 0).sum())
        # monotonia: aumentar só uma variável nunca diminui o dano
        for nome, nv in (('monotonia_v', dict(v=v * 1.2)), ('monotonia_carga', dict(carga=carga + 0.2)), ('monotonia_incl', dict(incl=np.minimum(incl + 5, 60))), ('monotonia_choque', dict(choque=np.minimum(choque + 0.1, 1)))):
            args = dict(v=v, carga=carga, incl=incl, choque=choque); args.update(nv)
            d2 = dano_por_minuto(pi, ft, args['v'], args['carga'], args['incl'], args['choque'], bat, man, nivel)
            viol[nome] += int((d2 < d - 1e-12).sum())
        d0 = dano_por_minuto(pi, ft, v, carga, incl, choque, bat, man, r.integers(0, 10, n))   # nível 0 a 9: sem desgaste
        viol['nivel_baixo_com_dano'] += int((d0 > 0).sum())
        vida_min = 100.0 / d
        viol['vida_menor_1min'] += int((vida_min < 1.0).sum())
        viol['vida_muito_longa_info'] += int((vida_min > 4 * np.array([VIDA_REF_MIN[p] for p in PECAS])[pi] / 0.55).sum())
        h = vida_min / 60.0
        np.add.at(soma, (ti, pi), h); np.add.at(soma2, (ti, pi), h * h); np.add.at(cont, (ti, pi), 1)
        mn = np.full((nt, np_), np.inf); np.minimum.at(mn, (ti, pi), h); minimo = np.minimum(minimo, mn)
        mx = np.zeros((nt, np_)); np.maximum.at(mx, (ti, pi), h); maximo = np.maximum(maximo, mx)
        feitos += n
    media = soma / np.maximum(cont, 1)
    return dict(cenarios=int(feitos), violacoes=viol, vida_media_horas={nomes[i]: {PECAS[j]: round(float(media[i, j]), 2) for j in range(np_)} for i in range(nt)},
                vida_minima_horas={nomes[i]: {PECAS[j]: round(float(minimo[i, j]), 3) for j in range(np_)} for i in range(nt)},
                vida_maxima_horas={nomes[i]: {PECAS[j]: round(float(maximo[i, j]), 1) for j in range(np_)} for i in range(nt)})

def uso_tipico(nivel=40):
    """Horas até estragar com uso normal: v=1, carga 30 %, 5°, choque 0,1, bateria boa, sem manutenção."""
    out = {}
    for t, fat in TERRENOS.items():
        out[t] = {}
        for i, p in enumerate(PECAS):
            d = float(dano_por_minuto(i, fat[p], 1.0, 0.3, 5, 0.1, 80, 0.0, nivel))
            out[t][p] = round(100 / d / 60, 1)
    return out

def exportar(raiz_js):
    regras = dict(versao=1, vida_ref_min=VIDA_REF_MIN, terrenos=TERRENOS, zona_para_terreno=ZONA_PARA_TERRENO, nivel_inicio=NIVEL_INI, nivel_cheio=NIVEL_CHEIO,
                  fatores=dict(velocidade='(v/1)^1.5', carga='1+1.2*min(carga,3)^2', inclinacao='1+0.8*graus/45 (até 60°)', choque='1+0.5*choque', bateria_baixa='x1.4 se bateria<20', manutencao='x(1-0.4*manut)'),
                  estados=dict(boa='>25', desgastada='<=25 (velocidade -15%)', quase_quebrando='<=10 (velocidade -40%)', quebrada='0 (a peça para de funcionar)'))
    js = ['// desgaste.js — regras de desgaste das peças do XODÓ (gerado por SIMULACOES/desgaste/desgaste_modelo.py em 07/12/2026). Lógica pura, testável em Node.',
          '// Vida de 0 a 100 por peça; só vale a partir do nível %d (intensidade cheia no nível %d). Números são propostas de equilíbrio.' % (NIVEL_INI, NIVEL_CHEIO),
          'export const VIDA_REF_MIN = %s;' % json.dumps(VIDA_REF_MIN), 'export const TERRENOS = %s;' % json.dumps(TERRENOS, ensure_ascii=False),
          'export const ZONA_PARA_TERRENO = %s;' % json.dumps(ZONA_PARA_TERRENO), 'export const NIVEL_INI = %d, NIVEL_CHEIO = %d;' % (NIVEL_INI, NIVEL_CHEIO),
          'export const PECAS = %s;' % json.dumps(PECAS),
          'const clamp = (x, a, b) => Math.min(b, Math.max(a, Number.isFinite(+x) ? +x : a));',
          'export const intensidade = (nivel) => clamp(((+nivel || 0) - NIVEL_INI) / (NIVEL_CHEIO - NIVEL_INI), 0, 1);',
          '// vida perdida (0 a 100) por MINUTO de movimento',
          'export function danoPorMinuto(peca, terreno, { v = 1, carga = 0, incl = 0, choque = 0, bateria = 100, manut = 0, nivel = 0 } = {}) {',
          '  const ref = VIDA_REF_MIN[peca], tab = TERRENOS[terreno]; if (!ref || !tab) return 0;',
          '  const base = 100 / ref, fv = Math.pow(clamp(v, 0.05, 50), 1.5), fc = 1 + 1.2 * Math.pow(clamp(carga, 0, 3), 2), fi = 1 + 0.8 * clamp(incl, 0, 60) / 45,',
          '    fch = 1 + 0.5 * clamp(choque, 0, 1), fb = clamp(bateria, 0, 100) < 20 ? 1.4 : 1, fm = 1 - 0.4 * clamp(manut, 0, 1);',
          '  return base * tab[peca] * fv * fc * fi * fch * fb * fm * intensidade(nivel);', '}',
          "export const estadoDaVida = (vida) => (vida <= 0 ? 'quebrada' : vida <= 10 ? 'quase quebrando' : vida <= 25 ? 'desgastada' : 'boa');",
          '// eficiência de movimento da peça (a roda gasta anda mais devagar; a quebrada não anda)',
          'export const eficiencia = (vida) => (vida <= 0 ? 0 : vida <= 10 ? 0.6 : vida <= 25 ? 0.85 : 1);',
          '// custo de conserto em X$: proporcional à vida perdida e ao preço da peça (proposta)',
          'export const custoConserto = (precoPeca, vida) => Math.ceil(precoPeca * 0.6 * (100 - clamp(vida, 0, 100)) / 100);',
          '// aplica um trecho de movimento a uma peça: devolve a vida nova (0 a 100)',
          'export function aplicarTrecho(vida, peca, terreno, minutos, cond) { return Math.max(0, clamp(vida, 0, 100) - danoPorMinuto(peca, terreno, cond) * clamp(minutos, 0, 1e6)); }']
    open(os.path.join(raiz_js, 'desgaste.js'), 'w', encoding='utf-8').write('\n'.join(js) + '\n')
    return regras

if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
    aqui = os.path.dirname(os.path.abspath(__file__))
    regras = exportar(r'E:\PROJETOS\XODO\PROGRAMA\web')
    res = simular(n); res['uso_tipico_horas'] = uso_tipico(); res['regras'] = regras
    json.dump(res, open(os.path.join(aqui, 'desgaste_regras.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('cenários:', res['cenarios']); print('violações:', res['violacoes'])
