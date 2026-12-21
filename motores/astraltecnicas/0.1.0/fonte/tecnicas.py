# -*- coding: utf-8 -*-
"""ASTRAL · TÉCNICAS DAS 12 ÁREAS + CRUZAMENTO (Claude, 07/12/2026, pedido do doug).

Doze áreas da astrologia de hoje, cada uma com técnicas CALCULADAS sobre o mapa (nada de texto pronto sem conta):
 1 personalidade e desenvolvimento psicológico   2 familiar, ancestral e transgeracional (astrogenealogia)
 3 relacionamentos e grupos                       4 cármica, espiritual e evolutiva
 5 preditiva e ciclos de vida                     6 geográfica e de localização
 7 vocacional e profissional                      8 eventos e tomada de decisão (horária)
 9 harmônica, matemática e geométrica            10 sombras e inconsciente
11 empresarial, financeira e coletiva            12 médica e corporal HISTÓRICA (não é orientação de saúde)

Cada técnica devolve linhas para a tela E "testemunhos" (técnica, casa-tema, planeta, sinal +1/0/−1, peso). O CRUZAMENTO junta os
testemunhos de todas as técnicas: quantas técnicas DIFERENTES apontam para a mesma casa-tema ou o mesmo planeta (convergência,
a "regra dos três testemunhos" da tradição) e quanto elas discordam entre si (variância do sinal). Faz o mesmo com o tempo:
os "senhores do tempo" de cada sistema (profecção, firdaria, liberação zodiacal, dasha védico) — quando vários sistemas elegem o
mesmo planeta para o mesmo período, isso é destacado.

Tabelas da tradição (regências, exaltações, triplicidades de Doroteu, termos egípcios, faces caldeias, firdaria, anos menores da
liberação zodiacal, melotesia) escritas de memória por Claude a partir das fontes clássicas (Ptolomeu, Doroteu, Valente, Abu Ma'shar,
Lilly) e conferidas na pesquisa de 07/12. Leitura simbólica: concordância entre técnicas não é prova de nada; serve para refletir."""
import datetime
import html
import math
import statistics
import time

from . import efemerides as E
from . import dados as D
from . import ancestral as ANC

# ------------------------------------------------------------------ tabelas da tradição
SIG = [s[0] for s in E.SIGNOS]
REGENTE = ["mar", "ven", "mer", "lua", "sol", "mer", "ven", "mar", "jup", "sat", "sat", "jup"]
REGENTE_MODERNO = {7: "plu", 10: "ura", 11: "net"}
EXALTACAO = {"sol": (0, 19), "lua": (1, 3), "mer": (5, 15), "ven": (11, 27), "mar": (9, 28), "jup": (3, 15), "sat": (6, 21)}
TRIPLICIDADE = {"fogo": ("sol", "jup", "sat"), "terra": ("ven", "lua", "mar"), "ar": ("sat", "mer", "jup"), "água": ("ven", "mar", "lua")}
TERMOS = [  # termos egípcios: (regente, grau final)
    [("jup", 6), ("ven", 12), ("mer", 20), ("mar", 25), ("sat", 30)], [("ven", 8), ("mer", 14), ("jup", 22), ("sat", 27), ("mar", 30)],
    [("mer", 6), ("jup", 12), ("ven", 17), ("mar", 24), ("sat", 30)], [("mar", 7), ("ven", 13), ("mer", 19), ("jup", 26), ("sat", 30)],
    [("jup", 6), ("ven", 11), ("sat", 18), ("mer", 24), ("mar", 30)], [("mer", 7), ("ven", 17), ("jup", 21), ("mar", 28), ("sat", 30)],
    [("sat", 6), ("mer", 14), ("jup", 21), ("ven", 28), ("mar", 30)], [("mar", 7), ("ven", 11), ("mer", 19), ("jup", 24), ("sat", 30)],
    [("jup", 12), ("ven", 17), ("mer", 21), ("sat", 26), ("mar", 30)], [("mer", 7), ("jup", 14), ("ven", 22), ("sat", 26), ("mar", 30)],
    [("mer", 7), ("ven", 13), ("jup", 20), ("mar", 25), ("sat", 30)], [("ven", 12), ("jup", 16), ("mer", 19), ("mar", 28), ("sat", 30)]]
CALDEIA = ["sat", "jup", "mar", "sol", "ven", "mer", "lua"]
SETE = ("sol", "lua", "mer", "ven", "mar", "jup", "sat")
MODERNOS = ("ura", "net", "plu")
N = dict(D.NOMES)
N.update({"nos": "Nodo Sul", "fort": "Parte da Fortuna", "esp": "Parte do Espírito", "ic": "Fundo do Céu"})
DIA_SEMANA = ["lua", "mar", "mer", "jup", "ven", "sat", "sol"]          # segunda=0 … domingo=6 (regente do dia)
FIRDARIA_DIA = [("sol", 10), ("ven", 8), ("mer", 13), ("lua", 9), ("sat", 11), ("jup", 12), ("mar", 7), ("nod", 3), ("nos", 2)]
FIRDARIA_NOITE = [("lua", 9), ("sat", 11), ("jup", 12), ("mar", 7), ("sol", 10), ("ven", 8), ("mer", 13), ("nod", 3), ("nos", 2)]
ANOS_MENORES = [15, 8, 20, 25, 19, 20, 8, 15, 12, 27, 30, 12]          # liberação zodiacal (Valente)
CASA_TEMA = {1: "corpo e identidade", 2: "dinheiro e valores", 3: "comunicação e irmãos", 4: "lar, família e raízes", 5: "amor, filhos e criação",
             6: "trabalho diário e saúde", 7: "parcerias e casamento", 8: "crises, heranças e o dinheiro dos outros", 9: "estudos, viagens e fé",
             10: "carreira e reputação", 11: "amigos, grupos e projetos", 12: "inconsciente, retiro e o que está oculto"}
PLANETA_TEMA = {"sol": "identidade e vitalidade", "lua": "emoção, mãe e memória", "mer": "mente e comunicação", "ven": "amor, valor e prazer",
                "mar": "ação, desejo e conflito", "jup": "expansão, fé e oportunidade", "sat": "limite, dever e o pai/autoridade",
                "ura": "ruptura e liberdade", "net": "sonho, dissolução e espiritualidade", "plu": "poder, perda e renascimento",
                "nod": "direção de crescimento", "nos": "herança e zona de conforto", "lil": "o recusado e o instinto"}
MELOTESIA = ["cabeça e rosto", "garganta e pescoço", "ombros, braços, mãos e pulmões", "peito, estômago e seios", "coração, costas e coluna",
             "intestinos e digestão", "rins e região lombar", "órgãos genitais e excreção", "quadris e coxas", "joelhos, ossos e pele",
             "tornozelos e circulação", "pés e sistema linfático"]
QUALIDADE_SIGNO = {"fogo": ("quente", "seco"), "terra": ("frio", "seco"), "ar": ("quente", "úmido"), "água": ("frio", "úmido")}
TEMPERAMENTO = {("quente", "seco"): "colérico", ("frio", "seco"): "melancólico", ("quente", "úmido"): "sanguíneo", ("frio", "úmido"): "fleumático"}
QUALIDADE_PLANETA = {"sol": ("quente", "seco"), "lua": ("frio", "úmido"), "mer": ("frio", "seco"), "ven": ("frio", "úmido"), "mar": ("quente", "seco"),
                     "jup": ("quente", "úmido"), "sat": ("frio", "seco")}
AREAS = [
    (1, "Personalidade e psicologia", "Como você é por dentro: equilíbrio, regente do mapa, padrão do desenho, dignidades, ponto da idade e os mapas de persona."),
    (2, "Família e ancestrais (astrogenealogia)", "Casas IV, VIII e XII, eixo Fundo do Céu–Meio do Céu, nodos, planetas lentos e repetições entre os mapas da família."),
    (3, "Relacionamentos e grupos", "Mapa Davison, sinastria dracônica, mapa do grupo e multicomposto. A sinastria e o composto completos ficam em Mapa pronto → nós dois."),
    (4, "Cármica, espiritual e evolutiva", "Nodos, Plutão e polaridade, retrógrados, casa 12, Parte do Espírito, mapa dracônico, regente esotérico, eclipse pré-natal e estrelas fixas."),
    (5, "Preditiva e ciclos de vida", "Profecção anual e mensal, firdaria, liberação zodiacal, idades de Ptolomeu, Lua progredida, ciclos de vida e revoluções de cada planeta."),
    (6, "Geográfica e localização", "Espaço local (para que direção cada planeta aponta) e mapa relocado para outra cidade."),
    (7, "Vocacional e profissional", "Meio do Céu e seu regente, casas 2, 6 e 10, Parte da Fortuna, almuten e planeta oriental."),
    (8, "Eventos e decisões", "Mapa do momento (horária): condições antes de julgar, significadores e a Lua."),
    (9, "Harmônica, matemática e geométrica", "Harmônicos 5, 7 e 9, pontos médios no disco de 90°, antiscia, aspectos menores, declinações e figuras do mapa."),
    (10, "Sombras e inconsciente", "Lilith, Plutão, casas 8 e 12, planetas sem aspecto e tensões sem saída."),
    (11, "Empresarial, financeira e coletiva", "Grande conjunção Júpiter–Saturno no seu mapa, casas do dinheiro e as gerações que passam por você."),
    (12, "Médica e corporal (histórica)", "Melotesia (signo e parte do corpo) e temperamento antigo. Só tradição; não é orientação de saúde."),
    (13, "Védica: mapas divisionais", "Os 16 vargas de Parashara (D1 a D60) no quadro do sul da Índia, vargottama e D10 da carreira."),
]


# ------------------------------------------------------------------ utilidades
def _n360(x):
    return x % 360.0


