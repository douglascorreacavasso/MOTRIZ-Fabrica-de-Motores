# -*- coding: utf-8 -*-
"""LABORATÓRIO ESOTÉRICO · banco de contas numéricas (M4) e medida de cada técnica contra o acaso. Claude, 01/12/2026.

Cada técnica é uma função pura com nome, entrada, tradição, fonte e MAPEAMENTO EXPLÍCITO para dezenas. O mapeamento faz parte da técnica: trocá-lo é uma
técnica nova, e cada técnica nova é mais um recorte olhado (entra na correção de Benjamini–Hochberg). Resultado esperado, como o ASTRAL já registrou
para o céu: nenhuma técnica se destaca do acaso; "igual ao acaso" é um resultado válido. Nada aqui prevê sorteio.
Fontes: redução a um dígito (raiz digital), numerologia pitagórica e caldeia são conhecimento público de tradição (tabelas letra→número),
implementadas do zero e conferidas à mão nos testes; o ASTRAL (28) tem a numerologia completa do português e fica como referência cruzada.
Ideias de estrutura (cifra definível pelo usuário, varredura por valor): Arithmos (MIT), só como inspiração; nenhum código foi copiado."""
import csv
import datetime
import json
import os
import unicodedata

from . import armazem, estatistica as E

# ------------------------------------------------------------------ letras e cifras
PITAGORICA = {c: (i % 9) + 1 for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}          # A=1 … I=9, J=1 … R=9, S=1 … Z=8
CALDEIA = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 8, "G": 3, "H": 5, "I": 1, "J": 1, "K": 2, "L": 3, "M": 4, "N": 5, "O": 7, "P": 8, "Q": 1, "R": 2,
           "S": 3, "T": 4, "U": 6, "V": 6, "W": 6, "X": 5, "Y": 1, "Z": 7}
CIFRAS = {"pitagorica": ("Pitagórica (A=1 … I=9, J=1 …)", PITAGORICA), "caldeia": ("Caldeia (sem o 9 nas letras)", CALDEIA)}


def sem_acento(txt):
    return "".join(c for c in unicodedata.normalize("NFD", str(txt)) if unicodedata.category(c) != "Mn").upper()


def raiz_digital(n):
    """soma dos algarismos até sobrar um (1999 → 1; 38 → 2). raiz(0) = 0."""
    n = abs(int(n))
    while n > 9:
        n = sum(int(c) for c in str(n))
    return n


def reducao_mestra(n):
    """igual à raiz digital, mas para em 11, 22 e 33 (números mestres da tradição pitagórica)."""
    n = abs(int(n))
    while n > 9 and n not in (11, 22, 33):
        n = sum(int(c) for c in str(n))
    return n


def valor_do_texto(texto, cifra="pitagorica", mapa_proprio=None):
    mapa = mapa_proprio if mapa_proprio is not None else CIFRAS[cifra][1]
    letras = [mapa[c] for c in sem_acento(texto) if c in mapa]
    return {"soma": sum(letras), "reduzido": raiz_digital(sum(letras)), "mestre": reducao_mestra(sum(letras)), "letras": len(letras)}


def validar_cifra_propria(mapa):
    """cifra do doug: dicionário letra → número inteiro de 0 a 99."""
    if not isinstance(mapa, dict) or not 1 <= len(mapa) <= 26:
        raise ValueError("A cifra precisa ter de 1 a 26 letras.")
    out = {}
    for k, v in mapa.items():
        k = sem_acento(k)
        if len(k) != 1 or not k.isalpha() or k not in PITAGORICA:
            raise ValueError("Cada chave é uma letra de A a Z.")
        if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 99:
            raise ValueError("Cada letra vale um inteiro de 0 a 99.")
        out[k] = v
    return out


