# -*- coding: utf-8 -*-
"""TARÔ · treino medido, dado virtual, mesa livre selada e precisão contra o acaso (desenho V2, telas 02 a 08 e 15).
Claude, 20/11/2026. Regras do desenho (LISTA DESENVOLVER DOMINGO 9.00, seção 11):
- o programa sorteia e TRANCA o alvo antes do play; mostra a impressão (sha256) e só revela depois do palpite selado;
- o contrato do bloco é travado antes de começar (tamanho, alvos equilibrados, acaso, versões); parar antes = bloco incompleto;
- séries nunca se misturam (sim/não, naipe, arcano, carta exata, dado, perguntas da vida), cada uma com o seu acaso;
- o peso no grafo muda só pela diferença ao acaso: nota = 0,5 + (acerto − acaso)/2;
- cansaço declarado e tempo de cada tentativa ficam gravados à parte do horário.
Sem modelo de IA: só sorteio, contas e grafo."""
import datetime
import hashlib
import math
import random
import secrets

from . import cartas as C

NAIPES_ALVO = ["paus", "copas", "espadas", "ouros"]
TIPOS = {
    "sim_nao": {"nome": "Sim ou não", "acaso": 1 / 2, "opcoes": ["sim", "nao"]},
    "naipe": {"nome": "Qual naipe?", "acaso": 1 / 4, "opcoes": NAIPES_ALVO},
    "arcano": {"nome": "Qual arcano maior?", "acaso": 1 / 22, "opcoes": [f"m{i:02d}" for i in range(22)]},
    "carta": {"nome": "Carta exata", "acaso": 1 / 78, "opcoes": [c["id"] for c in C.CARTAS]},
    "dado": {"nome": "Número do dado", "acaso": 1 / 6, "opcoes": ["1", "2", "3", "4", "5", "6"]},
    # 21/11: tipos do Laboratório Esotérico (30), no mesmo motor de treino (o desenho pede um motor só para 11, 12 e 30)
    "zener": {"nome": "Cartas de Zener", "acaso": 1 / 5, "opcoes": ["circulo", "cruz", "ondas", "quadrado", "estrela"]},
    # 02/12 (feedback do doug): Zener 2.0 = baralho de Zener com 6 símbolos (o 6º é o triângulo); acaso 1 em 6
    "zener2": {"nome": "Zener 2.0 (6 símbolos)", "acaso": 1 / 6, "opcoes": ["circulo", "cruz", "ondas", "quadrado", "estrela", "triangulo"]},
    "dezena": {"nome": "Dezena de 1 a 60", "acaso": 1 / 60, "opcoes": [f"{i:02d}" for i in range(1, 61)]},
}
# Zener multissimbólico: cada dimensão tem cinco valores. Sorteio independente com reposição.
ZENER_DIMENSOES = {
 'simbolo': ['círculo','cruz','ondas','quadrado','estrela'],
 'numero': ['1','2','3','4','5'],
 'agua': ['gota','chuva','rio','mar','cachoeira'],
 'cor': ['vermelho','azul','verde','amarelo','roxo'],
 'fruta': ['maçã','uva','banana','morango','doce'],
 'forma': ['triângulo','losango','pentágono','hexágono','espiral'],
}
for _dim,_op in ZENER_DIMENSOES.items():
    TIPOS['zener_multi_'+_dim]={'nome':'Zener multissimbólico · '+_dim,'acaso':1/5,'opcoes':_op}
from itertools import product
TIPOS['zener_multi_total']={'nome':'Zener multissimbólico · composição de 6','acaso':1/15625,'opcoes':['|'.join(v) for v in product(*ZENER_DIMENSOES.values())]}
TIPOS['zener_multi_dupla']={'nome':'Zener multissimbólico · símbolo + cor','acaso':1/25,'opcoes':['|'.join(v) for v in product(ZENER_DIMENSOES['simbolo'],ZENER_DIMENSOES['cor'])]}
EQUILIBRADOS = ("sim_nao", "naipe", "dado", "zener", "zener2")
SERIES = {**{k: v["nome"] for k, v in TIPOS.items()}, "vida": "Perguntas da vida (mesa selada)"}
CANSACO = ["descansado", "normal", "cansado", "exausto"]
VERSAO_MOTOR = "motor_treino v1.0"
VERSAO_BANCO = "sentidos v1.1"


