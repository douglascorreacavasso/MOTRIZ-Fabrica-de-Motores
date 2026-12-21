# -*- coding: utf-8 -*-
"""LABORATÓRIO ESOTÉRICO · MOTOR 2.0 DE SIGILOS E ESTUDOS DE PONTO (07/12/2026).
Autoria: código escrito por Claude a partir da especificação "Reconstrução dos quatro motores de geração simbólica — Laboratório Esotérico V2",
que o doug trouxe do GPT em 06/12/2026, e do feedback do doug (mandala pela frequência da intenção, letra que representa a frase inteira,
duas palavras = dois desenhos sobrepostos com conexão, geometria sagrada alinhada dentro do círculo, estilização). Nada daqui é aprendizado do Nerael.

O que este motor faz (seções da especificação entre parênteses):
 - INTERPRETADOR (3): quebra a frase em conceitos com papel (estado, ação, qualificador), peso e letras; modos literal, semântico e composto.
 - MOTOR 01 (4): monograma por palavra com as 5 receitas M01-A..E; funde traços compatíveis (ângulo < 8°, distância < 3%, sobreposição > 65%)
   e guarda de que letra veio cada traço.
 - MOTOR 02 (5): roda de 26 letras com um percurso POR PALAVRA (não um percurso só), 7 padrões de composição, letras repetidas tratadas,
   conexões escolhidas pela função de custo C = 0,35D + 0,30I + 0,20A + 0,15O.
 - MOTOR 03 (6): os 7 quadrados de Agrippa conferidos pelas somas antes do uso; percurso por palavra; 7 receitas QP-01..07; células repetidas
   guardadas como 'celula_compartilhada'. A matriz nunca é embaralhada.
 - MOTOR 04 (7-10): composição em 7 camadas (P = B+E+G+N+S+C+T), 12 moldes, 10 receitas INT-01..10 que reutilizam a geometria dos três primeiros,
   âncoras com tipo e direção, encaixe por t = a - sR(θ)b, curvas de ligação com tangente contínua.
 - CONTROLE (12-13): 5 níveis de complexidade; 5 a 10 candidatos por pedido; nota Q = 0,25L+0,20U+0,20F+0,15S+0,10H+0,10R menos
   P = 0,35I+0,25D+0,20O+0,20V; escolhe o melhor e mostra a conta.
 - DADOS (14): cada módulo sai no formato comum (geometria, âncoras, transformações, relações, restrições, proveniência).
HONESTIDADE: as receitas, pesos e moldes são propostas de engenharia, não regras antigas. O estudo de ponto é composição gráfica, não ponto riscado
religioso (que é traçado pela entidade, com pemba, no culto). A "frequência da intenção" é um número simbólico tirado das letras, não frequência física.
O programa não promete efeito no mundo."""
import hashlib
import json
import math
import random

from . import padroes_sigilos as P
from .sigilos_mesa import _forma, sem_acento

VERSAO = "2.0"
W = 400.0
CX = CY = 200.0
R_CONT = 182.0          # raio do contorno
R0 = 160.0              # raio útil dentro do contorno

# ============================================================================ 3. interpretador
STOP = set("""eu tu ele ela nos vos eles elas voce estou esta estao estamos sou somos e o a os as um uma uns umas de do da dos das em no na nos nas
com por para pra pelo pela pelos pelas que se me te lhe meu minha meus minhas seu sua seus suas ao aos mais muito bem sei tenho tem ter ser estar
como quando onde isto isso aquilo ja agora sempre cada todo toda todos todas tudo ou mas tambem nosso nossa""".split())
VERBOS = set("""respiro respirar estudo estudar entendo entender lembro lembrar aprendo aprender ajo agir durmo dormir acordo acordar avanca avancar
cuido cuidar cresce crescer cresco relaciono relacionar falo falar escuto escutar surgem surgir realizo realizar decido decidir reconheco reconhecer
comeco comecar protejo proteger digo dizer faco fazer sinto sentir penso pensar crio criar venco vencer curo curar recebo receber abro abrir sigo seguir
conquisto conquistar mereco merecer atraio atrair amo amar ganho ganhar vivo viver consigo conseguir posso poder quero querer escolho escolher
organizo organizar termino terminar concentro concentrar guardo guardar memorizo memorizar leio ler escrevo escrever relaxo relaxar aceito aceitar
perdoo perdoar agradeco agradecer confio confiar descansar avanço brilho brilhar realiza""".split())
NAO_VERBO = set("lugar mulher prazer olhar poder dever ser estar lar mar par altar".split())
SUF_QUALI = ("idade", "eza", "anca", "ancia", "encia", "mente", "dao", "ude", "ia")
PESOS = {"estado": 1.0, "acao": 0.8, "qualificador": 0.7, "complemento": 0.6, "ligacao": 0.3}
PAPEL_NOME = {"estado": "estado desejado (núcleo)", "acao": "ação", "qualificador": "qualificador", "complemento": "complemento", "ligacao": "palavra de ligação"}

# perfis de intenção: o que muda o DESENHO de uma intenção para outra (planeta, molde, geometria, contorno, ornamento, símbolos)
# 'onda' = amplitude da ondulação do contorno pela frequência (0 = círculo perfeito); 'lados' = polígono de geometria sagrada
PERFIS = {
    "calma": {"nome": "Calma", "nucleo": "calma", "raizes": ["calm", "tranquil", "seren", "paz", "respir", "relax", "suave"], "planeta": "lua",
              "molde": "espiralado", "receita": "INT-01", "onda": .022, "lados": 6, "conector": "curva", "ornamento": "ondas", "simbolos": ["ondas", "espiral", "lua"],
              "descricao": "espiral, ondas e arcos interligados"},
    "foco": {"nome": "Foco no estudo", "nucleo": "foco", "raizes": ["foco", "estud", "clarez", "entend", "concentr", "atenc"], "planeta": "sol",
             "molde": "radial", "receita": "INT-09", "onda": 0.0, "lados": 8, "conector": "reto", "ornamento": "seta_dentro", "simbolos": ["seta", "sol", "estrela6"],
             "descricao": "estrutura convergente, com núcleo e direções coordenadas"},
    "memoria": {"nome": "Memória", "nucleo": "memória", "raizes": ["memor", "lembr", "aprend", "record", "guard"], "planeta": "mercurio",
                "molde": "orbital", "receita": "INT-06", "onda": .012, "lados": 7, "conector": "curva", "ornamento": "laco", "simbolos": ["espiral", "estrela6"],
                "descricao": "laços de retorno e eixos de conexão"},
    "coragem": {"nome": "Coragem", "nucleo": "coragem", "raizes": ["corag", "firm", "ajo", "agir", "forc", "ousad", "venc"], "planeta": "marte",
                "molde": "axial", "receita": "INT-04", "onda": .038, "lados": 5, "conector": "reto", "ornamento": "seta_fora", "simbolos": ["tridente", "raio", "espadim"],
                "descricao": "eixo ascendente, diagonais cruzadas e base firme"},
    "protecao": {"nome": "Proteção e segurança", "nucleo": "proteção", "raizes": ["prote", "segur", "defe", "guard", "abrig"], "planeta": "saturno",
                 "molde": "quadrangular", "receita": "INT-05", "onda": 0.0, "lados": 4, "duplo": True, "conector": "reto", "ornamento": "trava",
                 "simbolos": ["cruz", "triangulo", "estrela5"], "descricao": "contorno fechado, estrutura dupla e travamentos"},
    "limites": {"nome": "Limites", "nucleo": "limite", "raizes": ["limit", "gentil", "recus"], "planeta": "saturno",
                "molde": "bilateral", "receita": "INT-07", "onda": .018, "lados": 3, "conector": "reto", "ornamento": "colchete", "simbolos": ["cruz", "espadim"],
                "descricao": "fronteiras laterais, abertura controlada e terminais"},
    "sono": {"nome": "Sono e sonhos", "nucleo": "sono", "raizes": ["sono", "dorm", "durm", "sonh"], "planeta": "lua",
             "molde": "concentrico", "receita": "INT-09", "onda": .01, "lados": 7, "conector": "curva", "ornamento": "lua", "simbolos": ["lua", "estrela5"],
             "descricao": "lua dominante, curva de repouso e ornamentos ligados"},
    "trabalho": {"nome": "Trabalho com constância", "nucleo": "trabalho", "raizes": ["trabalh", "avanc", "ordem", "constan", "projet", "tarefa"], "planeta": "jupiter",
                 "molde": "labirintico", "receita": "INT-02", "onda": .015, "lados": 4, "conector": "reto", "ornamento": "degrau", "simbolos": ["triangulo", "seta"],
                 "descricao": "grade estrutural, progressão e eixo de continuidade"},
    "dinheiro": {"nome": "Cuidar do dinheiro", "nucleo": "dinheiro", "raizes": ["dinheir", "prosper", "riquez", "ganh", "cresc"], "planeta": "jupiter",
                 "molde": "ramificado", "receita": "INT-03", "onda": .02, "lados": 8, "conector": "curva", "ornamento": "folha", "simbolos": ["folha", "sol"],
                 "descricao": "tronco e ramos que crescem a partir do núcleo"},
    "relacoes": {"nome": "Relações", "nucleo": "relação", "raizes": ["relacion", "afeto", "amor", "amo", "respeit", "verdad", "amiz"], "planeta": "venus",
                 "molde": "entrelacado", "receita": "INT-07", "onda": .02, "lados": 6, "conector": "curva", "ornamento": "coracao", "simbolos": ["coracao", "estrela5"],
                 "descricao": "dois campos entrelaçados com um centro comum"},
    "comunicacao": {"nome": "Falar e escutar", "nucleo": "comunicação", "raizes": ["fal", "escut", "comunic", "dialog", "voz", "palavr"], "planeta": "mercurio",
                    "molde": "triangular", "receita": "INT-04", "onda": .016, "lados": 3, "conector": "curva", "ornamento": "seta_fora", "simbolos": ["seta", "ondas"],
                    "descricao": "triângulo de troca: falar, escutar e entender"},
    "criatividade": {"nome": "Criatividade", "nucleo": "criação", "raizes": ["ideia", "cri", "imagin", "inspir", "realiz", "livre"], "planeta": "venus",
                     "molde": "hexagonal", "receita": "INT-10", "onda": .03, "lados": 6, "conector": "curva", "ornamento": "estrela", "simbolos": ["estrela6", "espiral", "folha"],
                     "descricao": "hexágono aberto com ramos livres"},
    "saude": {"nome": "Disposição e saúde", "nucleo": "saúde", "raizes": ["saud", "corpo", "disposic", "energi", "cur", "vital"], "planeta": "sol",
              "molde": "radial", "receita": "INT-03", "onda": .02, "lados": 12, "conector": "curva", "ornamento": "sol", "simbolos": ["sol", "folha"],
              "descricao": "raios do centro para fora, como luz"},
    "intuicao": {"nome": "Intuição", "nucleo": "intuição", "raizes": ["intui", "seren", "sent", "percep", "decid"], "planeta": "lua",
                 "molde": "orbital", "receita": "INT-08", "onda": .014, "lados": 9, "conector": "curva", "ornamento": "lua", "simbolos": ["lua", "estrela6"],
                 "descricao": "órbitas em volta de um centro silencioso"},
    "gratidao": {"nome": "Gratidão", "nucleo": "gratidão", "raizes": ["gratid", "agradec", "reconhec", "obrigad"], "planeta": "jupiter",
                 "molde": "concentrico", "receita": "INT-05", "onda": .012, "lados": 12, "conector": "curva", "ornamento": "sol", "simbolos": ["sol", "coracao"],
                 "descricao": "anéis que se abrem do centro para fora"},
    "recomeco": {"nome": "Recomeço", "nucleo": "recomeço", "raizes": ["comec", "recomec", "novo", "leveza", "confi", "renov"], "planeta": "sol",
                 "molde": "espiralado", "receita": "INT-06", "onda": .025, "lados": 5, "conector": "curva", "ornamento": "seta_fora", "simbolos": ["espiral", "folha"],
                 "descricao": "espiral que sai do centro e abre caminho"},
}
LIVRE = {"nome": "Intenção livre", "nucleo": None, "raizes": [], "planeta": None, "molde": None, "receita": "INT-10", "onda": .02, "lados": None,
         "conector": "curva", "ornamento": "pontos", "simbolos": ["estrela5", "espiral"], "descricao": "estrutura escolhida pela frequência da frase"}

MOLDES = ["axial", "radial", "bilateral", "concentrico", "triangular", "quadrangular", "hexagonal", "espiralado", "orbital", "labirintico", "ramificado", "entrelacado"]
MOLDE_NOME = {"axial": "Axial", "radial": "Radial", "bilateral": "Bilateral", "concentrico": "Concêntrico", "triangular": "Triangular", "quadrangular": "Quadrangular",
              "hexagonal": "Hexagonal", "espiralado": "Espiralado", "orbital": "Orbital", "labirintico": "Labiríntico", "ramificado": "Ramificado", "entrelacado": "Entrelaçado"}