# ------------------------------------------------------------------ mapeamentos valor → dezenas (explícitos e registrados)
def dezenas_mesma_raiz(v):
    alvo = raiz_digital(v) or 9                                  # valor 0 conta como 9 (soma de algarismos que fecha em múltiplo de 9)
    return [n for n in range(1, 61) if raiz_digital(n) == alvo]


def dezenas_mesma_terminacao(v):
    return [n for n in range(1, 61) if n % 10 == v % 10]


def dezena_unica(v):
    return [(v - 1) % 60 + 1]


MAPEAMENTOS = {
    "mesma_raiz": ("dezenas com a mesma raiz digital do valor (6 ou 7 dezenas)", dezenas_mesma_raiz),
    "mesma_terminacao": ("dezenas que terminam no mesmo algarismo do valor (6 dezenas)", dezenas_mesma_terminacao),
    "unica": ("uma só dezena: (valor − 1) mod 60 + 1 (1 dezena)", dezena_unica),
}


# ------------------------------------------------------------------ técnicas que dá para medir em TODOS os concursos passados (entrada: número e data do concurso)
def _data(d):
    return d if isinstance(d, datetime.date) else datetime.date.fromisoformat(str(d))


def v_concurso(c, d):
    return raiz_digital(c)


def v_data(c, d):
    d = _data(d)
    return raiz_digital(sum(int(x) for x in f"{d.day:02d}{d.month:02d}{d.year}"))


def v_dia(c, d):
    return raiz_digital(_data(d).day)


def v_mes_dia(c, d):
    d = _data(d)
    return raiz_digital(d.day + d.month)


def v_concurso_mais_data(c, d):
    d = _data(d)
    return raiz_digital(c + d.day + d.month + d.year)


def v_semana(c, d):
    return _data(d).isoweekday()


BASES = {
    "concurso": ("raiz digital do número do concurso", "número do concurso", v_concurso),
    "data": ("raiz digital da data (dia+mês+ano, algarismo por algarismo)", "data do sorteio", v_data),
    "dia": ("raiz digital do dia do mês", "data do sorteio", v_dia),
    "mes_dia": ("raiz digital de dia + mês", "data do sorteio", v_mes_dia),
    "concurso_data": ("raiz digital de concurso + dia + mês + ano", "concurso e data", v_concurso_mais_data),
    "semana": ("dia da semana (segunda = 1 … domingo = 7)", "data do sorteio", v_semana),
    # bases simbólicas do M6 (valor de 1 a 64 ou de 1 a 24; o mapeamento "única" dobra para 1 a 60)
    "hex_concurso": ("hexagrama do I Ching do concurso: ((concurso − 1) mod 64) + 1", "número do concurso", lambda c, d: (c - 1) % 64 + 1),
    "hex_data": ("hexagrama do I Ching da data: ((ano×372 + mês×31 + dia) mod 64) + 1", "data do sorteio", lambda c, d: (_data(d).year * 372 + _data(d).month * 31 + _data(d).day) % 64 + 1),
    "runa_data": ("runa do Elder Futhark da data: (número do dia no calendário mod 24) + 1", "data do sorteio", lambda c, d: _data(d).toordinal() % 24 + 1),
}


def tecnicas():
    """todas as técnicas medíveis: base × mapeamento, mais os cruzamentos de duas bases (união das dezenas). Cada uma é um recorte olhado."""
    out = {}
    for b, (nome_b, entrada, _f) in BASES.items():
        for m, (nome_m, _g) in MAPEAMENTOS.items():
            out[f"{b}+{m}"] = {"id": f"{b}+{m}", "nome": f"{nome_b} → {nome_m}", "base": b, "mapeamento": m, "entrada": entrada, "tradicao": "numerologia (raiz digital)",
                               "fonte": "conta pública, implementada do zero (testes à mão)", "licenca": "sem código de terceiros", "tipo": "simples"}
    bases = list(BASES)
    for i, b1 in enumerate(bases):
        for b2 in bases[i + 1:]:
            for m in ("mesma_raiz", "mesma_terminacao"):
                out[f"{b1}&{b2}+{m}"] = {"id": f"{b1}&{b2}+{m}", "nome": f"cruzamento: ({BASES[b1][0]}) E ({BASES[b2][0]}), dezenas juntas → {MAPEAMENTOS[m][0]}", "base": [b1, b2],
                                         "mapeamento": m, "entrada": "concurso e data", "tradicao": "cruzamento de duas técnicas (união das dezenas)", "fonte": "combinação das duas contas",
                                         "licenca": "sem código de terceiros", "tipo": "cruzamento"}
    return out