def agora():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def impressao(bloco_id, n, alvo, sal):
    return hashlib.sha256(f"{bloco_id}|{n}|{alvo}|{sal}".encode()).hexdigest()[:16].upper()


def nota_pelo_acaso(acertou, acaso):
    """regra do grafo: só a diferença ao acaso mexe no peso (acerto 1/0 menos o esperado)."""
    return max(0.0, min(1.0, 0.5 + ((1.0 if acertou else 0.0) - acaso) / 2))


def alvos_do_bloco(tipo, tamanho, rng):
    op = TIPOS[tipo]["opcoes"]
    if tipo in EQUILIBRADOS:          # equilibrados: cada opção o mesmo número de vezes (o resto sorteado)
        lista = op * (tamanho // len(op)) + rng.sample(op, tamanho % len(op))
        rng.shuffle(lista)
        return lista
    return [rng.choice(op) for _ in range(tamanho)]   # arcano e carta: sorteio livre (com reposição)


def novo_bloco(perfil, tipo, tamanho, cansaco_antes, hipotese=""):
    if tipo not in TIPOS:
        raise ValueError("tipo de treino desconhecido: " + str(tipo))
    tamanho = int(tamanho)
    if not 5 <= tamanho <= 100:
        raise ValueError("O bloco precisa ter de 5 a 100 tentativas.")
    if cansaco_antes not in CANSACO:
        raise ValueError("Diga como você está: " + ", ".join(CANSACO))
    semente = secrets.randbits(64)
    bid = ("D-" if tipo == "dado" else "B-") + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + secrets.token_hex(1)
    rng = random.Random(f"treino|{semente}")
    alvos = alvos_do_bloco(tipo, tamanho, rng)
    tent = []
    for i, a in enumerate(alvos):
        sal = secrets.token_hex(8)
        tent.append({"n": i + 1, "alvo": a, "sal": sal, "impressao": impressao(bid, i + 1, a, sal), "trancado": agora(),
                     "palpite": None, "confianca": None, "nota": "", "cartas": [], "tempo_s": None, "pausas_s": 0, "selado": None,
                     "acertou": None, "revisao": "", "episodio": None})
    return {"id": bid, "perfil": perfil, "tipo": tipo, "tamanho": tamanho, "acaso": TIPOS[tipo]["acaso"], "criado": agora(),
            "contrato": {"tamanho": tamanho, "equilibrado": tipo in EQUILIBRADOS, "acaso": TIPOS[tipo]["acaso"],
                         "motor": VERSAO_MOTOR, "banco": VERSAO_BANCO, "semente_alvos": str(semente)},
            "cansaco_antes": cansaco_antes, "hipotese": str(hipotese or "")[:300], "estado": "aberto", "cansaco_fim": None,
            "fechado": None, "tentativas": tent}


def vista_bloco(b):
    """o que a tela pode ver: alvos ainda não selados ficam escondidos (só a impressão aparece)."""
    out = {k: v for k, v in b.items() if k != "tentativas"}
    out["contrato"] = {k: v for k, v in b["contrato"].items() if k != "semente_alvos" or b["estado"] != "aberto"}
    out["tipo_nome"] = TIPOS[b["tipo"]]["nome"]
    out["opcoes"] = TIPOS[b["tipo"]]["opcoes"]
    out["tentativas"] = []
    for t in b["tentativas"]:
        if t["selado"]:
            out["tentativas"].append(t)
        else:
            out["tentativas"].append({"n": t["n"], "impressao": t["impressao"], "trancado": t["trancado"], "selado": None})
    out["feitas"] = sum(1 for t in b["tentativas"] if t["selado"])
    out["proxima"] = next((t["n"] for t in b["tentativas"] if not t["selado"]), None)
    out["acertos"] = sum(1 for t in b["tentativas"] if t["acertou"])
    return out


def selar_palpite(b, n, palpite, confianca, nota, tempo_s, pausas_s, cartas):
    if b["estado"] != "aberto":
        raise ValueError("Este bloco já foi fechado.")
    t = next((x for x in b["tentativas"] if x["n"] == int(n)), None)
    if t is None:
        raise ValueError("tentativa não existe")
    if t["selado"]:
        raise ValueError("Esta tentativa já foi selada; depois de selado não dá para trocar.")
    if any(not x["selado"] for x in b["tentativas"] if x["n"] < t["n"]):
        raise ValueError("Sele as tentativas na ordem.")
    palpite = str(palpite)
    if palpite not in TIPOS[b["tipo"]]["opcoes"]:
        raise ValueError("Palpite inválido para este tipo de pergunta.")
    conf = int(confianca or 0)
    if not 1 <= conf <= 5:
        raise ValueError("Confiança de 1 a 5.")
    tempo = float(tempo_s or 0)
    if not (0 <= tempo < 24 * 3600):
        raise ValueError("tempo inválido")
    lim = []
    for c in (cartas or [])[:30]:
        cid = str(c.get("id", ""))
        if cid not in C.POR_ID:
            raise ValueError("carta desconhecida: " + cid)
        lim.append({"id": cid, "invertida": bool(c.get("invertida")), "pulso": str(c.get("pulso", ""))[:20],
                    "intensidade": max(0, min(5, int(c.get("intensidade") or 0))), "t": round(float(c.get("t") or 0), 1)})
    t.update({"palpite": palpite, "confianca": conf, "nota": str(nota or "")[:300], "tempo_s": round(tempo, 1),
              "pausas_s": round(float(pausas_s or 0), 1), "cartas": lim, "selado": agora()})
    t["acertou"] = (palpite == t["alvo"])
    assert impressao(b["id"], t["n"], t["alvo"], t["sal"]) == t["impressao"]
    if all(x["selado"] for x in b["tentativas"]):
        b["estado"] = "completo_aguardando_cansaco"
    return t


def fechar_bloco(b, cansaco_fim, incompleto=False):
    if cansaco_fim not in CANSACO:
        raise ValueError("Diga como você está: " + ", ".join(CANSACO))
    if b["estado"] in ("completo", "incompleto"):
        raise ValueError("O bloco já está fechado.")
    feitas = sum(1 for t in b["tentativas"] if t["selado"])
    b["estado"] = "completo" if feitas == b["tamanho"] else "incompleto"
    b["cansaco_fim"] = cansaco_fim
    b["fechado"] = agora()
    return resultado_bloco(b)


def faixa95(n, p):
    """faixa onde caem 95% dos placares de quem só chuta (aproximação normal, com correção de continuidade)."""
    if n == 0:
        return (0, 0)
    m, dp = n * p, math.sqrt(n * p * (1 - p))
    return (max(0, math.floor(m - 1.96 * dp - 0.5)), min(n, math.ceil(m + 1.96 * dp + 0.5)))


def p_valor_binomial(k, n, p):
    """chance de acertar k ou mais só chutando (conta exata)."""
    if n == 0:
        return 1.0
    if k<=0:return 1.0
    if k>n:return 0.0
    if p<=0:return 0.0
    if p>=1:return 1.0
    # Log-space evita overflow de comb(n,i) para históricos longos.
    if k<=n*p:
        return max(0.0,1.0-math.fsum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log1p(-p)) for i in range(k)))
    return min(1.0,math.fsum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log1p(-p)) for i in range(k,n+1)))