RECEITAS_INT = {
    "INT-01": "Núcleo monográfico: monograma central, rodas em volta, símbolos na periferia",
    "INT-02": "Esqueleto planetário: o percurso do quadrado vira a estrutura, monograma no núcleo",
    "INT-03": "Radial semântico: uma subfigura para cada conceito",
    "INT-04": "Dupla identidade: monograma e roda ligados por um eixo",
    "INT-05": "Selo concêntrico: monograma dentro, roda no meio, quadrado por fora",
    "INT-06": "Fusão por vértices: as âncoras dos três motores viram uma só",
    "INT-07": "Entrelaçamento: módulos em regiões complementares, um sobre o outro",
    "INT-08": "Fronteira simbólica: o percurso da roda vira o contorno, o resto dentro",
    "INT-09": "Composição hierárquica: conceito principal grande, ações médias, qualificadores menores",
    "INT-10": "Composição adaptativa: o programa testa as outras e fica com a de maior nota",
}
COMPLEXIDADE = {  # (módulos, conectores, ornamentos) — faixas da seção 12
    "simples": {"nome": "Simples", "mod": (0, 2), "con": (0, 2), "orn": (0, 0)},
    "moderado": {"nome": "Moderado", "mod": (2, 4), "con": (1, 4), "orn": (0, 3)},
    "elaborado": {"nome": "Elaborado", "mod": (3, 6), "con": (3, 8), "orn": (2, 6)},
    "complexo": {"nome": "Complexo", "mod": (5, 10), "con": (5, 15), "orn": (4, 12)},
    "ornamental": {"nome": "Ornamental", "mod": (8, 16), "con": (8, 24), "orn": (8, 20)},
}
PADROES_RODA = ["radial", "vertical", "horizontal", "triangular", "concentrico", "bilateral", "orbital"]
RECEITAS_QP = {"QP-01": "Literal: a frase inteira num percurso", "QP-02": "Segmentada: um percurso por palavra na mesma matriz",
               "QP-03": "Modular: cada percurso tirado da matriz e reorganizado", "QP-04": "Sobreposição controlada: células comuns marcadas",
               "QP-05": "Hierárquica: conceito principal maior", "QP-06": "Perimetral: módulos em volta do núcleo",
               "QP-07": "Integrada: o percurso vira estrutura (use a composição integrada)"}
RELACOES = {("estado", "acao"): "ligação direta", ("acao", "qualificador"): "percurso direcional", ("estado", "qualificador"): "ramificação",
            ("acao", "acao"): "encadeamento", ("estado", "estado"): "conexão bilateral", ("estado", "complemento"): "ramificação",
            ("acao", "complemento"): "ramificação", ("qualificador", "qualificador"): "âncora compartilhada", ("complemento", "complemento"): "encadeamento"}


def _norm(w):
    return sem_acento(w).lower()


def _letras(txt):
    return [c for c in sem_acento(txt) if "A" <= c <= "Z"]


def letras_do_conceito(txt, tirar_vogais=True):
    vistos, out = set(), []
    for c in _letras(txt):
        if c in vistos or (tirar_vogais and c in "AEIOU"):
            continue
        vistos.add(c)
        out.append(c)
    if not out:
        out = list(dict.fromkeys(_letras(txt)))
    return out


def frequencia(frase):
    """'frequência' simbólica da intenção: soma das letras (A=1 … Z=26), raiz (1 a 9) e número de ondas do contorno. Número simbólico, não físico."""
    soma = sum(ord(c) - 64 for c in _letras(frase))
    raiz = 1 + ((soma - 1) % 9) if soma else 9
    ondas = 2 * raiz + 4
    passos = []
    s = soma
    while s > 9:
        d = sum(int(x) for x in str(s))
        passos.append(f"{s} → {d}")
        s = d
    return {"soma": soma, "raiz": raiz, "ondas": ondas, "conta": " ; ".join(passos) or str(soma)}


def detectar_intencao(tokens_norm):
    melhor, pontos = None, 0
    for k, p in PERFIS.items():
        n = sum(1 for t in tokens_norm for r in p["raizes"] if t.startswith(r) or (len(r) >= 4 and r in t))
        if n > pontos:
            melhor, pontos = k, n
    return melhor


def _papel(t, prev):
    if t in STOP:
        return "ligacao"
    if t in VERBOS or (len(t) >= 5 and t.endswith(("ar", "er", "ir")) and t not in NAO_VERBO):
        return "acao"
    if prev == "com" or t.endswith(SUF_QUALI):
        return "qualificador"
    return "complemento"


def interpretar(frase, intencao=None, modo="semantico", tirar_vogais=True):
    """3. quebra a frase em conceitos. modo: literal (todas as palavras), semantico (conceitos principais) ou composto (conceitos + frase inteira)."""
    frase = " ".join(str(frase or "").split())[:200]
    palavras = [w.strip(".,;:!?\"'()") for w in frase.split()]
    palavras = [w for w in palavras if _letras(w)]
    if not palavras:
        raise ValueError("Escreva uma frase com letras.")
    if modo not in ("literal", "semantico", "composto"):
        raise ValueError("Modo é literal, semantico ou composto.")
    norm = [_norm(w) for w in palavras]
    det = intencao if intencao in PERFIS else detectar_intencao(norm)
    perfil = PERFIS.get(det, LIVRE)
    toks = []
    for i, (w, t) in enumerate(zip(palavras, norm)):
        prev = norm[i - 1] if i else ""
        papel = _papel(t, prev)
        nucleo_ok = papel == "complemento" or (papel == "qualificador" and not t.endswith(SUF_QUALI))
        if nucleo_ok and det and any(t.startswith(r) for r in PERFIS[det]["raizes"]):
            papel = "estado"
        toks.append({"texto": w, "norm": t, "papel": papel, "ordem": i})
    conceitos = []
    if modo == "literal":
        conceitos = [dict(x) for x in toks]
        if not any(c["papel"] == "estado" for c in conceitos):
            c0 = next((c for c in conceitos if c["papel"] == "complemento"), None) or next((c for c in conceitos if c["papel"] != "ligacao"), conceitos[0])
            c0["papel"] = "estado"
    else:
        usados = set()

        def pega(papel, excluir=()):
            for x in toks:
                if x["papel"] == papel and x["ordem"] not in usados and x["norm"] not in excluir:
                    usados.add(x["ordem"])
                    return dict(x)
            return None
        est = pega("estado")
        if est is None and perfil["nucleo"]:
            igual = next((x for x in toks if x["norm"] == _norm(perfil["nucleo"]) and x["ordem"] not in usados), None)
            if igual:
                usados.add(igual["ordem"])
                est = dict(igual, papel="estado")
        if est is None and perfil["nucleo"]:
            est = {"texto": perfil["nucleo"], "norm": _norm(perfil["nucleo"]), "papel": "estado", "ordem": -1, "da_intencao": True}
        if est is None:
            est = pega("complemento") or dict(next(x for x in toks if x["papel"] != "ligacao") if any(x["papel"] != "ligacao" for x in toks) else toks[0])
            est["papel"] = "estado"
            usados.add(est["ordem"])
        conceitos.append(est)
        ac = pega("acao")
        if ac:
            conceitos.append(ac)
        q = pega("qualificador") or pega("estado") or pega("complemento")
        if q:
            q["papel"] = "qualificador"
            conceitos.append(q)
    for c in conceitos:
        c["peso"] = PESOS[c["papel"]]
        c["letras"] = letras_do_conceito(c["texto"], tirar_vogais)
        c.setdefault("da_intencao", False)
    conceitos = conceitos[:12]
    freq = frequencia(frase)
    return {"frase": frase, "modo": modo, "intencao": det or "livre", "intencao_nome": perfil["nome"], "perfil": perfil, "conceitos": conceitos,
            "frequencia": freq, "tirar_vogais": tirar_vogais,
            "planeta": perfil["planeta"] or P.PLANETAS[(freq["raiz"] - 1) % 7]["id"],
            "estrutura": perfil["descricao"]}