def aplicar(tec, concurso, data):
    """dezenas que a técnica 'aponta' para o concurso (aplicar à história é medir, não prever)."""
    if tec["tipo"] == "simples":
        v = BASES[tec["base"]][2](concurso, data)
        return sorted(MAPEAMENTOS[tec["mapeamento"]][1](v))
    conj = [set(MAPEAMENTOS[tec["mapeamento"]][1](BASES[b][2](concurso, data))) for b in tec["base"]]
    s = set.intersection(*conj) if tec.get("operacao") == "intersecao" else set.union(*conj)
    return sorted(s)


# ------------------------------------------------------------------ datas dos concursos (só leitura de fontes que já existem)
FONTE_ASTRAL = os.getenv("LAB_DATAS_ASTRAL") or r"E:\PROJETOS\ASTRAL\PROGRAMA_V1\astral\eventos_mega.json"
FONTE_MCR_DETALHE = os.getenv("LAB_DATAS_MCR") or r"E:\PROJETOS\MCR - padro de dados massivos\MEGA_REAL\entradas\real\sorteios_caixa_detalhe.csv"


ROTULOS_DATAS = ["datas do ASTRAL (concursos 1 a 3033)", "detalhe dos sorteios da Caixa (concursos recentes)"]


def datas_dos_concursos(pasta_dados, forcar=False):
    """junta as datas do ASTRAL (1 a 3033) e do detalhe da Caixa no MCR (recentes); guarda cópia própria em DADOS\\datas_concursos.json com a origem."""
    arq = os.path.join(pasta_dados, "datas_concursos.json")
    if not forcar:
        j = armazem.ler(arq, None)
        if j:
            if any('\\' in str(o) or ":/" in str(o) for o in j.get("origem", [])):      # 06/12: sem caminho de disco no arquivo
                j["origem"] = ROTULOS_DATAS
                armazem.gravar(arq, j)
            return {int(k): v for k, v in j["datas"].items()}, j["origem"]
    datas, origem = {}, []
    base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'DADOS', 'datas_concursos.json')
    if os.path.isfile(base):
        with open(base, encoding='utf-8') as f: j=json.load(f)
        datas.update({int(k):v for k,v in j['datas'].items()}); origem.extend(j.get('origem',[]))
    if os.path.exists(FONTE_ASTRAL):
        with open(FONTE_ASTRAL, "r", encoding="utf-8") as f:
            for c, d in json.load(f)["sorteios"]:
                datas[int(c)] = str(d)[:10]
        origem.append(ROTULOS_DATAS[0])
    if os.path.exists(FONTE_MCR_DETALHE):
        with open(FONTE_MCR_DETALHE, "r", encoding="utf-8", newline="") as f:
            for l in csv.DictReader(f, delimiter=";"):
                datas.setdefault(int(l["concurso"]), str(l["data"])[:10])
        origem.append(ROTULOS_DATAS[1])
    armazem.gravar(arq, {"origem": origem, "datas": {str(k): v for k, v in datas.items()}, "copiado_em": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    return datas, origem


def avisos_datas(datas):
    """pares de concursos seguidos cuja data não avança (dado suspeito na fonte; o Lab não corrige a fonte, só avisa)."""
    cs = sorted(datas)
    return [{"concurso_a": a, "data_a": datas[a], "concurso_b": b, "data_b": datas[b]} for a, b in zip(cs, cs[1:]) if datas[b] <= datas[a]]


# ------------------------------------------------------------------ medir técnicas contra o acaso (exato)
def medir(resultados, datas, ids=None, nivel=0.05, tecs=None):
    """aplica cada técnica a todos os concursos com data conhecida e mede os acertos contra o acaso exato (soma de hipergeométricas com m variável).
    Correção de Benjamini–Hochberg sobre TODAS as técnicas medidas."""
    todas = tecs or tecnicas()
    ids = ids or list(todas)
    linhas = []
    for tid in ids:
        t = todas[tid]
        por_m, S, n = {}, 0, 0
        for c, d in resultados.lista:
            if c not in datas:
                continue
            dz = aplicar(t, c, datas[c])
            if not 1 <= len(dz) <= 60:
                continue
            m = len(dz)
            acertos = len(set(dz) & set(d))
            por_m[m] = por_m.get(m, 0) + 1
            S += acertos
            n += 1
        esperado = sum(m * k * 6 / 60 for m, k in por_m.items())
        cima, baixo, metodo = E.p_soma_mista(por_m, S)
        linhas.append({"id": tid, "nome": t["nome"], "tipo": t["tipo"], "n": n, "acertos": S, "esperado": round(esperado, 2), "excesso": round(S - esperado, 2),
                       "p": min(1.0, 2 * min(cima, baixo)), "direcao": "acima" if cima < baixo else "abaixo", "m_usados": sorted(por_m), "metodo_do_p": metodo})
    qs = E.p_ajustado_bh([l["p"] for l in linhas])
    for l, q in zip(linhas, qs):
        l["p_ajustado"] = round(q, 4)
        l["p"] = round(l["p"], 4)
        l["veredito"] = "diferença detectável (a confirmar em dados novos)" if q <= nivel and l["n"] >= 30 else "igual ao acaso"
    linhas.sort(key=lambda l: l["p_ajustado"])
    return {"avisos_de_dados": avisos_datas(datas), "tecnicas_medidas": len(linhas), "recortes_olhados": len(linhas), "nivel": nivel,
            "chance_de_ao_menos_uma_parecer_especial_so_por_sorte": round(E.prob_algum_falso(len(linhas), nivel), 4),
            "com_diferenca": sum(1 for l in linhas if l["veredito"] != "igual ao acaso"), "linhas": linhas}


# ------------------------------------------------------------------ calculadora (descrição, sem medida)
def calcular(texto="", data="", concurso=None, cifra="pitagorica", mapa_proprio=None):
    """mostra o que cada conta dá para um texto, uma data e um concurso. É só leitura de contas: nenhuma dezena é recomendada."""
    out = {"aviso": "Tradição simbólica, calculada assim. Isto não indica dezena nem aposta."}
    if texto:
        if mapa_proprio is not None:
            mapa_proprio = validar_cifra_propria(mapa_proprio)
        out["texto"] = valor_do_texto(texto, cifra, mapa_proprio)
        if mapa_proprio is None:
            out["texto_na_outra_cifra"] = valor_do_texto(texto, "caldeia" if cifra == "pitagorica" else "pitagorica")
    if data:
        d = _data(data)
        out["data"] = {"soma_algarismos": sum(int(x) for x in f"{d.day:02d}{d.month:02d}{d.year}"), "raiz": v_data(0, d), "mestre": reducao_mestra(sum(int(x) for x in f"{d.day:02d}{d.month:02d}{d.year}")),
                       "dia_da_semana": d.isoweekday()}
    if concurso is not None:
        out["concurso"] = {"raiz": raiz_digital(int(concurso))}
    if (data and concurso is not None) or data:
        c = int(concurso) if concurso is not None else 0
        tabela = []
        for tid, t in tecnicas().items():
            if t["entrada"] == "número do concurso" and concurso is None:
                continue
            if t["tipo"] == "cruzamento" and concurso is None:
                continue
            try:
                tabela.append({"id": tid, "nome": t["nome"], "dezenas": aplicar(t, c, data)})
            except Exception:
                continue
        out["tecnicas"] = tabela[:40]
    return out


# ------------------------------------------------------------------ numerologia pessoal do ASTRAL medida contra o acaso
def medir_pessoal(resultados, datas, nascimento, ponte, nivel=0.05):
    """3 bases (ano pessoal, mês pessoal, dia pessoal, pela numerologia do ASTRAL) × 3 mapeamentos = 9 técnicas, aplicadas só aos concursos de data POSTERIOR ao nascimento.
    A data de nascimento só vive durante o cálculo (não é guardada). Cada data de nascimento experimentada é outro conjunto de técnicas: quem testa várias datas aumenta
    o número de recortes olhados (o resultado diz isso)."""
    nasc = _data(nascimento)
    por_concurso = {}
    for c, _d in resultados.lista:
        if c in datas and _data(datas[c]) >= nasc:
            por_concurso[c] = ponte.pessoal(nasc.isoformat(), datas[c])
    tecs = {f"pessoal_{b}+{m}": (b, m) for b in ("ano", "mes", "dia") for m in MAPEAMENTOS}
    linhas = []
    for tid, (b, m) in tecs.items():
        por_m, S, n = {}, 0, 0
        for c, d in resultados.lista:
            if c not in por_concurso:
                continue
            dz = MAPEAMENTOS[m][1](por_concurso[c][b])
            por_m[len(dz)] = por_m.get(len(dz), 0) + 1
            S += len(set(dz) & set(d))
            n += 1
        if not n:
            continue
        esperado = sum(mm * k * 6 / 60 for mm, k in por_m.items())
        cima, baixo, metodo = E.p_soma_mista(por_m, S)
        linhas.append({"id": tid, "nome": f"{b} pessoal (numerologia do ASTRAL) → {MAPEAMENTOS[m][0]}", "n": n, "acertos": S, "esperado": round(esperado, 2), "excesso": round(S - esperado, 2),
                       "p": min(1.0, 2 * min(cima, baixo)), "direcao": "acima" if cima < baixo else "abaixo", "metodo_do_p": metodo})
    if not linhas:
        raise ValueError("Nenhum concurso depois dessa data de nascimento.")
    qs = E.p_ajustado_bh([l["p"] for l in linhas])
    for l, q in zip(linhas, qs):
        l["p_ajustado"] = round(q, 4)
        l["p"] = round(l["p"], 4)
        l["veredito"] = "diferença detectável (a confirmar em dados novos)" if q <= nivel and l["n"] >= 30 else "igual ao acaso"
    linhas.sort(key=lambda l: l["p_ajustado"])
    return {"tecnicas_medidas": len(linhas), "concursos_medidos": len(por_concurso), "com_diferenca": sum(1 for l in linhas if l["veredito"] != "igual ao acaso"),
            "aviso": "A data de nascimento não foi guardada. Cada data experimentada é outro conjunto de 9 técnicas: testar várias datas aumenta a chance de achar algo só por sorte.",
            "chance_de_ao_menos_uma_parecer_especial_so_por_sorte": round(E.prob_algum_falso(len(linhas), nivel), 4), "linhas": linhas}


# ------------------------------------------------------------------ técnica criada pelo doug + registro CUMULATIVO de recortes olhados
OPERACOES = {"uniao": "união das dezenas das bases", "intersecao": "só as dezenas que todas as bases apontam"}


def montar_tecnica_do_doug(bases, mapeamento, operacao="uniao"):
    if not isinstance(bases, list) or not 1 <= len(bases) <= 3 or len(set(bases)) != len(bases) or any(b not in BASES for b in bases):
        raise ValueError("Escolha de 1 a 3 bases diferentes da lista.")
    if mapeamento not in MAPEAMENTOS or operacao not in OPERACOES:
        raise ValueError("Mapeamento ou operação desconhecidos.")
    bases = sorted(bases)
    if len(bases) == 1:
        operacao = "uniao"
    tid = "meu:" + "&".join(bases) + "+" + mapeamento + ("" if len(bases) == 1 else "+" + operacao)
    t = {"id": tid, "nome": "minha técnica: " + " E ".join(BASES[b][0] for b in bases) + " → " + MAPEAMENTOS[mapeamento][0] + ("" if len(bases) == 1 else " (" + OPERACOES[operacao] + ")"),
         "base": bases[0] if len(bases) == 1 else bases, "mapeamento": mapeamento, "entrada": "concurso e data", "tradicao": "técnica criada pelo doug", "fonte": "combinação de contas do banco",
         "licenca": "sem código de terceiros", "tipo": "simples" if len(bases) == 1 else "cruzamento", "operacao": operacao}
    return tid, t


def _registro_arq(pasta):
    return os.path.join(pasta, "recortes_olhados.json")


def registro_de_recortes(pasta):
    return armazem.ler(_registro_arq(pasta), {"tecnicas": {}})["tecnicas"]


def _registrar(pasta, linhas):
    reg = registro_de_recortes(pasta)
    for l in linhas:
        reg[l["id"]] = {"p": l["p"], "direcao": l["direcao"], "n": l["n"], "quando": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    armazem.gravar(_registro_arq(pasta), {"tecnicas": reg})
    return reg


def garantir_banco_no_registro(pasta, resultados, datas):
    """as 99 técnicas do banco contam como olhadas desde o começo: sem isso a primeira técnica do doug seria medida como se fosse a única."""
    reg = registro_de_recortes(pasta)
    faltam = [tid for tid in tecnicas() if tid not in reg]
    if faltam:
        _registrar(pasta, medir(resultados, datas, ids=faltam)["linhas"])
    return registro_de_recortes(pasta)


def medir_tecnica_do_doug(resultados, datas, pasta, bases, mapeamento, operacao="uniao", nivel=0.05):
    tid, t = montar_tecnica_do_doug(bases, mapeamento, operacao)
    garantir_banco_no_registro(pasta, resultados, datas)
    ja_olhada = tid in registro_de_recortes(pasta)
    r = medir(resultados, datas, ids=[tid], tecs={tid: t})
    if not r["linhas"] or r["linhas"][0]["n"] < 30:
        raise ValueError("Poucos concursos aplicáveis a esta técnica (a interseção deixou quase tudo vazio). Escolha outra combinação.")
    l = r["linhas"][0]
    reg = _registrar(pasta, [l])
    ids = list(reg)
    qs = dict(zip(ids, E.p_ajustado_bh([reg[i]["p"] for i in ids])))
    q = qs[tid]
    menores = sorted(ids, key=lambda i: reg[i]["p"])[:5]
    return {"id": tid, "nome": t["nome"], "ja_olhada_antes": ja_olhada, "n": l["n"], "acertos": l["acertos"], "esperado": l["esperado"], "excesso": l["excesso"], "p": l["p"], "direcao": l["direcao"],
            "recortes_olhados": len(reg), "p_ajustado": round(q, 4), "veredito": "diferença detectável (a confirmar em dados novos)" if q <= nivel and l["n"] >= 30 else "igual ao acaso",
            "chance_de_ao_menos_uma_parecer_especial_so_por_sorte": round(E.prob_algum_falso(len(reg), nivel), 4),
            "menores_p_do_registro": [{"id": i, "p": reg[i]["p"], "p_ajustado": round(qs[i], 4)} for i in menores],
            "aviso": f"Você já olhou {len(reg)} técnicas (as 99 do banco contam). A correção considera todas, não só esta."}