def resultado_bloco(b):
    feitas = [t for t in b["tentativas"] if t["selado"]]
    n, k, p = len(feitas), sum(1 for t in feitas if t["acertou"]), b["acaso"]
    lo, hi = faixa95(n, p)
    tempos = [t["tempo_s"] for t in feitas if t["tempo_s"] is not None]
    lento = None
    if len(tempos) >= 10:
        ini, fim = sum(tempos[:5]) / 5, sum(tempos[-5:]) / 5
        lento = (fim - ini) / ini if ini > 0 else None
    pv = p_valor_binomial(k, n, p)
    if n == 0:
        frase = "Nenhuma tentativa selada."
    elif k > hi:
        frase = f"{k} de {n}: acima da faixa do acaso ({lo} a {hi}). Um bloco só ainda não prova; confirme com blocos novos."
    elif k < lo:
        frase = f"{k} de {n}: abaixo da faixa do acaso ({lo} a {hi})."
    else:
        frase = f"{k} de {n}: dentro da faixa de quem só chuta ({lo} a {hi}). Igual ao acaso."
    return {"id": b["id"], "tipo": b["tipo"], "tipo_nome": TIPOS[b["tipo"]]["nome"], "estado": b["estado"], "feitas": n, "tamanho": b["tamanho"],
            "acertos": k, "ic95_observado": __import__("taro.evolucao",fromlist=["wilson"]).wilson(k,n), "acaso": p, "esperado": round(n * p, 2), "faixa95": [lo, hi], "p_valor": round(pv, 4), "frase": frase,
            "tempos": tempos, "lentidao": None if lento is None else round(lento, 3), "cansaco_antes": b["cansaco_antes"],
            "cansaco_fim": b["cansaco_fim"], "hipotese": b["hipotese"],
            "tentativas": [{k2: t[k2] for k2 in ("n", "alvo", "palpite", "acertou", "confianca", "tempo_s", "impressao", "sal")} for t in feitas]}