# ============================================================================ geometria básica
def _rot(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def _circ(cx, cy, r, n=72, a0=0.0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def _poli(cx, cy, r, lados, giro=-math.pi / 2, passo=1):
    """polígono regular (passo=1) ou estrela {lados/passo}"""
    pts, k, vistos = [], 0, 0
    while True:
        a = giro + 2 * math.pi * (k % lados) / lados
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        k += passo
        vistos += 1
        if k % lados == 0 or vistos > lados + 1:
            a = giro
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            break
    return pts


def _bez(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (k / n for k in range(n + 1))]


def _cruza(a, b, c, d):
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = ccw(c, d, a), ccw(c, d, b), ccw(a, b, c), ccw(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _segs(pts):
    return [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


def _caixa(tracos):
    xs = [p[0] for t in tracos for p in t["pts"]]
    ys = [p[1] for t in tracos for p in t["pts"]]
    if not xs:
        return (0, 0, 0, 0)
    return (min(xs), min(ys), max(xs), max(ys))


# ============================================================================ formato comum de módulo (seção 14)
def _modulo(id_, motor, conceito, tracos, ancoras, extra=None):
    m = {"id": id_, "motor": motor, "palavra": conceito["texto"].upper(), "papel_semantico": conceito["papel"], "peso": conceito["peso"],
         "geometria_original": tracos, "ancoras": ancoras, "transformacoes": [], "relacoes": [],
         "restricoes": {"preservar_ordem": True, "preservar_topologia": True, "permitir_rotacao": True, "permitir_escala_uniforme": True, "permitir_deformacao_livre": False},
         "proveniencia": {"frase_original": "", "letras_utilizadas": list(conceito["letras"]), "matriz_original": None, "regra_de_conversao": "", "receita": "",
                          "versao_motor": VERSAO, "da_intencao": conceito.get("da_intencao", False)}}
    if extra:
        for k, v in extra.items():
            if k == "proveniencia":
                m["proveniencia"].update(v)
            else:
                m[k] = v
    return m


def _ancora(x, y, tipo, origem, cx=0.0, cy=0.0):
    dx, dy = x - cx, y - cy
    n = math.hypot(dx, dy) or 1.0
    return {"x": round(x, 4), "y": round(y, 4), "tipo": tipo, "dir": (round(dx / n, 4), round(dy / n, 4)), "capacidade": 2 if tipo in ("vertice", "axial", "central") else 1, "origem": origem}


# ============================================================================ 4. MOTOR 01 — monograma com fusão de traços
HASTE = {"B": 0, "D": 0, "E": 0, "F": 0, "H": 0, "K": 0, "L": 0, "P": 0, "R": 0, "I": .5, "T": .5}
CURVA_F = set("OQDBPR")
DIAG = set("AKMNVWXYZ")
CURVA_A = set("CGJSU")


def _receita_monograma(letras):
    h = sum(1 for c in letras if c in HASTE)
    cf = sum(1 for c in letras if c in CURVA_F | CURVA_A)
    dg = sum(1 for c in letras if c in DIAG)
    if len(letras) <= 2 and len(letras) == 2 and h < 2:
        return "M01-D"
    if h >= 2:
        return "M01-A"
    if cf >= 2:
        return "M01-B"
    if dg >= 2:
        return "M01-C"
    return "M01-A" if h else "M01-B"


def _fundir(tracos_letra):
    """4.4: funde segmentos de letras diferentes quando ângulo < 8°, distância < 3% e sobreposição > 65% do menor. Devolve tracos e quantas fusões."""
    segs = []  # (p, q, letra, id_poli, i)
    for pi, t in enumerate(tracos_letra):
        for i, (p, q) in enumerate(_segs(t["pts"])):
            segs.append([p, q, t["letra"], pi, i, False, None])
    fusoes = []
    for a in range(len(segs)):
        if segs[a][5]:
            continue
        for b in range(a + 1, len(segs)):
            if segs[b][5] or segs[a][2] == segs[b][2]:
                continue
            p1, q1, p2, q2 = segs[a][0], segs[a][1], segs[b][0], segs[b][1]
            u = (q1[0] - p1[0], q1[1] - p1[1])
            v = (q2[0] - p2[0], q2[1] - p2[1])
            lu, lv = math.hypot(*u), math.hypot(*v)
            if lu < 1e-6 or lv < 1e-6:
                continue
            ang = math.degrees(math.acos(min(1.0, abs(u[0] * v[0] + u[1] * v[1]) / (lu * lv))))
            if ang >= 8:
                continue
            longo, curto = (segs[a], segs[b]) if lu >= lv else (segs[b], segs[a])
            lp, lq = longo[0], longo[1]
            d = (lq[0] - lp[0], lq[1] - lp[1])
            ld = math.hypot(*d)
            nx, ny = -d[1] / ld, d[0] / ld
            dist = max(abs((c[0] - lp[0]) * nx + (c[1] - lp[1]) * ny) for c in (curto[0], curto[1]))
            if dist >= 0.03:
                continue
            t0 = ((curto[0][0] - lp[0]) * d[0] + (curto[0][1] - lp[1]) * d[1]) / ld
            t1 = ((curto[1][0] - lp[0]) * d[0] + (curto[1][1] - lp[1]) * d[1]) / ld
            lo, hi = max(0.0, min(t0, t1)), min(ld, max(t0, t1))
            l_curto = abs(t1 - t0) or 1e-9
            if (hi - lo) / l_curto <= 0.65:
                continue
            curto[5] = True
            curto[6] = longo[2]
            fusoes.append({"letra_que_cedeu": curto[2], "letra_que_ficou": longo[2], "angulo": round(ang, 2), "distancia": round(dist, 4)})
            if curto is segs[a]:
                break
    out = []
    for pi, t in enumerate(tracos_letra):
        atual = []
        for s in (x for x in segs if x[3] == pi):
            if s[5]:
                if len(atual) >= 2:
                    out.append({"pts": atual, "letra": t["letra"]})
                atual = []
                continue
            if not atual:
                atual = [s[0], s[1]]
            else:
                atual.append(s[1])
        if len(atual) >= 2:
            out.append({"pts": atual, "letra": t["letra"]})
    return out, fusoes


def gerar_monograma(conceito, fundir=True, receita=None):
    """um monograma por palavra/conceito; coordenadas locais em [-0,5; 0,5]"""
    letras = conceito["letras"]
    rec = receita or _receita_monograma(letras)
    tracos = []
    n = len(letras)
    for k, c in enumerate(letras):
        base = P.TRACOS.get(c)
        if not base:
            continue
        if rec == "M01-A":
            if c in HASTE:
                sx = 0.55 if HASTE[c] == 0 else 0.8
                for linha in base:
                    tracos.append({"pts": [(0.5 + (x - HASTE[c]) * sx, y) for x, y in linha], "letra": c})
                continue
            s = 0.62
            ox, oy = (1 - s) / 2, (1 - s) / 2
        elif rec == "M01-B":
            if c in CURVA_F | CURVA_A:
                s = max(0.55, 1.0 - 0.14 * sum(1 for x in letras[:k] if x in CURVA_F | CURVA_A))
            else:
                s = 0.7
            ox, oy = (1 - s) / 2, (1 - s) / 2
        elif rec == "M01-C":
            s = 1.0 if c in DIAG else 0.7
            ox, oy = (1 - s) / 2, (1 - s) / 2
        else:  # M01-D bilateral: eixo no meio, uma letra de cada lado
            s = 1.0
            ox, oy = 0.0, 0.0
            sx = 0.47
            for linha in base:
                pts = [(x * sx + (0.03 if k % 2 == 0 else 0.5), y) for x, y in linha]
                tracos.append({"pts": pts, "letra": c})
            continue
        for linha in base:
            pts = [(x * s + ox, y * s + oy) for x, y in linha]
            tracos.append({"pts": pts, "letra": c})
    if rec == "M01-D":
        tracos.append({"pts": [(0.5, 0.0), (0.5, 1.0)], "letra": "|"})
    fusoes = []
    if fundir and n > 1:
        tracos, fusoes = _fundir(tracos)
    xs = [x for t in tracos for x, _ in t["pts"]]
    ys = [y for t in tracos for _, y in t["pts"]]
    ext = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    loc = [{"pts": [(round((x - mx) / ext, 4), round((y - my) / ext, 4)) for x, y in t["pts"]], "letra": t["letra"]} for t in tracos]
    if fundir and n > 1:
        # depois de ajustar a escala, a fusão roda de novo até não achar mais nada (bancada de 100 mil de 07/12: 1 caso em 15 mil sobrava)
        for _ in range(4):
            tr2, f2 = _fundir([{"pts": [(x + .5, y + .5) for x, y in t["pts"]], "letra": t["letra"]} for t in loc])
            if not f2:
                break
            fusoes += f2
            loc = [{"pts": [(round(x - .5, 4), round(y - .5, 4)) for x, y in t["pts"]], "letra": t["letra"]} for t in tr2]
    cont = {}
    for t in loc:
        for p in (t["pts"][0], t["pts"][-1]):
            kp = (round(p[0], 3), round(p[1], 3))
            cont[kp] = cont.get(kp, 0) + 1
    anc = [_ancora(x, y, "terminal", "monograma") for (x, y), v in cont.items() if v == 1][:10]
    anc += [_ancora(0, -.5, "axial", "monograma"), _ancora(0, .5, "axial", "monograma"), _ancora(0, 0, "central", "monograma")]
    passos = [f"letras de {conceito['texto'].upper()} sem repetir{' e sem vogais' if conceito['letras'] and all(c not in 'AEIOU' for c in conceito['letras']) else ''}: {' '.join(letras)}",
              f"receita {rec} ({ {'M01-A': 'haste compartilhada', 'M01-B': 'curva compartilhada', 'M01-C': 'fusão diagonal', 'M01-D': 'monograma bilateral'}.get(rec, rec)})",
              f"{len(fusoes)} traço(s) fundido(s) com outra letra (ângulo < 8°, distância < 3%, sobreposição > 65%)" if fundir else "fusão desligada"]
    return _modulo(f"MON-{conceito['texto'].upper()}", "letras_condensadas", conceito, loc, anc,
                   {"receita": rec, "fusoes": fusoes, "passos": passos, "proveniencia": {"regra_de_conversao": "traço de cada letra (alfabeto A-Z do Laboratório)", "receita": rec}})


# ============================================================================ 5. MOTOR 02 — roda modular
def _pos_roda(c, r=0.5):
    i = ord(c) - 65
    a = 2 * math.pi * i / 26 - math.pi / 2
    return (r * math.cos(a), r * math.sin(a))


def gerar_roda(conceito):
    letras = [c for c in _letras(conceito["texto"]) if not (c in "AEIOU" and any(x not in "AEIOU" for x in _letras(conceito["texto"])))] \
        if conceito["letras"] and all(c not in "AEIOU" for c in conceito["letras"]) else _letras(conceito["texto"])
    seq, lacos, reuso, vistos = [], [], [], {}
    for k, c in enumerate(letras):
        if seq and seq[-1] == c:
            lacos.append(c)  # 5.5: duas iguais seguidas = laço
            continue
        if c in vistos:
            reuso.append({"letra": c, "ordem": k})
        vistos[c] = k
        seq.append(c)
    pts = [_pos_roda(c) for c in seq]
    tracos = []
    if len(pts) >= 2:
        tracos.append({"pts": pts, "letra": "".join(seq)})
    else:
        tracos.append({"pts": _circ(pts[0][0], pts[0][1], .06, 18), "letra": seq[0]})
    for c in lacos:
        x, y = _pos_roda(c)
        tracos.append({"pts": _circ(x * 1.1, y * 1.1, .045, 18), "letra": c + c, "tipo": "laco"})
    marcas = [{"tipo": "inicio", "x": pts[0][0], "y": pts[0][1]}]
    if len(pts) >= 2:
        marcas.append({"tipo": "fim", "x": pts[-1][0], "y": pts[-1][1], "de": pts[-2]})
    anc = [_ancora(pts[0][0], pts[0][1], "terminal", "roda:início"), _ancora(pts[-1][0], pts[-1][1], "terminal", "roda:fim"), _ancora(0, 0, "central", "roda")]
    anc += [_ancora(x, y, "vertice", "roda") for x, y in pts[1:-1]][:8]
    passos = [f"{conceito['texto'].upper()} na roda de 26 letras: {' → '.join(seq)}",
              f"{len(lacos)} letra(s) repetida(s) em seguida viraram laço; {len(reuso)} retorno(s) reaproveitaram o nó já usado"]
    return _modulo(f"RODA-{conceito['texto'].upper()}", "roda_letras", conceito, tracos, anc,
                   {"marcas": marcas, "sequencia": seq, "reuso": reuso, "passos": passos,
                    "proveniencia": {"regra_de_conversao": "θ = 2πi/26 − π/2 (A no topo)", "letras_utilizadas": seq}})


# ============================================================================ 6. MOTOR 03 — quadrados planetários
def validar_matrizes():
    out = {}
    for p in P.PLANETAS:
        m = P.QUADRADOS[p["id"]]
        n = len(m)
        M = n * (n * n + 1) // 2
        ok = all(len(l) == n for l in m) and sorted(v for l in m for v in l) == list(range(1, n * n + 1))
        ok = ok and all(sum(l) == M for l in m) and all(sum(m[i][j] for i in range(n)) == M for j in range(n))
        ok = ok and sum(m[i][i] for i in range(n)) == M and sum(m[i][n - 1 - i] for i in range(n)) == M
        out[p["id"]] = {"ordem": n, "constante": M, "total": n * n * (n * n + 1) // 2, "valida": ok}
    return out


_VALIDAS = validar_matrizes()


def gerar_quadrado(conceito, planeta="lua", codificacao="capacidade"):
    if planeta not in P.QUADRADOS:
        raise ValueError("Planeta desconhecido.")
    if not _VALIDAS[planeta]["valida"]:
        raise ValueError("A matriz deste planeta não passou na conferência das somas.")
    m = P.QUADRADOS[planeta]
    n = len(m)
    onde = {m[i][j]: (i, j) for i in range(n) for j in range(n)}
    letras = conceito["letras"]
    vals = []
    for c in letras:
        i = ord(c) - 64
        v = 1 + ((i - 1) % (n * n)) if codificacao == "capacidade" else 1 + ((i - 1) % 9)
        vals.append(v)
    cel = [onde[v] for v in vals]
    pts, lacos = [], []
    for k, (i, j) in enumerate(cel):
        p = ((j + .5) / n - .5, (i + .5) / n - .5)
        if pts and pts[-1] == p:
            lacos.append(p)
            continue
        pts.append(p)
    comp = {}
    for k, v in enumerate(vals):
        comp.setdefault(v, []).append({"letra": letras[k], "ordem": k + 1})
    compart = [{"celula": v, "ocorrencias": oc, "tipo": "celula_compartilhada"} for v, oc in comp.items() if len(oc) > 1]
    tracos = [{"pts": pts, "letra": "".join(letras)}] if len(pts) >= 2 else [{"pts": _circ(pts[0][0], pts[0][1], .05, 16), "letra": letras[0]}]
    for (x, y) in lacos:
        tracos.append({"pts": _circ(x + .03, y - .03, .03, 14), "letra": "laço", "tipo": "laco"})
    for c in compart:
        i, j = onde[c["celula"]]
        x, y = (j + .5) / n - .5, (i + .5) / n - .5
        tracos.append({"pts": _circ(x, y, .022 + .012 * len(c["ocorrencias"]), 12), "letra": "comum", "tipo": "marca"})
    marcas = [{"tipo": "inicio", "x": pts[0][0], "y": pts[0][1]}]
    if len(pts) >= 2:
        marcas.append({"tipo": "fim", "x": pts[-1][0], "y": pts[-1][1], "de": pts[-2]})
    anc = [_ancora(pts[0][0], pts[0][1], "terminal", "quadrado:início"), _ancora(pts[-1][0], pts[-1][1], "terminal", "quadrado:fim"), _ancora(0, 0, "central", "quadrado")]
    anc += [_ancora(x, y, "vertice", "quadrado") for x, y in pts[1:-1]][:8]
    nome = next(p["nome"] for p in P.PLANETAS if p["id"] == planeta)
    regra = "v = 1 + ((i − 1) mod n²) (adaptação ao número de casas, proposta computacional)" if codificacao == "capacidade" else "v = 1 + ((i − 1) mod 9) (redução de 1 a 9)"
    passos = [f"{conceito['texto'].upper()}: {' '.join(letras)} → números {' → '.join(map(str, vals))} ({regra})",
              f"percurso nas casas do quadrado de {nome} ({n}×{n}, soma {_VALIDAS[planeta]['constante']} por linha, conferida)",
              f"{len(compart)} casa(s) usada(s) por mais de uma letra ficaram marcadas, sem fundir as letras"]
    return _modulo(f"QP-{conceito['texto'].upper()}", "quadrado_planetario", conceito, tracos, anc,
                   {"marcas": marcas, "numeros": vals, "celulas_compartilhadas": compart, "planeta": planeta, "ordem": n, "passos": passos,
                    "proveniencia": {"matriz_original": planeta, "regra_de_conversao": regra}})


# ============================================================================ colocação de módulos no desenho
def _colocar(mod, cx, cy, tam, giro=0.0, camada="secundario"):
    """aplica escala/rotação/translação ao módulo (guarda a transformação) e devolve traços absolutos com a camada e a origem"""
    out = []
    for t in mod["geometria_original"]:
        pts = []
        for x, y in t["pts"]:
            rx, ry = _rot(x * tam, y * tam, giro)
            pts.append((cx + rx, cy + ry))
        out.append({"pts": pts, "camada": camada, "motor": mod["motor"], "modulo": mod["id"], "letra": t.get("letra"), "tipo": t.get("tipo")})
    marcas = []
    for mk in mod.get("marcas", []):
        rx, ry = _rot(mk["x"] * tam, mk["y"] * tam, giro)
        m2 = {"tipo": mk["tipo"], "x": cx + rx, "y": cy + ry, "modulo": mod["id"], "camada": camada}
        if "de" in mk:
            dx, dy = _rot(mk["de"][0] * tam, mk["de"][1] * tam, giro)
            m2["de"] = (cx + dx, cy + dy)
        marcas.append(m2)
    anc = []
    for a in mod["ancoras"]:
        rx, ry = _rot(a["x"] * tam, a["y"] * tam, giro)
        dx, dy = _rot(a["dir"][0], a["dir"][1], giro)
        anc.append(dict(a, x=cx + rx, y=cy + ry, dir=(dx, dy), modulo=mod["id"]))
    tr = {"escala": round(tam, 2), "rotacao_graus": round(math.degrees(giro), 1), "translacao": (round(cx, 1), round(cy, 1))}
    return out, marcas, anc, tr


def _alinhar(a, b_local, tam, giro):
    """10.3: t = a − sR(θ)b — deslocamento que faz a âncora b do 2º módulo cair exatamente sobre a âncora a"""
    bx, by = _rot(b_local["x"] * tam, b_local["y"] * tam, giro)
    return a["x"] - bx, a["y"] - by


# ============================================================================ conexões (5.4 e 10.2)
def _custo(p, q, dir_p, existentes, caixas, ignorar):
    D = math.hypot(q[0] - p[0], q[1] - p[1]) / W
    I = 0
    bx0, by0, bx1, by1 = min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])
    for t in existentes:
        cx_ = t.get("_cx")
        if cx_ is None:
            xs = [u[0] for u in t["pts"]]
            ys = [u[1] for u in t["pts"]]
            cx_ = t["_cx"] = (min(xs), min(ys), max(xs), max(ys))
        if cx_[2] < bx0 or cx_[0] > bx1 or cx_[3] < by0 or cx_[1] > by1:
            continue
        for s in _segs(t["pts"]):
            if _cruza(p, q, s[0], s[1]):
                I += 1
    v = (q[0] - p[0], q[1] - p[1])
    nv = math.hypot(*v) or 1
    A = math.acos(max(-1, min(1, (v[0] * dir_p[0] + v[1] * dir_p[1]) / nv))) / math.pi
    O = 0
    for mid, (x0, y0, x1, y1) in caixas.items():
        if mid in ignorar:
            continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if x0 < mx < x1 and y0 < my < y1:
            O += 1
    return 0.35 * D + 0.30 * min(1, I / 5) + 0.20 * A + 0.15 * min(1, O), I


def _desenhar_con(a, b, tipo, lado=1.0):
    p0, p2 = (a["x"], a["y"]), (b["x"], b["y"])
    d = math.hypot(p2[0] - p0[0], p2[1] - p0[1])
    if tipo == "curva" and d > 4:
        k = d * 0.45
        dx, dy = a["dir"]
        if lado < 0:   # mesma tangente na saída, girada um pouco para o outro lado
            dx, dy = _rot(dx, dy, -0.6)
        p1 = (p0[0] + dx * k, p0[1] + dy * k)   # B'(0) na direção da âncora: tangente contínua
        return _bez(p0, p1, p2)
    return [p0, p2]


def cruzamentos_do_conector(con, tracos):
    """quantas vezes o conector corta um módulo ou o núcleo fora das suas duas pontas (interseção acidental)"""
    n = 0
    xs = [u[0] for u in con["pts"]]
    ys = [u[1] for u in con["pts"]]
    cb = (min(xs), min(ys), max(xs), max(ys))
    for t in tracos:
        if t["camada"] not in ("secundario", "nucleo") or t.get("modulo") in (con.get("de"), con.get("para")):
            continue
        b = t.get("_cx")
        if b is None:
            tx = [u[0] for u in t["pts"]]
            ty = [u[1] for u in t["pts"]]
            b = t["_cx"] = (min(tx), min(ty), max(tx), max(ty))
        if b[2] < cb[0] or b[0] > cb[2] or b[3] < cb[1] or b[1] > cb[3]:
            continue
        for s1 in _segs(con["pts"]):
            for s2 in _segs(t["pts"]):
                if _cruza(s1[0], s1[1], s2[0], s2[1]):
                    n += 1
    return n


def conectar_sem_colisao(anc_a, anc_b, tracos, caixas, tipo, relacao):
    """10 + etapa 6: tenta o conector de menor custo; se cortar outro módulo, tenta a curva do outro lado, a reta e os pares seguintes; se nada servir, não liga"""
    cands = conectar(anc_a, anc_b, tracos, caixas, tipo, relacao, todos=True)
    for c in cands[:6]:
        for forma, lado in ((tipo, 1.0), (tipo, -1.0), ("reto", 1.0)):
            con = dict(c, pts=_desenhar_con(c["_a"], c["_b"], forma, lado))
            if cruzamentos_do_conector(con, tracos) == 0:
                con.pop("_a", None)
                con.pop("_b", None)
                return con
    return None


def conectar(anc_a, anc_b, existentes, caixas, tipo="curva", relacao="ligação direta", max_pares=60, todos=False):
    """escolhe o par de âncoras de MENOR custo C = 0,35D + 0,30I + 0,20A + 0,15O; curva com tangente contínua na saída"""
    melhor = None
    lista = []
    pares = [(a, b) for a in anc_a[:8] for b in anc_b[:8]]
    ign = {anc_a[0]["modulo"], anc_b[0]["modulo"]} if anc_a and anc_b else set()
    rel_tr = [t for t in existentes if t["camada"] in ("secundario", "nucleo", "conexao") and t.get("modulo") not in ign]
    for a, b in pares:
        c, I = _custo((a["x"], a["y"]), (b["x"], b["y"]), a["dir"], rel_tr, caixas, ign)
        lista.append((c, a, b, I))
        if melhor is None or c < melhor[0]:
            melhor = (c, a, b, I)
    if todos:
        lista.sort(key=lambda x: x[0])
        return [{"pts": [], "camada": "conexao", "motor": "conector", "modulo": "CON", "relacao": relacao, "custo": round(c, 3), "de": a["modulo"], "para": b["modulo"],
                 "_a": a, "_b": b} for c, a, b, I in lista]
    if melhor is None:
        return None
    c, a, b, I = melhor
    p0, p2 = (a["x"], a["y"]), (b["x"], b["y"])
    d = math.hypot(p2[0] - p0[0], p2[1] - p0[1])
    if tipo == "curva" and d > 4:
        k = d * 0.45
        p1 = (p0[0] + a["dir"][0] * k, p0[1] + a["dir"][1] * k)   # B'(0) na direção da âncora: tangente contínua
        pts = _bez(p0, p1, p2)
    else:
        pts = [p0, p2]
    return {"pts": pts, "camada": "conexao", "motor": "conector", "modulo": "CON", "relacao": relacao, "custo": round(c, 3), "de": a["modulo"], "para": b["modulo"]}


# ============================================================================ 8. moldes (estrutura) e contorno
def contorno(perfil, freq, forma="circulo"):
    """B: círculo perfeito (padrão) ou ondulação suave pela frequência da intenção: r(θ) = R(1 + a·sen(kθ))"""
    tr = []
    if forma == "onda":
        a = perfil.get("onda") or 0.015
        k = freq["ondas"]
        pts = [(CX + R_CONT * (1 + a * math.sin(k * t)) * math.cos(t), CY + R_CONT * (1 + a * math.sin(k * t)) * math.sin(t))
               for t in (2 * math.pi * i / 360 for i in range(361))]
        tr.append({"pts": pts, "camada": "contorno", "motor": "estrutura", "modulo": "B"})
    else:
        tr.append({"pts": _circ(CX, CY, R_CONT, 120), "camada": "contorno", "motor": "estrutura", "modulo": "B"})
    if perfil.get("duplo"):
        tr.append({"pts": _circ(CX, CY, R_CONT - 9, 120), "camada": "contorno", "motor": "estrutura", "modulo": "B"})
    return tr


def geometria_sagrada(lados, r, giro=-math.pi / 2):
    """G: polígono regular inscrito + estrela {n/2} (n ≥ 5); 3 = triângulo; 4 = quadrado com cruz; 6 = hexagrama; 12 = dodecagrama"""
    tr = [{"pts": _poli(CX, CY, r, lados, giro), "camada": "estrutura", "motor": "estrutura", "modulo": "G"}]
    if lados == 4:
        tr.append({"pts": _poli(CX, CY, r, 4, giro + math.pi / 4), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
    elif lados == 6:
        tr.append({"pts": _poli(CX, CY, r, 3, giro), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
        tr.append({"pts": _poli(CX, CY, r, 3, giro + math.pi), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
    elif lados >= 5:
        passo = 2 if lados in (5, 7, 8) else (3 if lados == 9 else 5 if lados == 12 else 2)
        if math.gcd(lados, passo) == 1:
            tr.append({"pts": _poli(CX, CY, r, lados, giro, passo), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
    return tr


def molde(nome, n_slots, giro=0.0):
    """E/G: eixos e estrutura do molde + lugares (slots) para os módulos. Coordenadas absolutas."""
    tr, slots = [], []
    E = lambda pts: tr.append({"pts": pts, "camada": "eixos", "motor": "estrutura", "modulo": "E"})
    G = lambda pts: tr.append({"pts": pts, "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
    n = max(1, n_slots)
    if nome == "axial":
        E([(CX, CY - R0), (CX, CY + R0)])
        E([(CX - .45 * R0, CY + .82 * R0), (CX + .45 * R0, CY + .82 * R0)])
        E([(CX - .5 * R0, CY + .55 * R0), (CX, CY - .2 * R0), (CX + .5 * R0, CY + .55 * R0)])
        base = [(0, -.62), (0, .5), (-.55, -.05), (.55, -.05), (-.45, -.55), (.45, -.55), (-.6, .45), (.6, .45)]
        slots = [(CX + x * R0, CY + y * R0, 0.0) for x, y in base]
    elif nome == "radial" or nome == "hexagonal" or nome == "triangular" or nome == "quadrangular":
        k = {"radial": max(4, min(12, n)), "hexagonal": 6, "triangular": 3, "quadrangular": 4}[nome]
        for i in range(k):
            a = giro - math.pi / 2 + 2 * math.pi * i / k
            E([(CX + .28 * R0 * math.cos(a), CY + .28 * R0 * math.sin(a)), (CX + R0 * math.cos(a), CY + R0 * math.sin(a))])
        if nome != "radial":
            G(_poli(CX, CY, .9 * R0, k, giro - math.pi / 2 + (math.pi / 4 if k == 4 else 0)))
        if nome == "hexagonal":
            G(_poli(CX, CY, .9 * R0, 3, giro - math.pi / 2))
            G(_poli(CX, CY, .9 * R0, 3, giro + math.pi / 2))
        m = max(k, n)
        for i in range(m):
            a = giro - math.pi / 2 + 2 * math.pi * (i + (.5 if nome == "radial" and m == k else 0)) / m
            r = .64 if i < k else .38
            slots.append((CX + r * R0 * math.cos(a), CY + r * R0 * math.sin(a), a + math.pi / 2))
    elif nome == "bilateral":
        E([(CX, CY - R0), (CX, CY + R0)])
        for s in (-1, 1):
            G(_circ(CX + s * .55 * R0, CY, .78 * R0, 40, math.pi - .95 if s > 0 else -.95, math.pi + .95 if s > 0 else .95))
            E([(CX + s * .82 * R0, CY - .5 * R0), (CX + s * .82 * R0, CY + .5 * R0)])
        base = [(-.42, -.35), (.42, -.35), (-.42, .35), (.42, .35), (0, -.68), (0, .68), (-.42, 0), (.42, 0)]
        slots = [(CX + x * R0, CY + y * R0, 0.0) for x, y in base]
    elif nome == "concentrico":
        for r in (.36, .7):
            G(_circ(CX, CY, r * R0, 90))
        for i in range(max(3, n)):
            a = giro - math.pi / 2 + 2 * math.pi * i / max(3, n)
            slots.append((CX + .7 * R0 * math.cos(a), CY + .7 * R0 * math.sin(a), a + math.pi / 2))
    elif nome == "espiralado":
        pts = []
        for i in range(0, 241):
            t = i / 240 * 3.6 * math.pi
            r = .14 * R0 * math.exp(0.17 * t)
            r = min(r, .95 * R0)
            pts.append((CX + r * math.cos(t + giro), CY + r * math.sin(t + giro)))
        G(pts)
        for k in range(max(3, n)):
            idx = int(80 + (len(pts) - 81) * k / max(1, max(3, n) - 1))
            x, y = pts[min(idx, len(pts) - 1)]
            slots.append((x, y, math.atan2(y - CY, x - CX) + math.pi / 2))
    elif nome == "orbital":
        for k in range(3):
            a = giro + k * math.pi / 3
            G([(CX + _rot(.85 * R0 * math.cos(t), .4 * R0 * math.sin(t), a)[0], CY + _rot(.85 * R0 * math.cos(t), .4 * R0 * math.sin(t), a)[1])
               for t in (2 * math.pi * i / 80 for i in range(81))])
        for k in range(max(3, n)):
            a = giro + (k % 3) * math.pi / 3
            t = 0 if k < 3 else math.pi
            x, y = _rot(.85 * R0 * math.cos(t), .4 * R0 * math.sin(t), a)
            slots.append((CX + x, CY + y, a))
    elif nome == "labirintico":
        for k, r in enumerate((.66, .48, .3)):
            s = r * R0
            gap = .22 * s
            lado = (k % 2)
            pts = [(CX - s, CY - s), (CX + s, CY - s), (CX + s, CY + s), (CX - s, CY + s), (CX - s, CY - s + gap)] if lado == 0 else \
                  [(CX + s, CY + s), (CX - s, CY + s), (CX - s, CY - s), (CX + s, CY - s), (CX + s, CY + s - gap)]
            G(pts)
        E([(CX, CY + .3 * R0), (CX, CY + .66 * R0)])
        base = [(-.57, -.57), (.57, -.57), (.57, .57), (-.57, .57), (0, -.57), (0, .57), (-.57, 0), (.57, 0)]
        slots = [(CX + x * R0, CY + y * R0, 0.0) for x, y in base]
    elif nome == "ramificado":
        E([(CX, CY + R0), (CX, CY - .2 * R0)])
        for s in (-1, 1):
            for h, l in ((.55, .62), (.15, .55), (-.2, .5)):
                E([(CX, CY + h * R0), (CX + s * l * R0, CY + (h - .4) * R0)])
                slots.append((CX + s * l * R0, CY + (h - .4) * R0, 0.0))
        slots.insert(0, (CX, CY - .62 * R0, 0.0))
    elif nome == "entrelacado":
        for s in (-1, 1):
            G(_circ(CX + s * .32 * R0, CY, .6 * R0, 90))
        G([(CX + .6 * R0 * math.sin(t) / (1 + math.cos(t) ** 2) * 1.3, CY + .6 * R0 * math.sin(t) * math.cos(t) / (1 + math.cos(t) ** 2) * 1.3)
           for t in (2 * math.pi * i / 120 for i in range(121))])
        base = [(-.5, 0), (.5, 0), (0, -.55), (0, .55), (-.6, -.5), (.6, -.5), (-.6, .5), (.6, .5)]
        slots = [(CX + x * R0, CY + y * R0, 0.0) for x, y in base]
    else:
        raise ValueError("Molde desconhecido: " + str(nome)[:20])
    return tr, slots


# ============================================================================ núcleo (N), terminações (T) e ornamentos
def letra_sintese(conceito):
    """a letra que representa a frase inteira (pedido do doug): a inicial do conceito principal"""
    c = (_letras(conceito["texto"]) or ["A"])[0]
    return c


def nucleo_letra(conceito, tam=92.0):
    c = letra_sintese(conceito)
    tr, pontos = [], []
    for linha in P.TRACOS[c]:
        pts = [(CX + (x - .5) * tam, CY + (y - .5) * tam) for x, y in linha]
        tr.append({"pts": pts, "camada": "nucleo", "motor": "letra_sintese", "modulo": "N", "letra": c})
    cont = {}
    for t in tr:
        for p in (t["pts"][0], t["pts"][-1]):
            k = (round(p[0], 1), round(p[1], 1))
            cont[k] = cont.get(k, 0) + 1
    for (x, y), v in cont.items():
        if v == 1:
            pontos.append({"x": x, "y": y, "r": 3.4, "camada": "nucleo"})   # estilização: ponto nas pontas, como nos grafismos riscados
    anc = [_ancora(x, y, "terminal", "letra-síntese", CX, CY) for (x, y), v in cont.items() if v == 1]
    anc.append(_ancora(CX, CY - tam / 2, "axial", "letra-síntese", CX, CY))
    anc.append(_ancora(CX, CY + tam / 2, "axial", "letra-síntese", CX, CY))
    for a in anc:
        a["modulo"] = "N"
    return tr, pontos, anc, c


def _ornamento(tipo, x, y, tam, ang):
    """T: terminações/ornamentos por intenção (não são símbolos religiosos; são marcadores gráficos)"""
    tr = []
    add = lambda pts: tr.append({"pts": pts, "camada": "terminacao", "motor": "ornamento", "modulo": "T"})
    R = lambda px, py: (x + _rot(px * tam, py * tam, ang)[0], y + _rot(px * tam, py * tam, ang)[1])
    if tipo == "ondas":
        for k in (-.35, .35):
            add([R(-.8 + 1.6 * i / 16, k + .18 * math.sin(i / 16 * 2 * math.pi)) for i in range(17)])
    elif tipo == "seta_dentro":
        add([R(-.45, -.5), R(0, .4), R(.45, -.5)])
    elif tipo == "seta_fora":
        add([R(-.45, .45), R(0, -.45), R(.45, .45)])
    elif tipo == "laco":
        add([R(.5 * math.cos(t), .5 * math.sin(t) - .2) for t in (2 * math.pi * i / 24 for i in range(25))])
    elif tipo == "trava":
        add([R(-.6, 0), R(.6, 0)])
        add([R(-.6, -.35), R(-.6, .35)])
        add([R(.6, -.35), R(.6, .35)])
    elif tipo == "colchete":
        add([R(.3, -.7), R(-.3, -.7), R(-.3, .7), R(.3, .7)])
    elif tipo == "degrau":
        add([R(-.6, .5), R(-.6, .1), R(-.2, .1), R(-.2, -.3), R(.2, -.3), R(.2, -.7)])
    elif tipo in ("lua", "folha", "coracao", "sol", "espiral", "estrela", "estrela5", "estrela6", "cruz", "triangulo", "tridente", "raio", "espadim", "seta"):
        fid = {"estrela": "estrela6"}.get(tipo, tipo)
        L, C = _forma(fid)
        for linha in L:
            add([R(px * .6, py * .6) for px, py in linha])
        for (cx, cy, r) in C:
            add([R(cx * .6 + r * .6 * math.cos(t), cy * .6 + r * .6 * math.sin(t)) for t in (2 * math.pi * i / 20 for i in range(21))])
    return tr


# ============================================================================ 13. avaliação Q
def avaliar(desenho):
    tr = desenho["tracos"]
    mods = desenho["colocados"]
    con = [t for t in tr if t["camada"] == "conexao"]
    alvo = [t for t in tr if t["camada"] in ("secundario", "nucleo")]
    # I: interseções acidentais (conector cruzando módulo fora das pontas)
    I = 0
    for t in alvo:
        if t.get("_cx") is None:
            xs = [u[0] for u in t["pts"]]
            ys = [u[1] for u in t["pts"]]
            t["_cx"] = (min(xs), min(ys), max(xs), max(ys))
    for c in con:
        cxs = [u[0] for u in c["pts"]]
        cys = [u[1] for u in c["pts"]]
        cb = (min(cxs), min(cys), max(cxs), max(cys))
        for t in alvo:
            if t.get("modulo") in (c.get("de"), c.get("para")):
                continue
            b = t["_cx"]
            if b[2] < cb[0] or b[0] > cb[2] or b[3] < cb[1] or b[1] > cb[3]:
                continue
            for s in _segs(c["pts"]):
                for u in _segs(t["pts"]):
                    if _cruza(s[0], s[1], u[0], u[1]):
                        I += 1
    # D: segmentos duplicados
    vistos, dup, tot = set(), 0, 0
    for t in tr:
        for p, q in _segs(t["pts"]):
            k = tuple(sorted(((round(p[0]), round(p[1])), (round(q[0]), round(q[1])))))
            if k[0] == k[1]:
                continue
            tot += 1
            if k in vistos:
                dup += 1
            vistos.add(k)
    # O: obstrução (caixas que se sobrepõem)
    O = 0.0
    cx = [(m["id"], m["caixa"]) for m in mods]
    for i in range(len(cx)):
        for j in range(i + 1, len(cx)):
            a, b = cx[i][1], cx[j][1]
            ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
            iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
            if ix * iy > 0:
                area = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) or 1
                O += (ix * iy) / area
    if desenho.get("sobreposicao_desejada"):
        O *= 0.25
    # V: violações (pontos cortados fora do contorno, letras perdidas)
    fora = sum(1 for t in tr if t["camada"] != "contorno" for p in t["pts"] if math.hypot(p[0] - CX, p[1] - CY) > R_CONT * 1.04)
    npts = sum(len(t["pts"]) for t in tr) or 1
    conceitos = desenho["conceitos"]
    representados = {m["palavra"] for m in mods} | ({desenho["nucleo_palavra"]} if desenho.get("nucleo_palavra") else set())
    F = sum(1 for c in conceitos if c["texto"].upper() in representados) / max(1, len(conceitos))
    V = min(1.0, fora / npts * 10)
    # L: legibilidade (tamanho do menor módulo e densidade)
    menor = min([m["tam"] for m in mods] + [desenho.get("nucleo_tam", 90)])
    comp = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for t in tr for p, q in _segs(t["pts"]))
    dens = comp / (math.pi * R_CONT ** 2)
    L = 0.6 * min(1, menor / 42) + 0.4 * (1 - min(1, max(0.0, dens - 0.07) / 0.12))
    # U: unidade (módulos ligados por conector ou sobre a estrutura)
    ligados = {c.get("de") for c in con} | {c.get("para") for c in con}
    U = 1.0 if not mods else sum(1 for m in mods if m["id"] in ligados or m.get("no_molde")) / len(mods)
    # S: correspondência semântica (peso maior → desenho maior)
    pares = [(a, b) for a in mods for b in mods if a["peso"] > b["peso"]]
    S = 1.0 if not pares else sum(1 for a, b in pares if a["tam"] >= b["tam"] - 1e-6) / len(pares)
    # H: hierarquia (núcleo é o maior)
    H = 1.0 if all(desenho.get("nucleo_tam", 0) >= m["tam"] - 1e-6 for m in mods) else 0.6
    R = 1.0
    Q = 0.25 * L + 0.20 * U + 0.20 * F + 0.15 * S + 0.10 * H + 0.10 * R
    In, Dn, On = min(1, I / 6), min(1, dup / max(1, tot) * 5), min(1, O)
    Pn = 0.35 * In + 0.25 * Dn + 0.20 * On + 0.20 * V
    return {"Q": round(Q, 4), "P": round(Pn, 4), "Qf": round(Q - Pn, 4), "L": round(L, 3), "U": round(U, 3), "F": round(F, 3), "S": round(S, 3), "H": round(H, 3), "R": R,
            "I": I, "D": dup, "O": round(O, 3), "V": round(V, 3), "intersecoes": I, "duplicados": dup, "pontos_fora": fora}


# ============================================================================ 9. MOTOR 04 — composição integrada
def _modulos_base(ctx, planeta, codificacao, fundir):
    mono, roda, quad = {}, {}, {}
    for c in ctx["conceitos"]:
        k = c["texto"].upper()
        mono[k] = gerar_monograma(c, fundir)
        roda[k] = gerar_roda(c)
        quad[k] = gerar_quadrado(c, planeta, codificacao)
    return mono, roda, quad


def _lista_modulos(ctx, receita, mono, roda, quad, faixa):
    cs = sorted(ctx["conceitos"], key=lambda c: -c["peso"])
    K = lambda c: c["texto"].upper()
    principal = cs[0]
    outros = cs[1:]
    if receita in ("INT-01",):
        ordem = [roda[K(c)] for c in cs] + [quad[K(c)] for c in outros] + [mono[K(c)] for c in outros]
    elif receita in ("INT-02",):
        ordem = [mono[K(c)] for c in outros] + [roda[K(c)] for c in cs] + [quad[K(c)] for c in outros]
    elif receita in ("INT-03", "INT-07"):
        ordem = [mono[K(c)] for c in cs] + [roda[K(c)] for c in cs] + [quad[K(c)] for c in cs]
    elif receita == "INT-04":
        ordem = [roda[K(principal)]] + [mono[K(c)] for c in outros] + [roda[K(c)] for c in outros] + [quad[K(c)] for c in cs]
    elif receita == "INT-05":
        ordem = [quad[K(c)] for c in cs] + [mono[K(c)] for c in outros] + [roda[K(c)] for c in outros]
    elif receita == "INT-06":
        ordem = [roda[K(c)] for c in outros] + [quad[K(c)] for c in outros] + [mono[K(c)] for c in outros] + [roda[K(principal)], quad[K(principal)]]
    elif receita == "INT-08":
        ordem = [mono[K(c)] for c in outros] + [quad[K(c)] for c in cs] + [roda[K(c)] for c in outros]
    else:  # INT-09 e adaptativa
        ordem = [roda[K(c)] for c in outros if c["papel"] == "acao"] + [quad[K(c)] for c in outros if c["papel"] != "acao"] + \
                [mono[K(c)] for c in outros] + [roda[K(c)] for c in outros if c["papel"] != "acao"] + [quad[K(c)] for c in outros if c["papel"] == "acao"] + \
                [roda[K(principal)], quad[K(principal)]]
    vistos, out = set(), []
    for m in ordem:
        if m["id"] not in vistos:
            vistos.add(m["id"])
            out.append(m)
    lo, hi = faixa
    n = max(lo, min(hi, len(out)))
    return out[:n]


def compor_integrado(ctx, cfg, variacao=0):
    """constrói UM candidato da composição integrada (7 camadas)"""
    perfil = ctx["perfil"]
    freq = ctx["frequencia"]
    rng = random.Random(int.from_bytes(hashlib.sha256(f"{ctx['frase']}|{cfg['receita']}|{cfg['molde']}|{variacao}".encode()).digest()[:8], "big"))
    nivel = COMPLEXIDADE[cfg["complexidade"]]
    receita = cfg["receita"]
    mono, roda, quad = cfg["_mods"]
    cs = sorted(ctx["conceitos"], key=lambda c: -c["peso"])
    principal = cs[0]
    tracos, marcas, pontos, colocados, ancoras_mod = [], [], [], [], {}
    receita_txt = []
    # B — contorno
    tracos += contorno(perfil, freq, cfg["contorno"])
    receita_txt.append(("contorno", "círculo perfeito (padrão)" if cfg["contorno"] == "circulo" else
                        f"ondulação suave pela frequência: soma das letras {freq['soma']} ({freq['conta']}), raiz {freq['raiz']}, {freq['ondas']} ondas, amplitude {perfil.get('onda') or .015:.3f}"))
    # E + G — molde e geometria sagrada
    giro = rng.choice([0.0, math.pi / 12, -math.pi / 12, math.pi / 6]) if variacao else 0.0
    n_slots = max(nivel["mod"][1], 3)
    est, slots = molde(cfg["molde"], n_slots, giro)
    if cfg["complexidade"] == "simples":
        est = [t for t in est if t["camada"] == "estrutura"] or est[:1]
    tracos += est
    lados = cfg["lados"]
    geo = geometria_sagrada(lados, R0 * (.98 if cfg["complexidade"] != "simples" else .9), -math.pi / 2 + giro)
    tracos += geo if cfg["complexidade"] in ("elaborado", "complexo", "ornamental") else geo[:1]
    receita_txt.append(("eixos e estrutura", f"molde {MOLDE_NOME[cfg['molde']]} ({perfil['descricao']}); geometria sagrada de {lados} lados inscrita no círculo"))
    # N — núcleo
    if cfg["nucleo"] == "letra" or (cfg["nucleo"] == "auto" and cfg["complexidade"] in ("simples", "moderado")):
        nt, npontos, nanc, letra = nucleo_letra(principal, 96 if cfg["complexidade"] == "simples" else 84)
        tracos += nt
        pontos += npontos
        ancoras_mod["N"] = nanc
        nucleo_tam = 96.0
        receita_txt.append(("núcleo", f"letra-síntese {letra}: a inicial de {principal['texto'].upper()}, a palavra principal, representa a frase inteira"))
    else:
        tam_n = 118.0 if receita != "INT-02" else 90.0
        t, mk, an, tr_ = _colocar(mono[principal["texto"].upper()], CX, CY, tam_n, 0.0, "nucleo")
        tracos += t
        marcas += mk
        ancoras_mod["N"] = an
        nucleo_tam = tam_n
        receita_txt.append(("núcleo", f"monograma de {principal['texto'].upper()} ({mono[principal['texto'].upper()]['receita']}) no centro, escala {tam_n:.0f}"))
    # S — secundários (geometria dos outros motores, transformada)
    lista = [] if cfg["complexidade"] == "simples" else [m for m in _lista_modulos(ctx, receita, mono, roda, quad, (0, 99)) if m["motor"] in cfg["motores"]]
    lista = lista[:max(nivel["mod"][0], min(nivel["mod"][1], len(lista)))]
    if receita == "INT-02" and "quadrado_planetario" in cfg["motores"]:
        t, mk, an, tr_ = _colocar(quad[principal["texto"].upper()], CX, CY, 1.3 * R0, 0.0, "estrutura")
        for x in t:
            x["motor"] = "quadrado_planetario"
        tracos += t
        receita_txt.append(("esqueleto planetário", f"percurso de {principal['texto'].upper()} no quadrado de {cfg['planeta']} ampliado como estrutura"))
    if receita in ("INT-05", "INT-08") and "roda_letras" in cfg["motores"]:
        rr = .58 * R0 if receita == "INT-05" else R_CONT - 30
        frase_c = {"texto": ctx["frase"], "papel": "ligacao", "peso": .3, "letras": letras_do_conceito(ctx["frase"], ctx["tirar_vogais"])}
        rm = gerar_roda(frase_c)
        t, mk, an, tr_ = _colocar(rm, CX, CY, 2 * rr, giro, "estrutura")
        for x in t:
            x["motor"] = "roda_letras"
        tracos += t
        marcas += mk
        receita_txt.append(("roda da frase inteira", "percurso da frase inteira na roda, usado como " + ("anel intermediário" if receita == "INT-05" else "contorno (fronteira simbólica)")))
    slots_l = list(slots)
    if variacao:
        rng.shuffle(slots_l)
    base_tam = {"moderado": 66, "elaborado": 58, "complexo": 50, "ornamental": 42}.get(cfg["complexidade"], 60)
    if receita in ("INT-05", "INT-08", "INT-09"):
        slots_l.sort(key=lambda s: -math.hypot(s[0] - CX, s[1] - CY))
    anterior = None
    for k, m in enumerate(lista):
        if not slots_l:
            ang = 2 * math.pi * k / max(1, len(lista))
            slots_l.append((CX + .55 * R0 * math.cos(ang), CY + .55 * R0 * math.sin(ang), 0.0))
        sx, sy, sa = slots_l.pop(0)
        tam = base_tam * (0.55 + 0.45 * m["peso"])
        if receita == "INT-09":
            tam = base_tam * {1.0: 1.1, .8: .85, .7: .65, .6: .6, .3: .5}.get(m["peso"], .6)
        giro_m = sa if cfg["molde"] in ("radial", "concentrico", "hexagonal", "triangular", "espiralado") and m["motor"] != "letras_condensadas" else 0.0
        no_molde = True
        if receita in ("INT-06", "INT-07") and anterior is not None and m["ancoras"]:
            # 10.3: encaixe exato pela âncora (t = a − sR(θ)b) — os dois desenhos ficam sobrepostos, ligados por um ponto comum
            a = next((x for x in anterior[2] if x["tipo"] in ("terminal", "vertice")), anterior[2][0])
            b = next((x for x in m["ancoras"] if x["tipo"] == "terminal"), m["ancoras"][0])
            tx, ty = _alinhar(a, b, tam, giro_m)
            if math.hypot(tx - CX, ty - CY) < R0 * .78:
                sx, sy = tx, ty
                no_molde = False
        t, mk, an, tr_ = _colocar(m, sx, sy, tam, giro_m, "secundario")
        tracos += t
        marcas += mk
        ancoras_mod[m["id"]] = an
        cx0 = _caixa(t)
        colocados.append({"id": m["id"], "motor": m["motor"], "palavra": m["palavra"], "papel": m["papel_semantico"], "peso": m["peso"], "tam": tam,
                          "caixa": cx0, "transformacao": tr_, "no_molde": no_molde})
        anterior = (m, t, an)
    if lista:
        receita_txt.append(("secundários", f"{len(lista)} módulo(s) dos motores 1 a 3 colocados nos lugares do molde: " +
                            ", ".join(f"{c['palavra']} ({c['motor'].replace('_', ' ')})" for c in colocados)))
    # C — conexões (só onde há relação entre os conceitos, custo mínimo)
    caixas = {c["id"]: c["caixa"] for c in colocados}
    n_con = 0
    lim_con = nivel["con"][1]
    papel_de = {c["texto"].upper(): c["papel"] for c in ctx["conceitos"]}
    for c in colocados:
        if n_con >= lim_con:
            break
        rel = RELACOES.get((papel_de.get(principal["texto"].upper(), "estado"), c["papel"]), "ramificação")
        if not ancoras_mod.get(c["id"]) or not ancoras_mod.get("N"):
            continue
        con = conectar_sem_colisao(ancoras_mod[c["id"]], ancoras_mod["N"], tracos, caixas, perfil.get("conector", "curva"), rel)
        if con:
            tracos.append(con)
            n_con += 1
    for i in range(len(colocados) - 1):
        if n_con >= lim_con:
            break
        a, b = colocados[i], colocados[i + 1]
        if a["palavra"] == b["palavra"]:
            continue
        rel = RELACOES.get((a["papel"], b["papel"])) or RELACOES.get((b["papel"], a["papel"]))
        if not rel:
            continue
        if not ancoras_mod.get(a["id"]) or not ancoras_mod.get(b["id"]):
            continue
        con = conectar_sem_colisao(ancoras_mod[a["id"]], ancoras_mod[b["id"]], tracos, caixas, perfil.get("conector", "curva"), rel)
        if con and con["custo"] < .45:
            tracos.append(con)
            n_con += 1
    if n_con:
        receita_txt.append(("conexões", f"{n_con} conector(es) escolhidos pelo menor custo C = 0,35D + 0,30I + 0,20A + 0,15O, só entre conceitos que têm relação"))
    # T — terminações e ornamentos
    n_orn = nivel["orn"][1]
    if n_orn:
        tipo = perfil.get("ornamento", "pontos")
        k_eix = 0
        eixos = [t for t in est if t["camada"] == "eixos"]
        for t in eixos:
            if k_eix >= n_orn:
                break
            x, y = t["pts"][-1]
            ang = math.atan2(y - CY, x - CX) + math.pi / 2
            if tipo == "pontos":
                pontos.append({"x": x, "y": y, "r": 3.2, "camada": "terminacao"})
            else:
                tracos += _ornamento(tipo, x, y, 15 if cfg["complexidade"] != "ornamental" else 11, ang)
            k_eix += 1
        simb = perfil.get("simbolos") or []
        for j in range(max(0, min(len(simb), n_orn - k_eix))):
            a = -math.pi / 2 + giro + 2 * math.pi * (j + .5) / max(1, len(simb))
            r = R_CONT - 24
            tracos += _ornamento(simb[j], CX + r * math.cos(a), CY + r * math.sin(a), 16, a + math.pi / 2)
        if cfg["complexidade"] in ("complexo", "ornamental"):
            npt = 12 if cfg["complexidade"] == "complexo" else 24
            for j in range(npt):
                a = 2 * math.pi * j / npt + giro
                pontos.append({"x": CX + (R_CONT - 7) * math.cos(a), "y": CY + (R_CONT - 7) * math.sin(a), "r": 2.0, "camada": "terminacao"})
        receita_txt.append(("terminações", f"marcadores de {tipo.replace('_', ' ')} nas pontas dos eixos e {min(len(simb), max(0, n_orn - k_eix))} símbolo(s) da intenção na periferia"))
    lim = R_CONT * 0.97
    maior = max([math.hypot(x - CX, y - CY) for t in tracos if t["camada"] != "contorno" for x, y in t["pts"]] +
                [math.hypot(p["x"] - CX, p["y"] - CY) + p["r"] for p in pontos if p["camada"] != "terminacao"] + [0.0])
    if maior > lim:
        f = lim / maior
        for t in tracos:
            if t["camada"] != "contorno":
                t["pts"] = [(CX + (x - CX) * f, CY + (y - CY) * f) for x, y in t["pts"]]
                t.pop("_cx", None)
        for m in marcas:
            m["x"], m["y"] = CX + (m["x"] - CX) * f, CY + (m["y"] - CY) * f
            if "de" in m:
                m["de"] = (CX + (m["de"][0] - CX) * f, CY + (m["de"][1] - CY) * f)
        for p in pontos:
            if p["camada"] != "terminacao":
                p["x"], p["y"] = CX + (p["x"] - CX) * f, CY + (p["y"] - CY) * f
        for c in colocados:
            c["tam"] *= f
            b = c["caixa"]
            c["caixa"] = (CX + (b[0] - CX) * f, CY + (b[1] - CY) * f, CX + (b[2] - CX) * f, CY + (b[3] - CY) * f)
        nucleo_tam *= f
        receita_txt.append(("ajuste ao contorno", f"o interior foi reduzido a {f * 100:.0f}% para nada ficar cortado pelo círculo"))
    des = {"tracos": tracos, "marcas": marcas, "pontos": pontos, "colocados": colocados, "conceitos": ctx["conceitos"], "nucleo_tam": nucleo_tam,
           "nucleo_palavra": principal["texto"].upper(), "receita_txt": receita_txt, "sobreposicao_desejada": receita in ("INT-06", "INT-07")}
    des["nota"] = avaliar(des)
    return des


# ============================================================================ composições dos três primeiros motores (colunas 1 a 3)
def _arranjo(n, padrao):
    if n == 1:
        return [(CX, CY, 1.0)]
    if padrao == "vertical":
        return [(CX, CY - 120 + 240 * k / (n - 1), 1.0) for k in range(n)]
    if padrao == "horizontal":
        return [(CX - 120 + 240 * k / (n - 1), CY, 1.0) for k in range(n)]
    if padrao == "bilateral":
        return [(CX + (-1) ** k * 70, CY - 90 + 180 * (k // 2) / max(1, (n - 1) // 2), 1.0) for k in range(n)]
    if padrao == "concentrico":
        return [(CX, CY, 1.0 - .28 * k) for k in range(n)]
    if padrao == "triangular" and n <= 3:
        return [(CX + 105 * math.cos(-math.pi / 2 + 2 * math.pi * k / 3), CY + 95 * math.sin(-math.pi / 2 + 2 * math.pi * k / 3), 1.0) for k in range(n)]
    if padrao == "orbital":
        return [(CX, CY, 1.0)] + [(CX + 120 * math.cos(2 * math.pi * k / (n - 1)), CY + 120 * math.sin(2 * math.pi * k / (n - 1)), .7) for k in range(n - 1)]
    return [(CX + 105 * math.cos(-math.pi / 2 + 2 * math.pi * k / n), CY + 105 * math.sin(-math.pi / 2 + 2 * math.pi * k / n), 1.0) for k in range(n)]


def compor_motor(ctx, motor, mods, padrao=None, mostrar_aux=False, planeta="lua", qp="QP-02"):
    cs = ctx["conceitos"]
    n = len(cs)
    padrao = padrao or ("radial" if n > 3 else "triangular" if n == 3 else "vertical" if n == 2 else "radial")
    tracos, marcas, aux, colocados, anc = [], [], [], [], {}
    passos = []
    tam0 = {1: 220, 2: 140, 3: 128}.get(n, max(70, 340 / (n ** .7)))
    if motor == "quadrado_planetario" and qp in ("QP-01", "QP-02", "QP-04"):
        m = P.QUADRADOS[planeta]
        k = len(m)
        lado = 300
        x0 = CX - lado / 2
        aux.append({"tipo": "grade", "x": x0, "y": CY - lado / 2, "n": k, "lado": lado / k, "numeros": m})
        if qp == "QP-01":
            todos = {"texto": ctx["frase"], "papel": "estado", "peso": 1.0, "letras": letras_do_conceito(ctx["frase"], ctx["tirar_vogais"])}
            mm = gerar_quadrado(todos, planeta, "capacidade")
            t, mk, a, tr_ = _colocar(mm, CX, CY, lado, 0.0, "secundario")
            tracos += t
            marcas += mk
            passos += mm["passos"]
        else:
            for i, c in enumerate(cs):
                mm = mods[c["texto"].upper()]
                off = (i - (n - 1) / 2) * 3.0 if qp == "QP-02" else 0
                t, mk, a, tr_ = _colocar(mm, CX + off, CY + off, lado, 0.0, "secundario")
                for x in t:
                    x["concept_idx"] = i
                tracos += t
                marcas += mk
                passos += mm["passos"]
        passos.append(f"receita {qp}: {RECEITAS_QP[qp]}; a matriz original fica numa camada separada e não muda")
        return {"tracos": tracos, "marcas": marcas, "aux": aux, "passos": passos, "padrao": qp}
    pos = _arranjo(n, padrao)
    for i, c in enumerate(cs):
        mm = mods[c["texto"].upper()]
        x, y, s = pos[i]
        tam = tam0 * s * (0.7 + 0.3 * c["peso"]) if padrao != "concentrico" else 300 * s
        if motor == "quadrado_planetario" and qp in ("QP-05", "QP-06"):
            tam = tam0 * (1.25 if c["papel"] == "estado" else .7)
            if qp == "QP-06" and c["papel"] == "estado":
                x, y = CX, CY
        t, mk, a, tr_ = _colocar(mm, x, y, tam, 0.0, "secundario")
        for tt in t:
            tt["concept_idx"] = i
        tracos += t
        marcas += mk
        anc[mm["id"]] = a
        colocados.append({"id": mm["id"], "caixa": _caixa(t), "papel": c["papel"], "palavra": c["texto"].upper()})
        passos += mm["passos"]
        if mostrar_aux and motor == "roda_letras":
            aux.append({"tipo": "roda", "cx": x, "cy": y, "r": tam / 2})
        if motor == "quadrado_planetario":
            k = mm["ordem"]
            aux.append({"tipo": "grade", "x": x - tam / 2, "y": y - tam / 2, "n": k, "lado": tam / k, "numeros": P.QUADRADOS[planeta] if mostrar_aux else None})
    caixas = {c["id"]: c["caixa"] for c in colocados}
    for i in range(len(colocados) - 1):
        a, b = colocados[i], colocados[i + 1]
        rel = RELACOES.get((a["papel"], b["papel"])) or RELACOES.get((b["papel"], a["papel"])) or "encadeamento"
        con = conectar(anc[a["id"]], anc[b["id"]], tracos, caixas, "curva" if motor != "quadrado_planetario" else "reto", rel)
        if con:
            tracos.append(con)
            passos.append(f"conexão {a['palavra']} → {b['palavra']}: {rel} (custo {con['custo']})")
    passos.append(f"padrão de composição: {padrao}" + (" (M01-E: um monograma por palavra, ligados por âncoras)" if motor == "letras_condensadas" and n > 1 else ""))
    return {"tracos": tracos, "marcas": marcas, "aux": aux, "passos": passos, "padrao": padrao}


# ============================================================================ SVG (completo, monocromático, colorido por camadas)
CORES = {"contorno": "#cfe0f2", "eixos": "#8497ab", "estrutura": "#93acc9", "nucleo": "#f0d9a8", "conexao": "#e5b3b3", "terminacao": "#d6c98f", "auxiliar": "#4a5a6b"}
CORES_MOTOR = {"letras_condensadas": "#a9d6bd", "roda_letras": "#c9b2e0", "quadrado_planetario": "#e5c3a3", "letra_sintese": "#f0d9a8"}
CORES_CLARO = {"contorno": "#1d2b3a", "eixos": "#5a6b7c", "estrutura": "#4a6a8f", "nucleo": "#8a5a00", "conexao": "#a33a3a", "terminacao": "#7a6a10", "auxiliar": "#b8c0c8"}
CORES_MOTOR_CLARO = {"letras_condensadas": "#1a7f4b", "roda_letras": "#6a3fa0", "quadrado_planetario": "#9a5a20", "letra_sintese": "#8a5a00"}
CORES_CONCEITO = ["#a9d6bd", "#c9b2e0", "#e5c3a3", "#9fc6e0", "#e0b2c9", "#c9d69f"]
LARGURA = {"contorno": 2.4, "eixos": 1.3, "estrutura": 1.2, "nucleo": 3.4, "secundario": 2.1, "conexao": 1.8, "terminacao": 1.7, "auxiliar": .7}


def _cor(t, claro, mono):
    if mono:
        return "#111111" if claro else "#e4ebf2"
    cam = t["camada"]
    if cam == "secundario":
        if "concept_idx" in t:
            return CORES_CONCEITO[t["concept_idx"] % len(CORES_CONCEITO)] if not claro else ["#1a7f4b", "#6a3fa0", "#9a5a20", "#1f5f8f", "#a03a6a", "#5a7a10"][t["concept_idx"] % 6]
        return (CORES_MOTOR_CLARO if claro else CORES_MOTOR).get(t.get("motor"), "#cfe0f2")
    if cam == "estrutura" and t.get("motor") in CORES_MOTOR:
        return (CORES_MOTOR_CLARO if claro else CORES_MOTOR)[t["motor"]]
    return (CORES_CLARO if claro else CORES).get(cam, "#cfe0f2")


def svg(des, claro=False, mono=False, tam=420, animar=False, aux=None):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {W:.0f}" width="{tam}" height="{tam}" role="img" aria-label="sigilo" class="sg2{" anim" if animar else ""}">']
    if claro:
        out.append(f'<rect width="{W:.0f}" height="{W:.0f}" fill="#ffffff"/>')
    fraco = "#c8ced4" if claro else "#3c4a58"
    for a in (aux or []):
        if a["tipo"] == "grade":
            n, lado, x, y = a["n"], a["lado"], a["x"], a["y"]
            out.append(f'<g class="cam-auxiliar"><rect x="{x:.1f}" y="{y:.1f}" width="{lado * n:.1f}" height="{lado * n:.1f}" fill="none" stroke="{fraco}" stroke-width=".8"/>')
            for k in range(1, n):
                out.append(f'<line x1="{x + k * lado:.1f}" y1="{y:.1f}" x2="{x + k * lado:.1f}" y2="{y + lado * n:.1f}" stroke="{fraco}" stroke-width=".5"/>'
                           f'<line x1="{x:.1f}" y1="{y + k * lado:.1f}" x2="{x + lado * n:.1f}" y2="{y + k * lado:.1f}" stroke="{fraco}" stroke-width=".5"/>')
            if a.get("numeros"):
                fs = max(5.0, min(12.0, lado * .34))
                for i, l in enumerate(a["numeros"]):
                    for j, v in enumerate(l):
                        out.append(f'<text x="{x + (j + .5) * lado:.1f}" y="{y + (i + .5) * lado:.1f}" font-size="{fs:.1f}" text-anchor="middle" dominant-baseline="central" fill="{fraco}" font-family="Arial">{v}</text>')
            out.append("</g>")
        elif a["tipo"] == "roda":
            out.append(f'<g class="cam-auxiliar"><circle cx="{a["cx"]:.1f}" cy="{a["cy"]:.1f}" r="{a["r"]:.1f}" fill="none" stroke="{fraco}" stroke-width=".6"/>')
            for i in range(26):
                ang = 2 * math.pi * i / 26 - math.pi / 2
                out.append(f'<text x="{a["cx"] + a["r"] * 1.12 * math.cos(ang):.1f}" y="{a["cy"] + a["r"] * 1.12 * math.sin(ang):.1f}" font-size="{max(4, a["r"] * .1):.1f}" '
                           f'text-anchor="middle" dominant-baseline="central" fill="{fraco}" font-family="Arial">{chr(65 + i)}</text>')
            out.append("</g>")
    for k, t in enumerate(des["tracos"]):
        if len(t["pts"]) < 2:
            continue
        cor = _cor(t, claro, mono)
        lw = LARGURA.get(t["camada"], 1.8) * (1.0 if not mono else 1.05)
        if t.get("tipo") == "marca":
            lw = 1.0
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in t["pts"])
        out.append(f'<polyline class="cam-{t["camada"]} mot-{t.get("motor", "x")}" style="--d:{k}" pathLength="1" fill="none" stroke="{cor}" stroke-width="{lw}" '
                   f'stroke-linejoin="round" stroke-linecap="round" points="{pts}"/>')
    ini, fim = ("#1a7f4b", "#b3261e") if claro else ("#a9d6bd", "#e5b3b3")
    if mono:
        ini = fim = "#111111" if claro else "#e4ebf2"
    for m in des.get("marcas", []):
        cls = f'cam-{m.get("camada", "secundario")}'
        if m["tipo"] == "inicio":
            out.append(f'<circle class="{cls}" cx="{m["x"]:.1f}" cy="{m["y"]:.1f}" r="3.6" fill="none" stroke="{ini}" stroke-width="1.6"/>')
        elif "de" in m:
            dx, dy = m["x"] - m["de"][0], m["y"] - m["de"][1]
            n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n * 4.5, dx / n * 4.5
            out.append(f'<line class="{cls}" x1="{m["x"] - nx:.1f}" y1="{m["y"] - ny:.1f}" x2="{m["x"] + nx:.1f}" y2="{m["y"] + ny:.1f}" stroke="{fim}" stroke-width="2"/>')
    for p in des.get("pontos", []):
        cor = (CORES_CLARO if claro else CORES)["terminacao" if p["camada"] == "terminacao" else "nucleo"] if not mono else ("#111111" if claro else "#e4ebf2")
        out.append(f'<circle class="cam-{p["camada"]}" cx="{p["x"]:.1f}" cy="{p["y"]:.1f}" r="{p["r"]}" fill="{cor}"/>')
    out.append("</svg>")
    return "".join(out)


def assinatura(des):
    txt = "|".join(",".join(f"{x:.1f}:{y:.1f}" for x, y in t["pts"]) for t in des["tracos"])
    return hashlib.sha256(txt.encode()).hexdigest()[:12]


def camadas(des):
    c = {}
    for t in des["tracos"]:
        c[t["camada"]] = c.get(t["camada"], 0) + 1
    for p in des.get("pontos", []):
        c[p["camada"]] = c.get(p["camada"], 0) + 1
    return c


# ============================================================================ 15. algoritmo unificado
NOMES_CAMADA = {"contorno": "01 Contorno", "eixos": "02 Eixos", "estrutura": "03 Estrutura geométrica", "nucleo": "04 Núcleo", "secundario": "05 Símbolos secundários (módulos)",
                "conexao": "06 Conexões", "terminacao": "07 Marcadores e terminações", "auxiliar": "Matrizes auxiliares"}


def configurar(d, ctx):
    perfil = ctx["perfil"]
    freq = ctx["frequencia"]
    receita = str(d.get("receita") or perfil["receita"] or "INT-10")
    if receita not in RECEITAS_INT:
        raise ValueError("Receita desconhecida.")
    molde_ = str(d.get("molde") or perfil["molde"] or MOLDES[(freq["raiz"] - 1) % len(MOLDES)])
    if molde_ not in MOLDES:
        raise ValueError("Molde desconhecido.")
    comp = str(d.get("complexidade") or "moderado")
    if comp not in COMPLEXIDADE:
        raise ValueError("Complexidade desconhecida.")
    planeta = str(d.get("planeta") or ctx["planeta"])
    if planeta not in P.QUADRADOS:
        raise ValueError("Planeta desconhecido.")
    geo = str(d.get("geometria") or "intencao")
    lados = perfil["lados"] if geo == "intencao" and perfil["lados"] else max(3, freq["raiz"]) if freq["raiz"] >= 3 else 6
    var = d.get("variacoes", 10)
    if isinstance(var, bool) or not isinstance(var, int) or not 1 <= var <= 10:
        raise ValueError("Variações: de 1 a 10.")
    cont = str(d.get("contorno") or ("onda" if (perfil.get("onda") or 0) > 0 else "circulo"))
    if cont not in ("circulo", "onda"):
        raise ValueError("Contorno é circulo ou onda.")
    nuc = str(d.get("nucleo") or "auto")
    if nuc not in ("auto", "letra", "monograma"):
        raise ValueError("Núcleo é auto, letra ou monograma.")
    cod = str(d.get("codificacao") or "capacidade")
    if cod not in ("capacidade", "reducao"):
        raise ValueError("Codificação é capacidade ou reducao.")
    mot = d.get("motores")
    todos = ["letras_condensadas", "roda_letras", "quadrado_planetario"]
    mot = [m for m in mot if m in todos] if isinstance(mot, list) else todos
    if not mot:
        raise ValueError("Escolha ao menos um método para a composição.")
    return {"motores": mot, "receita": receita, "molde": molde_, "complexidade": comp, "planeta": planeta, "lados": lados, "variacoes": var, "contorno": cont, "nucleo": nuc,
            "codificacao": cod, "fusao": d.get("fusao", True) is not False, "geometria": geo}


def gerar_conjunto(d):
    """ação 'sig2_gerar': as quatro colunas (letras condensadas, roda, quadrado, composição integrada) + receita, camadas, nota e módulos"""
    frase = d.get("frase", "")
    if not isinstance(frase, str):
        raise ValueError("A frase é um texto.")
    modo = str(d.get("modo") or "semantico")
    ctx = interpretar(frase, d.get("intencao"), modo, d.get("tirar_vogais", True) is not False)
    cfg = configurar(d, ctx)
    mono, roda, quad = _modulos_base(ctx, cfg["planeta"], cfg["codificacao"], cfg["fusao"])
    for m in list(mono.values()) + list(roda.values()) + list(quad.values()):
        m["proveniencia"]["frase_original"] = ctx["frase"]
    cfg["_mods"] = (mono, roda, quad)
    claro, mono_cor, tam = bool(d.get("claro")), bool(d.get("mono")), max(120, min(900, int(d.get("tam") or 380)))
    aux_on = d.get("auxiliares", True) is not False
    padrao_roda = d.get("padrao_roda") if d.get("padrao_roda") in PADROES_RODA else None
    qp = d.get("qp") if d.get("qp") in RECEITAS_QP else "QP-02"
    if qp == "QP-07":
        qp = "QP-03"
    col = {}
    for chave, motor, mods in (("letras_condensadas", "letras_condensadas", mono), ("roda_de_letras", "roda_letras", roda), ("quadrado_planetario", "quadrado_planetario", quad)):
        r = compor_motor(ctx, motor, mods, padrao_roda if motor == "roda_letras" else ("bilateral" if motor == "letras_condensadas" and len(ctx["conceitos"]) == 2 else None),
                         aux_on, cfg["planeta"], qp)
        des = {"tracos": r["tracos"], "marcas": r["marcas"], "pontos": []}
        col[chave] = {"svg": svg(des, claro, mono_cor, tam, aux=r["aux"] if aux_on else None), "svg_mono": svg(des, True, True, tam, aux=r["aux"] if aux_on else None),
                      "passos": r["passos"], "padrao": r["padrao"], "assinatura": assinatura(des), "camadas": camadas(des)}
    # 4ª coluna: candidatos (13: 5 a 10 por receita) e o melhor pela nota Qf
    receitas = [cfg["receita"]] if cfg["receita"] != "INT-10" else ["INT-01", "INT-03", "INT-04", "INT-06", "INT-09"]
    cands = []
    for rc in receitas:
        c2 = dict(cfg, receita=rc)
        for v in range(cfg["variacoes"] if cfg["receita"] != "INT-10" else max(1, cfg["variacoes"] // 2)):
            des = compor_integrado(ctx, c2, v)
            cands.append((des["nota"]["Qf"], rc, v, des))
    cands.sort(key=lambda x: (-x[0], x[2]))
    qf, rc, v, best = cands[0]
    again = compor_integrado(ctx, dict(cfg, receita=rc), v)
    best["nota"]["R"] = 1.0 if assinatura(again) == assinatura(best) else 0.0
    col["composicao_integrada"] = {"svg": svg(best, claro, mono_cor, tam), "svg_mono": svg(best, True, True, tam), "svg_claro": svg(best, True, False, tam),
                                   "assinatura": assinatura(best), "nota": best["nota"], "receita": rc, "receita_nome": RECEITAS_INT[rc], "variacao": v,
                                   "candidatos": [{"receita": c[1], "variacao": c[2], "Qf": c[0]} for c in cands[:12]],
                                   "passos": [f"{n}: {t}" for n, t in best["receita_txt"]], "camadas": camadas(best),
                                   "modulos_usados": [{k: m[k] for k in ("id", "motor", "palavra", "papel", "peso", "transformacao")} for m in best["colocados"]]}
    modulos = [{k: v for k, v in m.items() if k not in ("geometria_original",)} for m in list(mono.values()) + list(roda.values()) + list(quad.values())]
    cfg_pub = {k: v for k, v in cfg.items() if not k.startswith("_")}
    return {"versao": VERSAO, "interpretacao": {k: ctx[k] for k in ("frase", "modo", "intencao", "intencao_nome", "conceitos", "frequencia", "planeta", "estrutura")},
            "config": cfg_pub, "colunas": col, "modulos": modulos, "matrizes": _VALIDAS, "nomes_camada": NOMES_CAMADA,
            "aviso": "Estudo de composição gráfica. As receitas e pesos são propostas de engenharia, não regras antigas; o estudo de ponto não é ponto riscado "
                     "religioso; a frequência é um número tirado das letras. O programa não promete efeito no mundo."}


def catalogo():
    return {"versao": VERSAO, "intencoes": [{"id": k, "nome": p["nome"], "planeta": p["planeta"], "molde": p["molde"], "receita": p["receita"], "descricao": p["descricao"]}
                                            for k, p in PERFIS.items()],
            "moldes": [{"id": m, "nome": MOLDE_NOME[m]} for m in MOLDES], "receitas": RECEITAS_INT, "complexidades": {k: v["nome"] for k, v in COMPLEXIDADE.items()},
            "padroes_roda": PADROES_RODA, "receitas_qp": RECEITAS_QP, "matrizes": _VALIDAS, "nomes_camada": NOMES_CAMADA}


# ============================================================================ aba Símbolos: frase → geometria sagrada pela frequência
SIGNIFICADO_RAIZ = {1: ("ponto e círculo", "unidade, começo"), 2: ("vesica piscis (dois círculos)", "par, encontro"), 3: ("triângulo", "trindade, criação"),
                    4: ("quadrado", "estrutura, terra"), 5: ("pentagrama", "ser humano, os cinco sentidos"), 6: ("hexagrama e flor da vida", "equilíbrio, união"),
                    7: ("heptagrama", "ciclos, os sete planetas clássicos"), 8: ("octograma", "ordem, renovação"), 9: ("eneagrama", "conclusão, totalidade")}


def mandala(d):
    """ação 'sig2_mandala': escreve o que quer → a frequência da frase escolhe a geometria sagrada; cada palavra vira um anel com sua própria onda"""
    frase = str(d.get("frase") or "")[:200]
    ctx = interpretar(frase, d.get("intencao"), "semantico", True)
    freq = ctx["frequencia"]
    raiz = freq["raiz"]
    tracos, pontos = [], []
    a_onda = float(d.get("amplitude") if isinstance(d.get("amplitude"), (int, float)) else (ctx["perfil"].get("onda") or .02))
    a_onda = max(0.0, min(.08, a_onda))
    tracos += contorno({"onda": a_onda, "duplo": False}, freq, "onda" if a_onda > 0 else "circulo")
    apoio = None
    if raiz in (1, 2):
        # 1 e 2 não formam polígono: a forma deles fica no centro e a estrutura de apoio vem da intenção (ou do hexágono, o padrão da flor da vida)
        apoio = ctx["perfil"].get("lados") or 6
        tracos += geometria_sagrada(apoio, R0 * .95)
    if raiz == 1:
        tracos.append({"pts": _circ(CX, CY, R0 * .5, 90), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
        pontos.append({"x": CX, "y": CY, "r": 5, "camada": "nucleo"})
    elif raiz == 2:
        for s in (-1, 1):
            tracos.append({"pts": _circ(CX + s * R0 * .3, CY, R0 * .6, 90), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
    else:
        tracos += geometria_sagrada(raiz, R0 * .95)
        if raiz == 6:
            for k in range(6):
                a = -math.pi / 2 + k * math.pi / 3
                tracos.append({"pts": _circ(CX + R0 * .32 * math.cos(a), CY + R0 * .32 * math.sin(a), R0 * .32, 60), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
            tracos.append({"pts": _circ(CX, CY, R0 * .32, 60), "camada": "estrutura", "motor": "estrutura", "modulo": "G"})
    aneis = []
    for i, c in enumerate(ctx["conceitos"]):
        f = frequencia(c["texto"])
        r = R0 * (.78 - .14 * i)
        k = f["ondas"]
        pts = [(CX + r * (1 + .035 * math.sin(k * t)) * math.cos(t), CY + r * (1 + .035 * math.sin(k * t)) * math.sin(t)) for t in (2 * math.pi * j / 240 for j in range(241))]
        tracos.append({"pts": pts, "camada": "secundario", "motor": "letras_condensadas", "modulo": c["texto"].upper(), "concept_idx": i})
        aneis.append({"palavra": c["texto"], "soma": f["soma"], "raiz": f["raiz"], "ondas": k})
    nt, npontos, nanc, letra = nucleo_letra(ctx["conceitos"][0], 92)
    tracos += nt
    pontos += npontos
    forma, sentido = SIGNIFICADO_RAIZ[raiz]
    des = {"tracos": tracos, "marcas": [], "pontos": pontos}
    return {"svg": svg(des, bool(d.get("claro")), bool(d.get("mono")), max(160, min(900, int(d.get("tam") or 420)))), "svg_claro": svg(des, True, False, 900),
            "frequencia": freq, "forma": forma, "sentido": sentido, "letra": letra, "aneis": aneis, "intencao": ctx["intencao_nome"],
            "explicacao": [f"Soma das letras de '{ctx['frase']}' (A=1 … Z=26): {freq['soma']} → {freq['conta']} → raiz {raiz}.",
                           f"Raiz {raiz} na tradição pitagórica da geometria sagrada: {forma} ({sentido}). É leitura de tradição, não medida."
                           + (f" Como {raiz} não forma polígono, a estrutura de apoio é o polígono de {apoio} lados da intenção." if apoio else ""),
                           f"Contorno: {'círculo perfeito' if a_onda == 0 else f'onda suave com {freq['ondas']} ondas'}; cada palavra principal vira um anel com o seu número de ondas.",
                           f"No centro, a letra {letra}: a inicial da palavra principal representa a frase inteira."]}