def _dist(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _sig(lon):
    return int(_n360(lon) // 30)


def _grau(lon):
    return E.fmt_grau(_n360(lon))


def L1(cid, jd):
    """Longitude de UM corpo (36 vezes mais rápido que E.posicoes, que calcula todos com velocidade)."""
    return E._lon_corpo(cid, E.jd_tt(jd))


def _gs(lon):
    return f"{E.fmt_grau(_n360(lon))} de {SIG[_sig(lon)]}"


def _dt(jd, fuso=-3.0):
    return f"{E.jd_para_data(jd, fuso):%d/%m/%Y %H:%M}"


def _hoje():
    return datetime.date.today()


def _data_nasc(mapa):
    a, m, d = [int(x) for x in mapa["pessoa"]["data"].split("-")]
    return datetime.date(a, m, d)


def _idade(mapa, hoje):
    dn = _data_nasc(mapa)
    return hoje.year - dn.year - ((hoje.month, hoje.day) < (dn.month, dn.day))


def _lon(mapa):
    L = {p["id"]: p["lon"] for p in mapa["pontos"]}
    if "nod" in L:
        L["nos"] = _n360(L["nod"] + 180)
    if "mc" in L:
        L["ic"] = _n360(L["mc"] + 180)
    return L


def _casa(mapa, lon):
    return E.casa_de(lon, mapa["cuspides"]) if mapa.get("cuspides") else None


def regente(signo, moderno=False):
    return (REGENTE_MODERNO.get(signo) if moderno else None) or REGENTE[signo]


def diurno(mapa):
    """Seita: mapa diurno se o Sol está acima do horizonte (casas 7 a 12). Sem hora, não dá para saber (None)."""
    if not mapa.get("cuspides"):
        return None
    sol = next(p for p in mapa["pontos"] if p["id"] == "sol")
    return sol["casa"] in (7, 8, 9, 10, 11, 12)


def dignidade(pl, lon, dia=True):
    """Pontos de dignidade essencial (Lilly): domicílio 5, exaltação 4, triplicidade 3, termo 2, face 1; exílio −5, queda −4, peregrino −5."""
    if pl not in SETE:
        return 0, []
    s, g = _sig(lon), _n360(lon) % 30
    pts, tit = 0, []
    if REGENTE[s] == pl:
        pts += 5; tit.append("domicílio")
    if EXALTACAO.get(pl, (None,))[0] == s:
        pts += 4; tit.append("exaltação")
    tri = TRIPLICIDADE[E.SIGNOS[s][2]]
    if (tri[0] if dia else tri[1]) == pl:
        pts += 3; tit.append("triplicidade")
    if next(r for r, fim in TERMOS[s] if g < fim) == pl:
        pts += 2; tit.append("termo")
    if CALDEIA[(s * 3 + int(g // 10) + 2) % 7] == pl:
        pts += 1; tit.append("face")
    if REGENTE[(s + 6) % 12] == pl:
        pts -= 5; tit.append("exílio")
    if EXALTACAO.get(pl, (None,))[0] == (s + 6) % 12:
        pts -= 4; tit.append("queda")
    if not any(t in tit for t in ("domicílio", "exaltação", "triplicidade", "termo", "face")):
        pts -= 5; tit.append("peregrino")
    return pts, tit


def regentes_do_grau(lon, dia=True):
    """Quem tem dignidade num grau: usado no almuten."""
    s, g = _sig(lon), _n360(lon) % 30
    out = {}
    out[REGENTE[s]] = out.get(REGENTE[s], 0) + 5
    for pl, (sx, _) in EXALTACAO.items():
        if sx == s:
            out[pl] = out.get(pl, 0) + 4
    tri = TRIPLICIDADE[E.SIGNOS[s][2]][0 if dia else 1]
    out[tri] = out.get(tri, 0) + 3
    t = next(r for r, fim in TERMOS[s] if g < fim)
    out[t] = out.get(t, 0) + 2
    f = CALDEIA[(s * 3 + int(g // 10) + 2) % 7]
    out[f] = out.get(f, 0) + 1
    return out


def _t(tecnica, area, casa=None, planeta=None, sinal=0, peso=1.0, texto=""):
    return {"tecnica": tecnica, "area": area, "casa": casa, "planeta": planeta, "sinal": sinal, "peso": peso, "texto": texto}


def _tom_planeta(pl, lon, dia):
    p, _ = dignidade(pl, lon, dia)
    return 1 if p >= 4 else (-1 if p <= -4 else 0)


def _mapa_jd(jd, lat, lon, sistema="placidus"):
    """Mapa leve para um instante qualquer (horária, Davison, relocado)."""
    pos = E.posicoes(jd)
    cas = E.casas(jd, lat, lon, sistema)
    cus = cas["cuspides"]
    pontos = [D._pto(i, D.NOMES[i], pos[i][0], pos[i][1], cus) for i in [c[0] for c in E.CORPOS]]
    pontos.append(D._pto("asc", "Ascendente", cas["asc"], 0, cus))
    pontos.append(D._pto("mc", "Meio do Céu", cas["mc"], 0, cus))
    return {"jd_ut": jd, "pontos": pontos, "cuspides": cus, "aspectos": D.aspectos_entre(pontos, pontos, mesmo=True), "pessoa": {}}


def _tabela(cab, linhas):
    return {"cab": cab, "linhas": linhas}


# ================================================================== 1 · PERSONALIDADE
def area1(mapa, ctx):
    L, dia = _lon(mapa), ctx["dia"]
    out, tes = [], []
    el, mo = mapa["elementos"], mapa["modos"]
    forte_el, fraco_el = max(el, key=el.get), min(el, key=el.get)
    forte_mo = max(mo, key=mo.get)
    out.append(("Equilíbrio de elementos e ritmos", f"Elemento mais forte: <b>{forte_el}</b>; mais fraco: <b>{fraco_el}</b> ({el[fraco_el]:.1f} pontos). "
                f"Ritmo dominante: <b>{forte_mo}</b>.", _tabela(["Elemento", "Pontos"], [[k, f"{v:.1f}"] for k, v in el.items()])))
    # regente do mapa
    if mapa.get("asc") is not None:
        rg = regente(mapa["asc"])
        prg = next(p for p in mapa["pontos"] if p["id"] == rg)
        pts, tit = dignidade(rg, prg["lon"], dia)
        out.append(("Regente do mapa", f"Ascendente em {SIG[mapa['asc']]}: o regente é <b>{N[rg]}</b>, em {prg['signo_nome']} na casa {prg['casa']} "
                    f"({', '.join(tit)}; {pts:+d} pontos de dignidade). É o planeta que \"pilota\" o mapa.", None))
        tes.append(_t("Regente do mapa", 1, prg["casa"], rg, 1 if pts > 0 else (-1 if pts < -4 else 0), 1.5, f"regente do mapa na casa {prg['casa']}"))
        if dia is not None:
            out.append(("Seita (dia ou noite)", f"Mapa <b>{'diurno' if dia else 'noturno'}</b>: o Sol estava {'acima' if dia else 'abaixo'} do horizonte. "
                        f"Benéfico da seita: {'Júpiter' if dia else 'Vênus'}; maléfico mais difícil: {'Marte' if dia else 'Saturno'}.", None))
            tes.append(_t("Seita", 1, None, "jup" if dia else "ven", 1, 0.8, "benéfico da seita"))
            tes.append(_t("Seita", 1, None, "mar" if dia else "sat", -1, 0.8, "maléfico fora da seita"))
    # dignidades
    linhas = []
    for pl in SETE:
        pts, tit = dignidade(pl, L[pl], dia if dia is not None else True)
        linhas.append([N[pl], _grau(L[pl]), ", ".join(tit), f"{pts:+d}"])
        if pts >= 5 or pts <= -5:
            tes.append(_t("Dignidades", 1, _casa(mapa, L[pl]), pl, 1 if pts > 0 else -1, 1.0, f"{N[pl]} {', '.join(tit)}"))
    out.append(("Dignidades essenciais (força de cada planeta no seu signo)", "Domicílio +5, exaltação +4, triplicidade +3, termo +2, face +1; exílio −5, queda −4, "
                "peregrino −5 (tabela de Lilly, termos egípcios).", _tabela(["Planeta", "Posição", "Dignidades", "Pontos"], linhas)))
    # dispositores e recepções
    cad = {}
    for pl in SETE:
        cad[pl] = REGENTE[_sig(L[pl])]
    finais = [pl for pl in SETE if cad[pl] == pl]
    mutuas = sorted({tuple(sorted((a, b))) for a in SETE for b in SETE if a != b and cad[a] == b and cad[b] == a})
    txt = (f"Dispositor final: <b>{', '.join(N[x] for x in finais)}</b> (todos os caminhos de regência acabam nele)." if len(finais) == 1 else
           ("Mais de um planeta em domicílio: " + ", ".join(N[x] for x in finais) + "." if finais else "Não há dispositor final único: as regências formam um ciclo."))
    if mutuas:
        txt += " Recepção mútua: " + "; ".join(f"{N[a]} ↔ {N[b]}" for a, b in mutuas) + " (os dois se ajudam, como se trocassem de casa)."
    out.append(("Dispositores e recepções", txt, _tabela(["Planeta", "está no signo de"], [[N[a], N[b]] for a, b in cad.items()])))
    for x in finais[:1]:
        tes.append(_t("Dispositor final", 1, _casa(mapa, L[x]), x, 1, 1.2, "dispositor final"))
    for a, b in mutuas:
        tes += [_t("Recepção mútua", 1, _casa(mapa, L[a]), a, 1, 0.8, f"recepção com {N[b]}"), _t("Recepção mútua", 1, _casa(mapa, L[b]), b, 1, 0.8, f"recepção com {N[a]}")]
    # padrão de Jones
    pj = padrao_jones([L[p] for p in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")])
    out.append(("Padrão do desenho (Marc Edmund Jones)", f"<b>{pj[0]}</b>: {pj[1]}", None))
    # planeta mais aspectado
    cont = {}
    for a in mapa["aspectos"]:
        for k in (a["a"], a["b"]):
            cont[k] = cont.get(k, 0) + 1
    if cont:
        top = max((k for k in cont if k in L and k not in ("asc", "mc")), key=lambda k: cont[k], default=None)
        if top:
            out.append(("Planeta mais ligado", f"<b>{N[top]}</b> faz {cont[top]} aspectos: é o centro de ligação do mapa ({PLANETA_TEMA.get(top, '')}).", None))
            tes.append(_t("Planeta mais aspectado", 1, _casa(mapa, L[top]), top, 0, 1.0, "centro de ligação"))
    # ponto da idade (Huber)
    if mapa.get("cuspides"):
        ip = ponto_idade(mapa, ctx["hoje"])
        out.append(("Ponto da idade (Bruno e Louise Huber)", f"Aos {ip['idade']:.1f} anos o ponto da idade está a {_grau(ip['lon'])} ({SIG[_sig(ip['lon'])]}), "
                    f"na casa {ip['casa']}: o tema da fase é <b>{CASA_TEMA[ip['casa']]}</b>. Cada casa dura 6 anos; troca de casa aos {ip['proxima_idade']} anos.", None))
        tes.append(_t("Ponto da idade", 1, ip["casa"], None, 0, 1.0, "fase da vida"))
    return out, tes


def padrao_jones(lons):
    ls = sorted(_n360(x) for x in lons)
    gaps = sorted(((ls[(i + 1) % 10] - ls[i]) % 360, i) for i in range(10))
    maior = gaps[-1][0]
    ocupa = 360 - maior
    if ocupa <= 120:
        return "Feixe", "todos os planetas em até 120°: foco forte e especializado numa área da vida."
    if ocupa <= 180:
        return "Tigela", "planetas em meio círculo: a pessoa sente falta do lado vazio e vai atrás dele."
    # balde: um planeta sozinho do outro lado de uma tigela
    for g, i in gaps[-2:]:
        pass
    dois = gaps[-1][0] + gaps[-2][0]
    if gaps[-1][0] >= 60 and gaps[-2][0] >= 60 and abs(((gaps[-1][1] - gaps[-2][1]) % 10)) in (1, 9):
        return "Balde", "um planeta sozinho funciona como alça: ele canaliza a energia de todo o resto."
    if ocupa <= 240:
        return "Locomotiva", "um terço vazio: impulso, motor próprio; o planeta que puxa a fila dá o tom."
    if gaps[-1][0] >= 60 and gaps[-2][0] >= 60 and dois >= 150:
        return "Gangorra", "dois grupos opostos: vida de balanço entre dois polos, enxerga os dois lados."
    if maior < 60:
        return "Espalhado", "planetas por todo o círculo: interesses variados, versatilidade."
    return "Leque irregular", "grupos irregulares com pontas soltas: individualidade, caminhos próprios."


def ponto_idade(mapa, hoje):
    """Ponto da idade de Huber: sai do Ascendente e percorre cada casa em 6 anos (aqui linear dentro de cada casa, nas casas do programa)."""
    dn = _data_nasc(mapa)
    idade = (hoje - dn).days / 365.25
    cus = mapa["cuspides"]
    k = int(idade // 6) % 12
    frac = (idade % 6) / 6
    ini, fim = cus[k], cus[(k + 1) % 12]
    tam = (fim - ini) % 360
    lon = _n360(ini + tam * frac)
    return {"idade": idade, "casa": k + 1, "lon": lon, "proxima_idade": int((idade // 6 + 1) * 6)}


# ================================================================== 2 · FAMÍLIA E ANCESTRAIS
def area2(mapa, ctx):
    L, dia = _lon(mapa), ctx["dia"]
    out, tes = [], []
    tem_casas = bool(mapa.get("cuspides"))
    if tem_casas:
        linhas = []
        for h in (4, 8, 12):
            ocup = [p for p in mapa["pontos"] if p.get("casa") == h and p["id"] not in ("asc", "mc")]
            cus = mapa["cuspides"][h - 1]
            rg = regente(_sig(cus))
            linhas.append([f"Casa {h}", SIG[_sig(cus)], ", ".join(N[p["id"]] for p in ocup) or "vazia", f"{N[rg]} na casa {_casa(mapa, L[rg])}"])
            for p in ocup:
                peso = 1.5 if p["id"] in ("sat", "ura", "net", "plu", "nod", "lua", "sol") else 1.0
                tes.append(_t("Casas ancestrais IV/VIII/XII", 2, h, p["id"], -1 if p["id"] in ("sat", "plu", "mar") else 0, peso, f"{N[p['id']]} na casa {h}"))
            tes.append(_t("Regentes das casas IV/VIII/XII", 2, _casa(mapa, L[rg]), rg, 0, 0.7, f"regente da casa {h}"))
        out.append(("Casas da linhagem: IV (raiz), VIII (herança e lutos), XII (o que veio antes e não foi dito)",
                    "Quem ocupa cada casa e onde está o regente dela. Casa cheia = tema familiar ativo; regente mostra onde esse tema aparece na sua vida.",
                    _tabela(["Casa", "Signo", "Planetas dentro", "Regente"], linhas)))
        # eixo IC-MC
        ic, mc = L["ic"], L["mc"]
        lig = []
        for pl in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu", "nod", "lil"):
            for nome_ang, ang in (("Fundo do Céu", ic), ("Meio do Céu", mc)):
                d = _dist(L[pl], ang)
                if d <= 6:
                    lig.append(f"{N[pl]} a {d:.1f}° do {nome_ang}")
                    tes.append(_t("Eixo Fundo do Céu–Meio do Céu", 2, 4 if ang == ic else 10, pl, -1 if pl in ("sat", "plu") else 0, 1.6, f"{N[pl]} no {nome_ang}"))
                elif abs(d - 90) <= 4:
                    lig.append(f"{N[pl]} em quadratura ao eixo ({nome_ang})")
                    tes.append(_t("Eixo Fundo do Céu–Meio do Céu", 2, 4, pl, -1, 0.8, f"{N[pl]} em tensão com o eixo"))
        out.append(("Eixo Fundo do Céu – Meio do Céu (de onde vim → para onde vou)",
                    ("; ".join(lig) + ".") if lig else "Nenhum planeta encostado no eixo (até 6°): a herança familiar fala mais pelas casas e pelos nodos.", None))
    else:
        out.append(("Casas e eixo IV–X", "Precisam da hora de nascimento. Sem hora, ficam só nodos, planetas lentos e repetições entre mapas da família.", None))
    # nodos
    ns, nn = L["nos"], L["nod"]
    rs = regente(_sig(ns))
    conj_ns = [pl for pl in SETE + MODERNOS if _dist(L[pl], ns) <= 6]
    conj_nn = [pl for pl in SETE + MODERNOS if _dist(L[pl], nn) <= 6]
    txt = (f"Nodo Sul em {SIG[_sig(ns)]}{f' (casa {_casa(mapa, ns)})' if tem_casas else ''}: o que veio pronto da família, a zona de conforto. "
           f"Nodo Norte em {SIG[_sig(nn)]}{f' (casa {_casa(mapa, nn)})' if tem_casas else ''}: o que pede para ser construído de novo. "
           f"Regente do Nodo Sul: {N[rs]} em {SIG[_sig(L[rs])]}.")
    if conj_ns:
        txt += " Planetas no Nodo Sul (heranças marcadas): " + ", ".join(N[x] for x in conj_ns) + "."
    if conj_nn:
        txt += " Planetas no Nodo Norte: " + ", ".join(N[x] for x in conj_nn) + "."
    out.append(("Nodos lunares (eixo da linhagem)", txt, None))
    for x in conj_ns:
        tes.append(_t("Nodos", 2, _casa(mapa, ns), x, -1, 1.4, f"{N[x]} no Nodo Sul"))
    for x in conj_nn:
        tes.append(_t("Nodos", 2, _casa(mapa, nn), x, 1, 1.2, f"{N[x]} no Nodo Norte"))
    tes.append(_t("Nodos", 2, _casa(mapa, ns), rs, 0, 0.7, "regente do Nodo Sul"))
    # planetas geracionais tocando pontos pessoais
    pessoais = [x for x in ("sol", "lua", "asc", "mc", "ic") if x in L]
    linhas = []
    for g in ("sat", "ura", "net", "plu"):
        for x in pessoais:
            d = _dist(L[g], L[x])
            for ang, nome, orb in ((0, "☌", 7), (90, "□", 6), (180, "☍", 7), (120, "△", 5)):
                if abs(d - ang) <= orb:
                    linhas.append([N[g], nome, N[x], f"{abs(d - ang):.1f}°"])
                    tes.append(_t("Lentos sobre pontos pessoais", 2, _casa(mapa, L[x]), g, 1 if ang == 120 else -1, 1.3, f"{N[g]} {nome} {N[x]}"))
    out.append(("Saturno, Urano, Netuno e Plutão sobre Sol, Lua e ângulos (mandatos da geração e da família)",
                "Quando um planeta lento toca um ponto pessoal, a tradição transgeracional lê um tema da linhagem que a pessoa carrega.",
                _tabela(["Lento", "Aspecto", "Ponto pessoal", "Orbe"], linhas) if linhas else None))
    # mãe e pai simbólicos
    pts_l, tit_l = dignidade("lua", L["lua"], dia if dia is not None else True)
    pts_s, tit_s = dignidade("sat", L["sat"], dia if dia is not None else True)
    out.append(("Mãe e pai simbólicos", f"Lua (mãe, nutrição): {SIG[_sig(L['lua'])]}, {', '.join(tit_l)} ({pts_l:+d}). "
                f"Sol e Saturno (pai, autoridade): Sol em {SIG[_sig(L['sol'])]}, Saturno em {SIG[_sig(L['sat'])]} ({', '.join(tit_s)}, {pts_s:+d}).", None))
    # índice ancestral (mesma conta do módulo ancestral, que já existia)
    if tem_casas:
        try:
            anc = ANC.calcular(mapa["jd_ut"], float(mapa["pessoa"]["lat"]), float(mapa["pessoa"]["lon"]), (mapa.get("sistema_casas") or "placidus").lower())
            out.append(("Índice ancestral (conta do módulo ancestral)", f"Planetas nas casas IV/VIII/XII: {anc['ocupacao_triada']} · casa dominante: {anc['casa_ancestral_dominante']} · "
                        f"ativação do eixo IV–X pelos lentos: {anc['ativacao_eixo_iv_x']:.2f} · ativação do Nodo Sul: {anc['ativacao_nodo_sul']:.2f} · "
                        f"assinatura {anc['assinatura_ancestral']}.", None))
        except Exception:
            pass
    # repetições na família
    fam = ctx.get("familia") or []
    if fam:
        rep, tes_rep = repeticoes_familia(mapa, fam)
        out.append(("Repetições entre os mapas da família", rep["resumo"], _tabela(["Com quem", "O que se repete", "Detalhe"], rep["linhas"])))
        tes += tes_rep
    else:
        out.append(("Repetições entre os mapas da família", "Marque abaixo as pessoas da família já calculadas no programa (pai, mãe, avós, irmãos, filhos) para ver "
                    "os signos, graus e aspectos que se repetem de uma geração para outra.", None))
    return out, tes


CHAVE_FAM = ("sol", "lua", "asc", "mc", "nod")          # Fundo do Céu fica de fora: é sempre o oposto do Meio do Céu (contaria duas vezes)
LINHA_FEM, LINHA_MASC = {"lua", "ven"}, {"sol", "mar", "sat"}


def _linhagem(*ids):
    s = set(ids)
    if s & LINHA_FEM and not s & LINHA_MASC:
        return " · linha feminina"
    if s & LINHA_MASC and not s & LINHA_FEM:
        return " · linha masculina"
    return ""


def repeticoes_familia(mapa, familia):
    """Critérios R1–R10 da astrogenealogia (pesquisa de 07/12: curso transgeracional de Claudia Azicri, método Naya, Kerykeion, Schützenberger):
    R1 mesmo signo em ponto-chave · R2 mesmo grau (Naya) · R3 contato exato entre mapas · R4 eixo repetido · R5 aspecto herdado ·
    R6 mesmo planeta na mesma casa · R7 mesmo elemento dominante ou ausente · R8 rótulo de linhagem (Lua/Vênus feminina; Sol/Marte/Saturno masculina) ·
    R9 o céu do nascimento de um sobre o mapa do outro (Saturno e nodos) · R10 datas repetidas (mesmo dia e mês, ±3 dias).
    Planetas de geração (Urano, Netuno, Plutão) no mesmo signo NÃO contam: todo mundo da mesma época tem."""
    L = _lon(mapa)
    if "asc" in L:
        L["rasc"] = L[regente(_sig(L["asc"]))]
    linhas, tes, total, crit = [], [], 0, {}
    pares_meus = {frozenset((a["a"], a["b"])): a["tipo"] for a in mapa["aspectos"]}
    nome_pt = dict(N, rasc="regente do Ascendente")

    def add(quem, r, oque, det, casa=None, pl=None, sinal=0, peso=1.0):
        nonlocal total
        linhas.append([quem, f"{r} · {oque}", det]); total += 1
        crit[r] = crit.get(r, 0) + 1
        tes.append(_t("Repetição familiar " + r, 2, casa, pl, sinal, peso, f"{oque}"))
    dn = _data_nasc(mapa)
    for outro in familia:
        nome = outro["pessoa"].get("nome") or "?"
        rel = outro.get("_parentesco") or ""
        quem = f"{nome}{f' ({rel})' if rel else ''}"
        L2 = _lon(outro)
        if "asc" in L2:
            L2["rasc"] = L2[regente(_sig(L2["asc"]))]
        chaves = [k for k in CHAVE_FAM + ("rasc",) if k in L and k in L2]
        for x in chaves:                                                         # R1
            if _sig(L[x]) == _sig(L2[x]):
                add(quem, "R1", f"{nome_pt[x]} no mesmo signo{_linhagem(x)}", SIG[_sig(L[x])], _casa(mapa, L[x]), x if x in SETE else None, 0, 1.2)
        ks1 = [k for k in CHAVE_FAM + ("rasc",) if k in L]
        ks2 = [k for k in CHAVE_FAM + ("rasc",) if k in L2]
        for a in ks1:                                                            # R2 (Naya): mesmo grau, inclusive entre pontos diferentes
            for b in ks2:
                ga, gb = L[a] % 30, L2[b] % 30
                if abs(ga - gb) <= 1.0 and not (a == b and _sig(L[a]) == _sig(L2[b])):
                    add(quem, "R2", f"seu {nome_pt[a]} e {nome_pt[b]} de {nome} no mesmo grau{_linhagem(a, b)}", f"{int(ga)}° × {int(gb)}°",
                        _casa(mapa, L[a]), a if a in SETE else None, 0, 0.8)
        for a in L:                                                              # R3: contato exato (conjunção ou oposição)
            for b in L2:
                if "lil" in (a, b) or a == "rasc" or b == "rasc" or a == "ic" or b == "ic":
                    continue
                d = _dist(L[a], L2[b])
                if (a == b and a in ("ura", "net", "plu", "nod", "nos")) or (a in ("ura", "net", "plu") and b in ("ura", "net", "plu")):
                    continue                          # planeta de geração com planeta de geração: todo mundo da época tem
                if d <= 2 or abs(d - 180) <= 2:
                    tipo = "☌" if d <= 2 else "☍"
                    pl = a if a in N and a not in ("asc", "mc", "nos") else None
                    add(quem, "R3", f"seu {nome_pt[a]} {tipo} {nome_pt[b]} de {nome}{_linhagem(a, b)}", f"{_grau(L[a])} × {_grau(L2[b])}",
                        _casa(mapa, L[a]), pl, -1 if b in ("sat", "plu") else 0, 1.0)
        for nome_eixo, a, b in (("Ascendente–Descendente", "asc", None), ("Fundo do Céu–Meio do Céu", "mc", None), ("nodos", "nod", None)):   # R4
            if a in L and a in L2 and {_sig(L[a]), (_sig(L[a]) + 6) % 12} == {_sig(L2[a]), (_sig(L2[a]) + 6) % 12}:
                s1, s2 = _sig(L[a]), (_sig(L[a]) + 6) % 12
                if a == "nod" and _sig(L[a]) == _sig(L2[a]):
                    continue                                  # mesmo eixo nodal no mesmo sentido já é quase certo entre irmãos de idade próxima; conta só invertido
                add(quem, "R4", f"eixo {nome_eixo} repetido", f"{SIG[s1]}–{SIG[s2]}", 4 if a == "mc" else (1 if a == "asc" else _casa(mapa, L[a])),
                    "nod" if a == "nod" else None, 0, 1.1)
        for par, tipo in {frozenset((a["a"], a["b"])): a["tipo"] for a in outro["aspectos"]}.items():   # R5
            if pares_meus.get(par) == tipo and not par <= {"ura", "net", "plu", "nod", "lil"}:
                a, b = sorted(par)
                pl = next((x for x in (a, b) if x in SETE), None)
                add(quem, "R5", f"aspecto herdado{_linhagem(a, b)}", f"{N[a]} {D.GLIFO_ASP[tipo]} {N[b]}", _casa(mapa, L[pl]) if pl else None, pl,
                    1 if tipo in ("trig", "sext") else (-1 if tipo in ("quad", "opos") else 0), 1.0)
        if mapa.get("cuspides") and outro.get("cuspides"):                       # R6
            for p in mapa["pontos"]:
                q = next((x for x in outro["pontos"] if x["id"] == p["id"]), None)
                if p["id"] not in ("asc", "mc", "lil") and q and p.get("casa") and p.get("casa") == q.get("casa"):
                    add(quem, "R6", f"{p['nome']} na mesma casa{_linhagem(p['id'])}", f"casa {p['casa']} ({CASA_TEMA[p['casa']]})", p["casa"],
                        p["id"] if p["id"] in SETE else None, 0, 0.9)
        e1, e2 = mapa["elementos"], outro["elementos"]                          # R7
        if max(e1, key=e1.get) == max(e2, key=e2.get):
            add(quem, "R7", "mesmo elemento dominante", max(e1, key=e1.get))
        if min(e1, key=e1.get) == min(e2, key=e2.get):
            add(quem, "R7", "mesmo elemento em falta", min(e1, key=e1.get))
        d2 = _data_nasc(outro)                                                   # R9: céu do nascimento do mais novo sobre o mapa do mais velho
        velho, novo_, Lv = (outro, mapa, L2) if d2 < dn else (mapa, outro, L)
        Ln = _lon(novo_)
        idade_v = (max(dn, d2) - min(dn, d2)).days / 365.25
        if _dist(Ln["sat"], Lv["sat"]) <= 6:
            add(quem, "R9", "nasceu no retorno de Saturno do mais velho", f"diferença de {idade_v:.1f} anos", _casa(mapa, L["sat"]), "sat", -1, 1.2)
        elif abs(_dist(Ln["sat"], Lv["sat"]) - 180) <= 6:
            add(quem, "R9", "nasceu na oposição de Saturno do mais velho", f"diferença de {idade_v:.1f} anos", _casa(mapa, L["sat"]), "sat", -1, 1.0)
        if _dist(Ln["nod"], Lv["nod"]) <= 6 and idade_v > 5:
            add(quem, "R9", "nasceu no retorno dos nodos do mais velho", f"diferença de {idade_v:.1f} anos", _casa(mapa, L["nod"]), "nod", 0, 1.1)
        elif _dist(Ln["nod"], Lv["nos"]) <= 6:
            add(quem, "R9", "nasceu com os nodos invertidos em relação ao mais velho", f"diferença de {idade_v:.1f} anos", _casa(mapa, L["nod"]), "nod", 0, 1.1)
        for s in ("sol", "lua", "asc", "mc"):
            if s in Lv and _dist(Ln["sat"], Lv[s]) <= 3:
                add(quem, "R9", f"Saturno do nascimento do mais novo sobre o {N[s]} do mais velho", _grau(Ln["sat"]), None, "sat", -1, 1.0)
        for ano in (dn.year - 1, dn.year, dn.year + 1):                          # R10
            try:
                alvo = datetime.date(ano, d2.month, d2.day)
            except ValueError:
                continue
            if abs((alvo - dn).days) <= 3:
                add(quem, "R10", "aniversários na mesma época do ano (síndrome do aniversário)", f"{dn:%d/%m} e {d2:%d/%m}")
                break
    resumo = (f"{total} repetições com {len(familia)} pessoa(s): " + ", ".join(f"{k} {v}" for k, v in sorted(crit.items())) +
              ". Repetição não é destino: a astrogenealogia usa isso para enxergar temas que passam de geração em geração e escolher o que continuar.") if total else \
        "Nenhuma repetição forte (signos, graus, contatos exatos, eixos, aspectos, casas, elementos, ciclos ou datas) com as pessoas marcadas."
    return {"linhas": linhas[:80], "resumo": resumo, "total": total, "criterios": crit}, tes


# ================================================================== 3 · RELACIONAMENTOS E GRUPOS
def davison(mA, mB):
    jd = (mA["jd_ut"] + mB["jd_ut"]) / 2
    lat = (float(mA["pessoa"]["lat"]) + float(mB["pessoa"]["lat"])) / 2
    lo1, lo2 = float(mA["pessoa"]["lon"]), float(mB["pessoa"]["lon"])
    lon = lo1 + ((lo2 - lo1 + 180) % 360 - 180) / 2
    return _mapa_jd(jd, lat, lon), jd, lat, lon


def area3(mapa, ctx):
    out, tes = [], []
    outros = ctx.get("familia") or []
    if not outros:
        out.append(("Davison e mapa do grupo", "Marque uma ou mais pessoas na lista (a mesma da família) para ver o mapa Davison do par e o retrato do grupo. "
                    "A sinastria e o composto completos estão em \"Mapa pronto\" → nós dois.", None))
        return out, tes
    b = outros[0]
    if mapa.get("hora_conhecida") and b.get("hora_conhecida"):
        dv, jd, lat, lon = davison(mapa, b)
        Ld = _lon(dv)
        ascs = _sig(Ld["asc"])
        sol = next(p for p in dv["pontos"] if p["id"] == "sol")
        out.append((f"Mapa Davison com {b['pessoa'].get('nome')}", f"Um mapa real no tempo e no lugar do meio entre os dois nascimentos ({_dt(jd)}, "
                    f"lat {lat:.2f}, lon {lon:.2f}). Ascendente da relação em <b>{SIG[ascs]}</b>, Sol da relação em {sol['signo_nome']} na casa {sol['casa']} "
                    f"(o tema central do vínculo: {CASA_TEMA[sol['casa']]}).", None))
        tes.append(_t("Davison", 3, 7, "sol", 0, 1.0, f"Sol do vínculo na casa {sol['casa']}"))
        for a in dv["aspectos"]:
            if {"ven", "mar"} == {a["a"], a["b"]} or {"sol", "lua"} == {a["a"], a["b"]}:
                tes.append(_t("Davison", 3, 7, "ven", 1 if a["tipo"] in ("trig", "sext", "conj") else -1, 1.0, f"{N[a['a']]} {a['tipo']} {N[a['b']]} no Davison"))
    # grupo
    todos = [mapa] + outros
    el = {k: 0.0 for k in ("fogo", "terra", "ar", "água")}
    for m in todos:
        for k, v in m["elementos"].items():
            el[k] += v
    tot = sum(el.values()) or 1
    comum = {}
    for m in todos:
        for x in ("sol", "lua", "asc"):
            p = next((q for q in m["pontos"] if q["id"] == x), None)
            if p:
                comum.setdefault((x, p["signo"]), []).append(m["pessoa"].get("nome"))
    rep = [f"{N[x]} em {SIG[s]}: {', '.join(html.escape(str(n)) for n in ns)}" for (x, s), ns in comum.items() if len(ns) >= 2]
    falta = min(el, key=el.get)
    out.append((f"Mapa do grupo ({len(todos)} pessoas)", "Elementos do grupo somados: " + ", ".join(f"{k} {100 * v / tot:.0f}%" for k, v in el.items()) +
                f". Elemento que falta ao grupo: <b>{falta}</b>." + (" Em comum: " + "; ".join(rep) + "." if rep else ""), None))
    return out, tes


# ================================================================== 4 · CÁRMICA E EVOLUTIVA
def area4(mapa, ctx):
    L, dia = _lon(mapa), ctx["dia"]
    out, tes = [], []
    plu = L["plu"]
    pol = _n360(plu + 180)
    cp = _casa(mapa, plu)
    txt = (f"Plutão em {SIG[_sig(plu)]}{f' na casa {cp}' if cp else ''}: onde a alma traz o desejo mais antigo e a maior intensidade. "
           f"Ponto de polaridade de Plutão em {SIG[_sig(pol)]}{f' (casa {_casa(mapa, pol)})' if cp else ''}: para onde ela cresce. ")
    ns = L["nos"]
    rs = regente(_sig(ns), moderno=True)
    txt += f"Nodo Sul em {SIG[_sig(ns)]}, regido por {N[rs]} em {SIG[_sig(L[rs])]}{f' casa {_casa(mapa, L[rs])}' if cp else ''}."
    d = _dist(plu, L["nod"])
    if d <= 8:
        txt += " Plutão sobre o Nodo Norte: o caminho de crescimento já está em andamento."
    elif _dist(plu, ns) <= 8:
        txt += " Plutão sobre o Nodo Sul: assunto antigo pedindo para ser revisto e concluído."
    elif abs(d - 90) <= 8:
        txt += " Plutão em quadratura aos nodos: tema \"pulado\" que pede atenção agora (leitura de Jeffrey Wolf Green)."
    out.append(("Astrologia evolutiva (Jeffrey Wolf Green): Plutão, ponto de polaridade e nodos", txt, None))
    tes.append(_t("Plutão e polaridade", 4, cp, "plu", 0, 1.3, "desejo profundo"))
    tes.append(_t("Plutão e polaridade", 4, _casa(mapa, pol), None, 1, 1.0, "polaridade de Plutão (crescimento)"))
    tes.append(_t("Nodos (evolutiva)", 4, _casa(mapa, L["nod"]), "nod", 1, 1.0, "Nodo Norte"))
    tes.append(_t("Nodos (evolutiva)", 4, _casa(mapa, ns), rs, 0, 0.8, "regente do Nodo Sul"))
    retro = [p for p in mapa["pontos"] if p.get("retro")]
    out.append(("Planetas retrógrados", ("Retrógrados: " + ", ".join(p["nome"] for p in retro) + ". Na leitura cármica, são funções vividas para dentro, revisitadas, "
                "que amadurecem com o tempo.") if retro else "Nenhum planeta retrógrado: as funções vão direto para fora.", None))
    for p in retro:
        if p["id"] in SETE:
            tes.append(_t("Retrógrados", 4, p.get("casa"), p["id"], 0, 0.6, f"{p['nome']} retrógrado"))
    if mapa.get("cuspides"):
        c12 = [p for p in mapa["pontos"] if p.get("casa") == 12 and p["id"] not in ("asc", "mc")]
        out.append(("Casa 12", ("Na casa 12: " + ", ".join(p["nome"] for p in c12) + " (força que trabalha nos bastidores, ligada ao retiro e ao espiritual).")
                    if c12 else "Casa 12 vazia: o regente dela mostra onde o tema espiritual aparece.", None))
        for p in c12:
            tes.append(_t("Casa 12", 4, 12, p["id"], 0, 1.0, f"{p['nome']} na casa 12"))
        esp = parte(mapa, "esp")
        out.append(("Parte do Espírito", f"A {_grau(esp)} ({SIG[_sig(esp)]}, casa {_casa(mapa, esp)}): o que a pessoa escolhe e faz por vontade própria — "
                    f"o regente {N[regente(_sig(esp))]} diz como.", None))
        tes.append(_t("Parte do Espírito", 4, _casa(mapa, esp), regente(_sig(esp)), 1, 0.9, "Parte do Espírito"))
    sat = L["sat"]
    out.append(("Saturno (a lição)", f"Saturno em {SIG[_sig(sat)]}{f' na casa {_casa(mapa, sat)}' if cp else ''}: a lição que pede tempo e constância. "
                f"Retornos de Saturno por volta dos 29, 58 e 87 anos.", None))
    tes.append(_t("Saturno (lição)", 4, _casa(mapa, sat), "sat", -1, 0.9, "lição de Saturno"))
    return out, tes


def parte(mapa, qual):
    L = _lon(mapa)
    dia = diurno(mapa)
    if "asc" not in L:
        return None
    a, s, l = L["asc"], L["sol"], L["lua"]
    fort = a + l - s if dia else a + s - l
    esp = a + s - l if dia else a + l - s
    return _n360(fort if qual == "fort" else esp)


# ================================================================== 5 · PREDITIVA E CICLOS
def profeccao(mapa, hoje):
    idade = _idade(mapa, hoje)
    asc = mapa["asc"]
    s = (asc + idade) % 12
    return {"idade": idade, "casa": idade % 12 + 1, "signo": s, "senhor": REGENTE[s]}


def firdaria(mapa, hoje):
    dia = diurno(mapa)
    seq = FIRDARIA_DIA if dia is not False else FIRDARIA_NOITE
    dn = _data_nasc(mapa)
    anos = (hoje - dn).days / 365.25 % 75
    ac = 0
    for pl, n in seq:
        if anos < ac + n:
            sub = None
            if pl in SETE:
                i0 = CALDEIA.index(pl)
                parte_ = (anos - ac) / (n / 7)
                sub = CALDEIA[(i0 + int(parte_)) % 7]
            ini = dn + datetime.timedelta(days=round((ac + (hoje - dn).days / 365.25 // 75 * 75) * 365.25))
            fim = dn + datetime.timedelta(days=round((ac + n + (hoje - dn).days / 365.25 // 75 * 75) * 365.25))
            return {"senhor": pl, "sub": sub, "ini": ini, "fim": fim, "anos": n, "seq": "diurna" if dia is not False else "noturna"}
        ac += n
    return None


def liberacao_zodiacal(lote_lon, dn, hoje):
    """Liberação zodiacal (Valente), níveis 1 e 2, com anos de 360 dias e meses de 30 dias; soltura do laço no nível 2."""
    dias = (hoje - dn).days
    s = _sig(lote_lon)
    ac = 0
    while True:
        dur = ANOS_MENORES[s] * 360
        if dias < ac + dur:
            break
        ac += dur
        s = (s + 1) % 12
    l1, l1_ini, l1_fim = s, ac, ac + ANOS_MENORES[s] * 360
    t = ac
    s2, passos = l1, 0
    while True:
        dur = ANOS_MENORES[s2] * 30
        if dias < t + dur:
            break
        t += dur
        passos += 1
        s2 = (s2 + 1) % 12
        if passos % 12 == 0 and s2 == l1:          # soltura do laço: pula para o oposto
            s2 = (l1 + 6) % 12
    d0 = lambda x: dn + datetime.timedelta(days=x)
    return {"l1": l1, "l1_ini": d0(l1_ini), "l1_fim": d0(l1_fim), "l2": s2, "l2_ini": d0(t), "l2_fim": d0(t + ANOS_MENORES[s2] * 30),
            "pico": (s2 - _sig(lote_lon)) % 12 in (0, 3, 6, 9)}


def proximo_retorno(mapa, corpo, depois_jd, passo=1.0, max_dias=40):
    alvo = _lon(mapa)[corpo]
    jd = depois_jd
    ant = ((L1(corpo, jd) - alvo + 180) % 360) - 180
    for _ in range(int(max_dias / passo)):
        jd2 = jd + passo
        v = ((L1(corpo, jd2) - alvo + 180) % 360) - 180
        if ant < 0 <= v:
            a, b = jd, jd2
            for _ in range(30):
                m = (a + b) / 2
                vm = ((L1(corpo, m) - alvo + 180) % 360) - 180
                if vm < 0:
                    a = m
                else:
                    b = m
            return (a + b) / 2
        jd, ant = jd2, v
    return None


def area5(mapa, ctx):
    L, hoje = _lon(mapa), ctx["hoje"]
    out, tes = [], []
    dn = _data_nasc(mapa)
    idade = _idade(mapa, hoje)
    senhores = ctx.setdefault("senhores", [])
    if mapa.get("asc") is not None:
        pr = profeccao(mapa, hoje)
        rg = pr["senhor"]
        prg = next(p for p in mapa["pontos"] if p["id"] == rg)
        out.append(("Profecção anual (técnica helenística)", f"Aos {idade} anos o ano está na casa <b>{pr['casa']}</b> ({SIG[pr['signo']]}): tema do ano = "
                    f"{CASA_TEMA[pr['casa']]}. <b>Senhor do ano: {N[rg]}</b> (no mapa em {prg['signo_nome']}, casa {prg['casa']}). Trânsitos sobre {N[rg]} "
                    f"pesam mais neste ano.", None))
        tes.append(_t("Profecção anual", 5, pr["casa"], rg, 0, 1.6, "senhor do ano"))
        senhores.append(("Profecção anual", rg, f"ano dos {idade} anos"))
    fd = firdaria(mapa, hoje)
    if fd:
        out.append(("Firdaria (persa)", f"Período de <b>{N[fd['senhor']]}</b> ({fd['anos']} anos, sequência {fd['seq']}), de {fd['ini']:%d/%m/%Y} a {fd['fim']:%d/%m/%Y}"
                    + (f"; subperíodo de <b>{N[fd['sub']]}</b>" if fd["sub"] else "") + "." + ("" if diurno(mapa) is not None else " Sem hora: usei a sequência diurna."), None))
        if fd["senhor"] in N:
            tes.append(_t("Firdaria", 5, _casa(mapa, L[fd["senhor"]]), fd["senhor"], 0, 1.4, "senhor da firdaria"))
            senhores.append(("Firdaria", fd["senhor"], "período maior"))
        if fd["sub"]:
            senhores.append(("Firdaria (sub)", fd["sub"], "subperíodo"))
    if mapa.get("asc") is not None:
        for nome, q, tema in (("Espírito", "esp", "carreira e ações"), ("Fortuna", "fort", "corpo, saúde e circunstâncias")):
            lt = parte(mapa, q)
            zr = liberacao_zodiacal(lt, dn, hoje)
            r1, r2 = REGENTE[zr["l1"]], REGENTE[zr["l2"]]
            out.append((f"Liberação zodiacal a partir da Parte {"do" if nome == "Espírito" else "da"} {nome} ({tema})", f"Nível 1: {SIG[zr['l1']]} (regente {N[r1]}) de {zr['l1_ini']:%m/%Y} a {zr['l1_fim']:%m/%Y}. "
                        f"Nível 2: <b>{SIG[zr['l2']]}</b> (regente {N[r2]}) de {zr['l2_ini']:%d/%m/%Y} a {zr['l2_fim']:%d/%m/%Y}"
                        + (" — <b>período de pico</b> (signo angular ao lote)." if zr["pico"] else "."), None))
            tes.append(_t(f"Liberação zodiacal ({nome})", 5, _casa(mapa, zr["l2"] * 30 + 15), r2, 1 if zr["pico"] else 0, 1.2, f"nível 2 em {SIG[zr['l2']]}"))
            senhores.append((f"Liberação zodiacal ({nome})", r2, f"nível 2 até {zr['l2_fim']:%m/%Y}"))
    # ciclos
    marcos = [(29.5, "1º retorno de Saturno"), (14.7, "1ª oposição de Saturno"), (42, "oposição de Urano"), (37.2, "2º retorno dos nodos"),
              (18.6, "1º retorno dos nodos"), (41, "quadratura de Netuno"), (59, "2º retorno de Saturno"), (55.8, "3º retorno dos nodos"),
              (84, "retorno de Urano"), (36, "3º retorno de Júpiter"), (48, "4º retorno de Júpiter"), (60, "5º retorno de Júpiter")]
    ida = (hoje - dn).days / 365.25
    prox = sorted([(a, n) for a, n in marcos if a >= ida - 1])[:4]
    out.append(("Ciclos de vida (Saturno, Júpiter, nodos, Urano, Netuno)", "Próximos marcos: " + "; ".join(f"{n} por volta dos {a:g} anos ({(dn + datetime.timedelta(days=round(a * 365.25))):%m/%Y})"
                for a, n in prox) + ".", None))
    for a, n in prox:
        if abs(a - ida) <= 1.2:
            pl = "sat" if "Saturno" in n else ("ura" if "Urano" in n else ("nod" if "nodos" in n else ("net" if "Netuno" in n else "jup")))
            tes.append(_t("Ciclos de vida", 5, _casa(mapa, L[pl]) if pl in L else None, pl, -1 if pl in ("sat", "ura", "net") else 1, 1.3, n + " agora"))
    jd_hoje = E.jd_de(hoje.year, hoje.month, hoje.day, 12)
    rl = proximo_retorno(mapa, "lua", jd_hoje, 0.5, 30)
    if rl:
        out.append(("Retorno lunar", f"Próximo retorno da Lua ao lugar do nascimento: {_dt(rl)} (hora de Brasília). Abre o mês emocional seguinte.", None))
    # dasha védico (já calculado no módulo oriental)
    try:
        from . import oriente as OR
        ved = OR.vedico(mapa)
        md, ad = OR.dasha_em(ved, datetime.datetime(hoje.year, hoje.month, hoje.day, 12))
        if md:
            mp = {"Sol": "sol", "Lua": "lua", "Marte": "mar", "Mercúrio": "mer", "Júpiter": "jup", "Vênus": "ven", "Saturno": "sat", "Rahu": "nod", "Ketu": "nos"}
            senhores.append(("Dasha védico (Vimshottari)", mp.get(md["senhor"]), f"mahadasha até {md['fim']:%m/%Y}"))
            if ad:
                senhores.append(("Dasha védico (antardasha)", mp.get(ad["senhor"]), f"até {ad['fim']:%m/%Y}"))
    except Exception:
        pass
    return out, tes


# ================================================================== 6 · GEOGRÁFICA
RUMOS = ["Norte", "Norte-nordeste", "Nordeste", "Leste-nordeste", "Leste", "Leste-sudeste", "Sudeste", "Sul-sudeste", "Sul", "Sul-sudoeste",
         "Sudoeste", "Oeste-sudoeste", "Oeste", "Oeste-noroeste", "Noroeste", "Norte-noroeste"]


def espaco_local(mapa):
    jd = mapa["jd_ut"]
    lat = math.radians(float(mapa["pessoa"]["lat"]))
    lst = E.tempo_sideral(jd, float(mapa["pessoa"]["lon"]))
    out = []
    for c in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu"):
        ra, dec = E.equatorial(c, jd)
        H = math.radians((lst - ra) % 360)
        d = math.radians(dec)
        az = math.degrees(math.atan2(math.sin(H), math.cos(H) * math.sin(lat) - math.tan(d) * math.cos(lat))) + 180
        alt = math.degrees(math.asin(math.sin(lat) * math.sin(d) + math.cos(lat) * math.cos(d) * math.cos(H)))
        out.append((c, az % 360, alt))
    return out


def area6(mapa, ctx):
    out, tes = [], []
    if not mapa.get("hora_conhecida"):
        return [("Espaço local e relocação", "Precisam da hora de nascimento.", None)], tes
    el = espaco_local(mapa)
    linhas = [[N[c], f"{az:.0f}°", RUMOS[int(((az + 11.25) % 360) // 22.5)], f"{alt:+.0f}°", "acima do horizonte" if alt > 0 else "abaixo"] for c, az, alt in el]
    out.append(("Espaço local (Michael Erlewine): a direção de cada planeta a partir de onde você nasceu",
                "Seguir a direção de um planeta (morar, viajar, arrumar a casa naquele lado) é, na tradição, ativar o tema dele.",
                _tabela(["Planeta", "Azimute", "Direção", "Altura", ""], linhas)))
    alvo = ctx.get("relocar")
    if alvo:
        jd = mapa["jd_ut"]
        rm = _mapa_jd(jd, alvo["lat"], alvo["lon"], (mapa.get("sistema_casas") or "placidus").lower())
        mud = []
        for p in rm["pontos"]:
            if p["id"] in ("asc", "mc"):
                continue
            ant = next(q for q in mapa["pontos"] if q["id"] == p["id"])
            if ant.get("casa") != p.get("casa"):
                mud.append([p["nome"], str(ant.get("casa")), str(p.get("casa"))])
        ascr = next(p for p in rm["pontos"] if p["id"] == "asc")
        mcr = next(p for p in rm["pontos"] if p["id"] == "mc")
        out.append((f"Mapa relocado para {alvo['nome']}", f"Morando em {alvo['nome']}, o Ascendente vira {ascr['signo_nome']} e o Meio do Céu {mcr['signo_nome']}. "
                    "Os planetas são os mesmos; mudam as casas (as áreas da vida onde eles agem).", _tabela(["Planeta", "Casa no nascimento", f"Casa em {alvo['nome']}"], mud)))
        for p in rm["pontos"]:
            if p["id"] in ("jup", "ven") and p.get("casa") in (1, 10, 7, 4):
                tes.append(_t("Relocação", 6, p["casa"], p["id"], 1, 1.0, f"{p['nome']} angular em {alvo['nome']}"))
    else:
        out.append(("Mapa relocado", "Escolha uma cidade no campo abaixo para ver o mapa relocado. As linhas no mapa-múndi estão na aba Lugares.", None))
    return out, tes


# ================================================================== 7 · VOCACIONAL
def sizigia_prenatal(mapa):
    jd = mapa["jd_ut"]
    el = lambda j: (L1("lua", j) - L1("sol", j)) % 360
    e0 = el(jd)
    fase = 0 if e0 < 180 else 180
    alvo = fase
    a = jd - ((e0 - alvo) % 360) / 12.19 - 1.5
    b = jd
    f = lambda j: ((el(j) - alvo + 180) % 360) - 180
    for _ in range(40):
        m = (a + b) / 2
        if f(m) < 0:
            a = m
        else:
            b = m
    jd_s = (a + b) / 2
    lon = L1("lua", jd_s)
    return {"tipo": "lua nova" if fase == 0 else "lua cheia", "lon": lon, "jd": jd_s}


def area7(mapa, ctx):
    L, dia = _lon(mapa), ctx["dia"]
    out, tes = [], []
    if mapa.get("cuspides"):
        mc = L["mc"]
        rmc = regente(_sig(mc))
        p = next(q for q in mapa["pontos"] if q["id"] == rmc)
        pts, tit = dignidade(rmc, p["lon"], dia)
        out.append(("Meio do Céu e seu regente", f"Meio do Céu em <b>{SIG[_sig(mc)]}</b> (a imagem pública e a vocação). Regente {N[rmc]} em {p['signo_nome']}, casa {p['casa']} "
                    f"({', '.join(tit)}): a carreira se realiza pelo tema da casa {p['casa']} — {CASA_TEMA[p['casa']]}.", None))
        tes.append(_t("Regente do Meio do Céu", 7, p["casa"], rmc, 1 if pts > 0 else (-1 if pts < -4 else 0), 1.5, "regente do MC"))
        linhas = []
        for h in (2, 6, 10):
            cus = mapa["cuspides"][h - 1]
            rg = regente(_sig(cus))
            ocup = [q["nome"] for q in mapa["pontos"] if q.get("casa") == h and q["id"] not in ("asc", "mc")]
            linhas.append([f"Casa {h}", SIG[_sig(cus)], ", ".join(ocup) or "vazia", f"{N[rg]} na casa {_casa(mapa, L[rg])}"])
            tes.append(_t("Casas do trabalho (2, 6, 10)", 7, _casa(mapa, L[rg]), rg, 0, 0.8, f"regente da casa {h}"))
        out.append(("Casas do trabalho: 2 (ganho), 6 (rotina), 10 (carreira)", "", _tabela(["Casa", "Signo", "Planetas", "Regente"], linhas)))
        fo = parte(mapa, "fort")
        out.append(("Parte da Fortuna", f"A {_grau(fo)} ({SIG[_sig(fo)]}), casa {_casa(mapa, fo)}: onde a sorte material e o bem-estar fluem; regente {N[regente(_sig(fo))]}.", None))
        tes.append(_t("Parte da Fortuna", 7, _casa(mapa, fo), regente(_sig(fo)), 1, 1.0, "Parte da Fortuna"))
        # almuten figuris (simplificado: dignidades nos 5 pontos hilégicos + regente do dia)
        sz = sizigia_prenatal(mapa)
        soma = {}
        for lon in (L["sol"], L["lua"], L["asc"], fo, sz["lon"]):
            for pl, v in regentes_do_grau(lon, dia).items():
                soma[pl] = soma.get(pl, 0) + v
        dn = _data_nasc(mapa)
        rd = DIA_SEMANA[dn.weekday()]
        soma[rd] = soma.get(rd, 0) + 7
        alm = max(soma, key=soma.get)
        out.append(("Almuten do mapa (Ibn Ezra, simplificado)", f"Somando as dignidades sobre Sol, Lua, Ascendente, Fortuna e a {sz['tipo']} antes do nascimento, "
                    f"mais o regente do dia ({N[rd]}): o planeta com mais força no mapa todo é <b>{N[alm]}</b> ({soma[alm]} pontos).",
                    _tabela(["Planeta", "Pontos"], [[N[k], str(v)] for k, v in sorted(soma.items(), key=lambda x: -x[1])])))
        tes.append(_t("Almuten", 7, _casa(mapa, L[alm]), alm, 1, 1.4, "almuten do mapa"))
    else:
        out.append(("Meio do Céu, casas e partes", "Precisam da hora de nascimento.", None))
    # planeta oriental (nasce antes do Sol)
    sol = L["sol"]
    orient = [(pl, (sol - L[pl]) % 360) for pl in ("mer", "ven", "mar", "jup", "sat") if 0 < (sol - L[pl]) % 360 < 180]
    if orient:
        po = min(orient, key=lambda x: x[1])[0]
        out.append(("Planeta oriental (nasce antes do Sol)", f"<b>{N[po]}</b>: na tradição vocacional, o planeta que se levanta antes do Sol indica o tipo de atividade "
                    f"({PLANETA_TEMA[po]}).", None))
        tes.append(_t("Planeta oriental", 7, _casa(mapa, L[po]), po, 0, 1.0, "planeta oriental"))
    return out, tes


# ================================================================== 8 · EVENTOS E DECISÕES (horária)
def area8(mapa, ctx):
    out, tes = [], []
    lat, lon = float(mapa["pessoa"]["lat"]), float(mapa["pessoa"]["lon"])
    jd = ctx.get("jd_agora") or (2440587.5 + time.time() / 86400.0)
    hm = _mapa_jd(jd, lat, lon)
    Lh = _lon(hm)
    asc = Lh["asc"]
    g = asc % 30
    cond = []
    if g < 3:
        cond.append("Ascendente nos primeiros 3° do signo: cedo demais, a questão ainda está se formando.")
    if g > 27:
        cond.append("Ascendente nos últimos 3° do signo: tarde demais, a questão já está decidida ou mudou.")
    lua = Lh["lua"]
    if 195 <= lua <= 225:
        cond.append("Lua na Via Combusta (15° de Libra a 15° de Escorpião): momento instável.")
    try:
        vc = E.lua_fora_de_curso(jd)
        if vc and vc.get("fora"):
            cond.append("Lua fora de curso: \"nada vai acontecer\" com o assunto, ou acontece diferente do esperado.")
    except Exception:
        pass
    sat = next(p for p in hm["pontos"] if p["id"] == "sat")
    if sat.get("casa") in (1, 7):
        cond.append(f"Saturno na casa {sat['casa']}: o julgamento pode sair travado ou com erro.")
    rg = regente(_sig(asc))
    prg = next(p for p in hm["pontos"] if p["id"] == rg)
    quando = _dt(jd)
    out.append((f"Mapa do momento (horária) — {quando}, no seu lugar", f"Ascendente {SIG[_sig(asc)]} {int(g)}°; significador de quem pergunta: <b>{N[rg]}</b> em "
                f"{prg['signo_nome']} (casa {prg['casa']}); Lua em {SIG[_sig(lua)]}, casa {_casa(hm, lua)}. "
                + ("<br>Condições antes de julgar: " + " ".join(cond) if cond else "<br>Nenhuma condição que impeça o julgamento: dá para ler o mapa do momento."), None))
    tes.append(_t("Horária agora", 8, prg["casa"], rg, -1 if cond else 1, 0.8, "significador do momento"))
    out.append(("Escolher a melhor data (eletiva)", "A busca da melhor data e hora está em \"Perguntar ao céu\" (modo simples) ou \"Dia e hora\" (profissional).", None))
    return out, tes


# ================================================================== 9 · HARMÔNICA E GEOMÉTRICA
MENORES = {"semissextil": 30, "semiquadratura": 45, "quintil": 72, "sesquiquadratura": 135, "biquintil": 144, "septil": 360 / 7, "novil": 40}


def area9(mapa, ctx):
    L = _lon(mapa)
    out, tes = [], []
    pts = [x for x in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu", "asc", "mc") if x in L]
    # harmônicos
    for h, sent in ((5, "talento, estilo e o que a pessoa constrói"), (7, "inspiração, o que encanta e chama"), (9, "alegria, realização e casamento interior")):
        conj = []
        for i, a in enumerate(pts):
            for b in pts[i + 1:]:
                if _dist(L[a] * h, L[b] * h) <= 8:
                    conj.append((a, b))
        out.append((f"Harmônico {h} (John Addey): {sent}", ("Pares que se juntam no mapa harmônico: " + ", ".join(f"{N[a]}–{N[b]}" for a, b in conj) + ".") if conj else
                    "Nenhum par forte neste harmônico.", None))
        for a, b in conj:
            if a not in ("asc", "mc"):
                tes.append(_t(f"Harmônico {h}", 9, _casa(mapa, L[a]), a, 1, 0.5, f"H{h} {N[a]}–{N[b]}"))
    # pontos médios no disco de 90°
    md = []
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            meio = D._meio(L[a], L[b]) if hasattr(D, "_meio") else _n360((L[a] + L[b]) / 2)
            for c in pts:
                if c in (a, b):
                    continue
                if _dist((L[c] % 90) * 4, (meio % 90) * 4) <= 6:        # orbe de 1,5° no disco de 90°
                    md.append([N[c], f"{N[a]}/{N[b]}", f"{_dist((L[c] % 90) * 4, (meio % 90) * 4) / 4:.2f}°"])
                    if c not in ("asc", "mc"):
                        tes.append(_t("Pontos médios (Ebertin)", 9, _casa(mapa, L[c]), c, 0, 0.35, f"{N[c]} = {N[a]}/{N[b]}"))
    out.append(("Pontos médios no disco de 90° (Ebertin, escola Uraniana)", "Um planeta sobre o ponto médio de dois outros junta os três temas (orbe 1,5°).",
                _tabela(["Planeta", "no meio de", "Orbe"], md[:40]) if md else None))
    # antiscia
    an = []
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            if _dist(_n360(180 - L[a]), L[b]) <= 1.5:
                an.append([N[a], N[b], "antiscia (espelho no eixo Câncer–Capricórnio)"])
                tes.append(_t("Antiscia", 9, _casa(mapa, L[b]), b if b not in ("asc", "mc") else None, 0, 0.5, f"antiscia {N[a]}–{N[b]}"))
            if _dist(_n360(360 - L[a]), L[b]) <= 1.5:
                an.append([N[a], N[b], "contra-antiscia (eixo Áries–Libra)"])
    out.append(("Antiscia e contra-antiscia", "Ligações escondidas: dois pontos que são o reflexo um do outro.", _tabela(["Ponto", "Ponto", "Tipo"], an) if an else None))
    # aspectos menores
    mn = []
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            d = _dist(L[a], L[b])
            for nome, ang in MENORES.items():
                if abs(d - ang) <= 1.5:
                    mn.append([N[a], nome, N[b], f"{abs(d - ang):.1f}°"])
    out.append(("Aspectos menores", "Semissextil, semiquadratura, quintil, sesquiquadratura, biquintil, septil e novil (orbe 1,5°).",
                _tabela(["Ponto", "Aspecto", "Ponto", "Orbe"], mn) if mn else None))
    # figuras
    fig = figuras(mapa)
    out.append(("Figuras do mapa", "; ".join(f"<b>{n}</b>: {d}" for n, d, _ in fig) + "." if fig else "Nenhuma figura maior (T-quadrado, grande trígono, grande cruz, yod, pipa, retângulo místico).", None))
    for n, d, pls in fig:
        for pl in pls:
            tes.append(_t("Figuras geométricas", 9, _casa(mapa, L[pl]), pl, 1 if n in ("Grande trígono", "Pipa", "Retângulo místico") else -1, 0.8, n))
    return out, tes


def figuras(mapa):
    P = [p["id"] for p in mapa["pontos"] if p["id"] in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu", "asc", "mc")]
    A = {frozenset((a["a"], a["b"])): a["tipo"] for a in mapa["aspectos"] if a["a"] in P and a["b"] in P}
    q = lambda a, b: A.get(frozenset((a, b)))
    res = []
    trig = [(a, b, c) for i, a in enumerate(P) for j, b in enumerate(P[i + 1:], i + 1) for c in P[j + 1:] if q(a, b) == q(b, c) == q(a, c) == "trig"]
    for t in trig:
        res.append(("Grande trígono", ", ".join(N[x] for x in t), list(t)))
        for d in P:
            if d in t:
                continue
            for x in t:
                outros = [y for y in t if y != x]
                if q(d, x) == "opos" and all(q(d, y) == "sext" for y in outros):
                    res.append(("Pipa", f"grande trígono com {N[d]} na ponta, oposto a {N[x]}", list(t) + [d]))
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            if q(a, b) != "opos":
                continue
            for c in P:
                if c in (a, b) or q(a, c) != "quad" or q(b, c) != "quad":
                    continue
                cruz = [d for d in P if d not in (a, b, c) and q(c, d) == "opos" and q(a, d) == "quad" and q(b, d) == "quad"]
                if cruz:
                    if c < cruz[0]:
                        res.append(("Grande cruz", f"{N[a]}, {N[b]}, {N[c]}, {N[cruz[0]]}", [a, b, c, cruz[0]]))
                else:
                    res.append(("T-quadrado", f"{N[a]} ☍ {N[b]}, ápice {N[c]}", [a, b, c]))
            for c in P:
                for d in P:
                    if len({a, b, c, d}) == 4 and c < d and q(c, d) == "opos" and q(a, c) == "trig" and q(b, d) == "trig" and q(a, d) == "sext" and q(b, c) == "sext" and a < c:
                        res.append(("Retângulo místico", f"{N[a]}, {N[c]}, {N[b]}, {N[d]}", [a, b, c, d]))
    for a in P:
        for i, b in enumerate(P):
            for c in P[i + 1:]:
                if len({a, b, c}) == 3 and q(b, c) == "sext" and q(a, b) == "quin" and q(a, c) == "quin":
                    res.append(("Yod (dedo de Deus)", f"{N[b]} ⚹ {N[c]} apontando para {N[a]}", [a, b, c]))
    vistos, final = set(), []
    for r in res:
        ch = (r[0], frozenset(r[2]))
        if ch not in vistos:
            vistos.add(ch); final.append(r)
    return final


# ================================================================== 10 · SOMBRAS
def area10(mapa, ctx):
    L = _lon(mapa)
    out, tes = [], []
    lil = L["lil"]
    out.append(("Lilith (Lua Negra média)", f"Em {SIG[_sig(lil)]}{f', casa {_casa(mapa, lil)}' if mapa.get('cuspides') else ''}: o lado recusado, o instinto que a pessoa aprendeu a esconder; "
                "integrado, vira autenticidade.", None))
    tes.append(_t("Lilith", 10, _casa(mapa, lil), "lil", -1, 1.0, "Lilith"))
    sem = []
    maiores = {"conj", "opos", "quad", "trig", "sext"}
    for pl in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu"):
        if not any(pl in (a["a"], a["b"]) and a["tipo"] in maiores for a in mapa["aspectos"]):
            sem.append(pl)
    out.append(("Planetas sem aspecto maior", ("Sem aspecto: " + ", ".join(N[x] for x in sem) + ". Funções que agem soltas, às vezes com força desmedida, às vezes "
                "esquecidas — típicas de sombra.") if sem else "Todos os planetas fazem aspecto maior.", None))
    for x in sem:
        tes.append(_t("Planetas sem aspecto", 10, _casa(mapa, L[x]), x, -1, 1.2, f"{N[x]} solto"))
    # quadraturas sem trígono de alívio
    alivio = {}
    for a in mapa["aspectos"]:
        if a["tipo"] in ("trig", "sext"):
            alivio.setdefault(a["a"], 0); alivio.setdefault(a["b"], 0)
            alivio[a["a"]] += 1; alivio[a["b"]] += 1
    tens = [a for a in mapa["aspectos"] if a["tipo"] in ("quad", "opos") and a["a"] in N and a["b"] in N
            and not alivio.get(a["a"]) and not alivio.get(a["b"])]
    out.append(("Tensões sem saída fácil", ("; ".join(f"{N[a['a']]} {D.GLIFO_ASP[a['tipo']]} {N[a['b']]}" for a in tens) + ": tensões sem trígono nem sextil para aliviar; "
                "costumam ser vividas por projeção (\"é sempre o outro\").") if tens else "Toda tensão tem algum aspecto de alívio.", None))
    for a in tens:
        for k in (a["a"], a["b"]):
            if k not in ("asc", "mc"):
                tes.append(_t("Tensões sem alívio", 10, _casa(mapa, L[k]), k, -1, 0.9, "tensão sem alívio"))
    if mapa.get("cuspides"):
        c8 = [p["nome"] for p in mapa["pontos"] if p.get("casa") == 8 and p["id"] not in ("asc", "mc")]
        c12 = [p["nome"] for p in mapa["pontos"] if p.get("casa") == 12 and p["id"] not in ("asc", "mc")]
        out.append(("Casas 8 e 12 (o que fica no escuro)", f"Casa 8: {', '.join(c8) or 'vazia'}. Casa 12: {', '.join(c12) or 'vazia'}.", None))
    out.append(("Plutão", f"Em {SIG[_sig(L['plu'])]}{f', casa {_casa(mapa, L['plu'])}' if mapa.get('cuspides') else ''}: onde a pessoa teme perder o controle e onde renasce.", None))
    tes.append(_t("Plutão (sombra)", 10, _casa(mapa, L["plu"]), "plu", -1, 0.9, "Plutão"))
    return out, tes


# ================================================================== 11 · EMPRESARIAL E COLETIVA
GRANDES = [(datetime.date(1980, 12, 31), 9.5 + 180, "1980–81 em Libra"), (datetime.date(2000, 5, 28), 52.9, "2000 em Touro"),
           (datetime.date(2020, 12, 21), 300.3, "2020 em Aquário"), (datetime.date(2040, 10, 31), 167.2, "2040 em Virgem")]


def area11(mapa, ctx):
    L, hoje = _lon(mapa), ctx["hoje"]
    out, tes = [], []
    gc = [g for g in GRANDES if g[0] <= hoje][-1]
    prox = next((g for g in GRANDES if g[0] > hoje), None)
    lon = L1("jup", E.jd_de(gc[0].year, gc[0].month, gc[0].day, 12))
    casa = _casa(mapa, lon)
    perto = [N[x] for x in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "asc", "mc") if x in L and _dist(L[x], lon) <= 6]
    out.append(("Grande conjunção Júpiter–Saturno no seu mapa (ciclo de 20 anos)", f"A conjunção de {gc[2]} caiu a {_gs(lon)}"
                + (f", na sua casa <b>{casa}</b> ({CASA_TEMA[casa]})" if casa else "") + (f", encostada em {', '.join(perto)}" if perto else "") +
                f": é a área onde o ciclo social e econômico de 20 anos mexe com você. Próxima: {prox[2] if prox else '—'}.", None))
    if casa:
        tes.append(_t("Grande conjunção", 11, casa, "jup", 0, 1.0, "grande conjunção"))
    if mapa.get("cuspides"):
        linhas = []
        for h in (2, 8, 10, 11):
            cus = mapa["cuspides"][h - 1]
            rg = regente(_sig(cus))
            linhas.append([f"Casa {h}", SIG[_sig(cus)], f"{N[rg]} na casa {_casa(mapa, L[rg])}"])
        out.append(("Dinheiro próprio (2), dinheiro dos outros e sócios (8), empresa (10), clientes e redes (11)", "", _tabela(["Casa", "Signo", "Regente"], linhas)))
    jd = E.jd_de(hoje.year, hoje.month, hoje.day, 12)
    pos = E.posicoes(jd)
    ger = []
    for c in ("jup", "sat", "ura", "net", "plu"):
        ch = _casa(mapa, pos[c][0])
        ger.append([N[c], _grau(pos[c][0]), f"casa {ch}" if ch else "—", CASA_TEMA.get(ch, "") if ch else ""])
        if ch:
            tes.append(_t("Gerações passando (trânsitos lentos)", 11, ch, c, 1 if c == "jup" else (-1 if c in ("sat", "plu") else 0), 0.7, f"{N[c]} transitando a casa {ch}"))
    out.append(("O céu coletivo de hoje passando pelo seu mapa", "Onde os planetas lentos estão agora no seu mapa (temas coletivos que atravessam a sua vida).",
                _tabela(["Planeta", "Hoje", "Sua casa", "Tema"], ger)))
    out.append(("Mapa de empresa ou projeto", "Para analisar uma empresa, cadastre em Pessoas a data, hora e cidade de fundação (ou de abertura do CNPJ) como se fosse uma pessoa: "
                "todas as técnicas desta tela passam a valer para ela.", None))
    return out, tes


# ================================================================== 12 · MÉDICA HISTÓRICA
def area12(mapa, ctx):
    L = _lon(mapa)
    out, tes = [], []
    linhas = []
    for pl in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "asc"):
        if pl in L:
            linhas.append([N[pl], SIG[_sig(L[pl])], MELOTESIA[_sig(L[pl])]])
    out.append(("Melotesia (cada signo rege uma parte do corpo — Manílio, Ptolomeu)", "Tradição histórica. NÃO é diagnóstico nem orientação de saúde: para isso, procure um profissional.",
                _tabela(["Ponto", "Signo", "Parte do corpo (tradição)"], linhas)))
    q = {"quente": 0, "frio": 0, "seco": 0, "úmido": 0}

    def soma(par, peso):
        for x in par:
            q[x] += peso
    if "asc" in L:
        soma(QUALIDADE_SIGNO[E.SIGNOS[_sig(L["asc"])][2]], 2)
        rg = regente(_sig(L["asc"]))
        soma(QUALIDADE_PLANETA[rg], 1)
    soma(QUALIDADE_SIGNO[E.SIGNOS[_sig(L["lua"])][2]], 2)
    soma(QUALIDADE_SIGNO[E.SIGNOS[_sig(L["sol"])][2]], 1)                      # estação do Sol
    ang = (L["lua"] - L["sol"]) % 360
    soma(("quente", "úmido") if ang < 90 else (("quente", "seco") if ang < 180 else (("frio", "seco") if ang < 270 else ("frio", "úmido"))), 1)
    t1 = "quente" if q["quente"] >= q["frio"] else "frio"
    t2 = "seco" if q["seco"] >= q["úmido"] else "úmido"
    out.append(("Temperamento antigo (método tradicional, simplificado)", f"Somando Ascendente e seu regente, Lua (signo e fase) e a estação do Sol: "
                f"<b>{TEMPERAMENTO[(t1, t2)]}</b> ({t1} e {t2}). Quente {q['quente']}, frio {q['frio']}, seco {q['seco']}, úmido {q['úmido']}.", None))
    if mapa.get("cuspides"):
        c6 = [p["nome"] for p in mapa["pontos"] if p.get("casa") == 6 and p["id"] not in ("asc", "mc")]
        out.append(("Casa 6 (rotina e hábitos)", f"Na casa 6: {', '.join(c6) or 'nenhum planeta'}; regente {N[regente(_sig(mapa['cuspides'][5]))]}.", None))
    return out, tes


FUNCOES = {1: area1, 2: area2, 3: area3, 4: area4, 5: area5, 6: area6, 7: area7, 8: area8, 9: area9, 10: area10, 11: area11, 12: area12}


# ================================================================== CRUZAMENTO
FAMILIA_TEMPO = {"Profecção anual": "helenística/medieval", "Firdaria": "helenística/medieval", "Firdaria (sub)": "helenística/medieval",
                 "Liberação zodiacal (Espírito)": "helenística/medieval", "Liberação zodiacal (Fortuna)": "helenística/medieval",
                 "Profecção mensal": "helenística/medieval", "Idades de Ptolomeu": "clássica (Ptolomeu)",
                 "Dasha védico (Vimshottari)": "védica", "Dasha védico (antardasha)": "védica"}
_BASE = None


def linha_base():
    """Distribuição de 'quantas técnicas apontam para cada casa/planeta' em mapas de controle (ferramentas/construir_linha_base_tecnicas.py).
    Serve para dizer se uma convergência é rara ou se qualquer mapa teria (pesquisa de 07/12, passo 6 do método)."""
    global _BASE
    if _BASE is None:
        import json, os
        arq = os.path.join(os.path.dirname(os.path.abspath(__file__)), "linha_base_tecnicas.json")
        try:
            _BASE = json.load(open(arq, encoding="utf-8"))
        except Exception:
            _BASE = {}
    return _BASE


def _percentil(valor, lista):
    if not lista:
        return None
    menor = sum(1 for x in lista if x < valor)
    igual = sum(1 for x in lista if x == valor)
    return round(100.0 * (menor + igual / 2) / len(lista))


def cruzar(testemunhos, senhores, com_hora=True):
    """Convergência = quantas TÉCNICAS diferentes apontam para o mesmo alvo (pesos somados).
    Discordância D = 1 − |Σ peso·sinal| / Σ peso dos sinais ≠ 0 (0 = todas concordam no tom; 1 = se anulam).
    Percentil = posição contra mapas de controle (raro quando ≥ 95)."""
    base = linha_base().get("com_hora" if com_hora else "sem_hora", {})

    def agrupa(chave):
        g = {}
        for t in testemunhos:
            k = t[chave]
            if k is None:
                continue
            g.setdefault(k, []).append(t)
        res = []
        for k, ts in g.items():
            tecs = sorted({t["tecnica"] for t in ts})
            areas = sorted({t["area"] for t in ts})
            peso = sum(t["peso"] for t in ts)
            soma = sum(t["sinal"] * t["peso"] for t in ts)
            peso_s = sum(t["peso"] for t in ts if t["sinal"])
            disc = round(1 - abs(soma) / peso_s, 2) if peso_s else None
            pct = _percentil(len(tecs), base.get(chave, {}).get(str(k), []))
            res.append({"alvo": k, "tecnicas": tecs, "n_tecnicas": len(tecs), "n_areas": len(areas), "areas": areas, "peso": round(peso, 2),
                        "tom": round(soma / peso, 2) if peso else 0, "discordancia": disc, "percentil": pct,
                        "concordancia": "neutro" if disc is None else ("concordam" if disc < 0.3 else ("parcial" if disc < 0.7 else "discordam")),
                        "itens": [f"{t['tecnica']}: {t['texto']}" for t in ts][:14]})
        return sorted(res, key=lambda r: (-r["n_tecnicas"], -r["peso"]))
    por_casa = agrupa("casa")
    por_planeta = agrupa("planeta")
    tot = sum(r["peso"] for r in por_casa) or 0
    foco = None
    if tot:
        ps = [r["peso"] / tot for r in por_casa]
        H = -sum(p * math.log(p) for p in ps if p > 0)
        foco = round(1 - H / math.log(12), 2)          # 0 = espalhado pelas 12 casas; 1 = tudo numa casa
    st = {}
    for sistema, pl, quando in senhores:
        if pl:
            st.setdefault(pl, []).append((sistema, quando))
    tempo = []
    for pl, v in st.items():
        fams = sorted({FAMILIA_TEMPO.get(s, s) for s, _ in v})
        tempo.append({"planeta": pl, "sistemas": v, "familias": fams, "n_familias": len(fams), "n_sistemas": len({s.split(" (")[0] for s, _ in v})})
    tempo.sort(key=lambda x: (-x["n_familias"], -x["n_sistemas"]))
    matriz = {}
    for t in testemunhos:
        if t["casa"]:
            matriz.setdefault(t["area"], {}).setdefault(t["casa"], 0)
            matriz[t["area"]][t["casa"]] += 1
    return {"por_casa": por_casa, "por_planeta": por_planeta, "tempo": tempo, "matriz": matriz, "total": len(testemunhos),
            "tecnicas": len({t["tecnica"] for t in testemunhos}), "foco": foco, "tem_base": bool(base)}


def calcular(mapa, familia=None, relocar=None, hoje=None, areas=None):
    hoje = hoje or _hoje()
    ctx = {"hoje": hoje, "dia": diurno(mapa), "familia": familia or [], "relocar": relocar, "senhores": []}
    res, tes = {}, []
    for num, nome, desc in AREAS:
        if areas and num not in areas:
            continue
        try:
            from . import tecnicas2 as T2
            fn = FUNCOES.get(num) or T2.area13
            linhas, t = fn(mapa, ctx)
            if num in T2.EXTRAS:
                l2, t2 = T2.EXTRAS[num](mapa, ctx)
                linhas, t = linhas + l2, t + t2
        except Exception as e:                  # uma técnica com problema não derruba as outras; o crítico pega
            linhas, t = [("Erro nesta área", f"{type(e).__name__}: {e}", None)], []
        res[num] = {"nome": nome, "desc": desc, "itens": linhas, "n_testemunhos": len(t)}
        tes += t
    return {"areas": res, "cruzamento": cruzar(tes, ctx["senhores"], bool(mapa.get("cuspides"))), "testemunhos": tes, "senhores": ctx["senhores"], "hoje": hoje.isoformat(),
            "diurno": ctx["dia"]}