def precisao(blocos, selados, perfil):
    """uma linha por série; nunca soma séries diferentes."""
    out = {}
    for b in blocos:
        if b["perfil"] != perfil:
            continue
        s = out.setdefault(b["tipo"], {"serie": b["tipo"], "nome": SERIES[b["tipo"]], "acaso": b["acaso"], "n": 0, "acertos": 0, "blocos": 0, "curva": []})
        s["blocos"] += 1
        for t in b["tentativas"]:
            if t["selado"]:
                s["n"] += 1
                s["acertos"] += 1 if t["acertou"] else 0
                s["curva"].append(round(s["acertos"] / s["n"], 4))
    v = out.setdefault("vida", {"serie": "vida", "nome": SERIES["vida"], "acaso": 0.5, "n": 0, "acertos": 0, "blocos": 0, "curva": []})
    for m in selados:
        if m["perfil"] == perfil and m.get("conferido") in ("caiu", "nao_caiu"):
            v["n"] += 1
            v["acertos"] += 1 if (m["conferido"] == "caiu") == (m["palpite"] == "sim") else 0
            v["curva"].append(round(v["acertos"] / v["n"], 4))
    for s in out.values():
        lo, hi = faixa95(s["n"], s["acaso"])
        s.update({"taxa": (s["acertos"] / s["n"]) if s["n"] else None, "faixa95": [lo, hi], "esperado": round(s["n"] * s["acaso"], 2),
                  "p_valor": round(p_valor_binomial(s["acertos"], s["n"], s["acaso"]), 4)})
        if s["n"] < 30:
            s["leitura"] = f"Só {s['n']} tentativas: menos de 30 ainda é cedo para dizer qualquer coisa."
        elif s["acertos"] > hi:
            s["leitura"] = "Acima da faixa do acaso. Confirme com blocos novos antes de acreditar."
        else:
            s["leitura"] = "Dentro da faixa do acaso: por enquanto, igual a chutar."
        s["curva"] = s["curva"][-500:]
    from .evolucao import wilson, holm
    series=[out[k] for k in list(TIPOS)+["vida"] if k in out]
    ativas=[s for s in series if s["n"] and s["serie"]!="vida"]
    for s,p in zip(ativas,holm([p_valor_binomial(s["acertos"],s["n"],s["acaso"]) for s in ativas])):
        s["p_holm_exploratorio"]=p
    for s in series:s["ic95_observado"]=wilson(s["acertos"],s["n"])
    return series


# ---------------------------------------------------------------- mesa livre: chances do baralho físico sem repor
def chances_sem_repor(fora):
    """fora = ids já tirados desde o último 'Embaralhei'. Conta hipergeométrica simples."""
    fora = [f for f in dict.fromkeys(fora) if f in C.POR_ID]
    resta = [c for c in C.CARTAS if c["id"] not in fora]
    N = len(resta)
    maiores = sum(1 for c in resta if c["naipe"] == "maiores")
    copas = sum(1 for c in resta if c["naipe"] == "copas")
    pm = maiores / N if N else 0
    p_copas2 = 1 - (math.comb(N - copas, 2) / math.comb(N, 2)) if N >= 2 else 0
    return {"fora": len(fora), "restam": N, "maiores_restam": maiores, "prox_maior": round(pm, 4),
            "copas_em_2": round(p_copas2, 4), "antes_maior": round(22 / 78, 4), "repetir": 0.0}
