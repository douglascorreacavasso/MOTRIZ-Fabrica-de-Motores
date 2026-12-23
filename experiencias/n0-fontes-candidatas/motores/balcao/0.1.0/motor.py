"""BALCÃO: Megazord de venda: lê os concorrentes, junta produtos iguais e sugere preço que paga a conta.
Montado com peças de: olheiro, sosia."""
import numpy as np
from p_util import num, lista
from p_olheiro import ler
from p_sosia import achar
def calcular(e, p):
    """OLHEIRO lê as páginas, SOSIA junta o mesmo produto com nomes diferentes, e a conta do preço respeita custo, taxa e frete."""
    M = lista(e, "meus_produtos", 1, 500); C = []; ruins = []
    for i, q in enumerate(e.get("paginas", [])):
        r, _ = ler(q.get("html") if isinstance(q, dict) else q); r["loja"] = (q.get("loja") if isinstance(q, dict) else None) or f"página {i + 1}"
        if r["preco"] is None or not r["nome"]: ruins.append(r["loja"])
        else: C.append(r)
    for q in e.get("concorrentes", []): C.append(dict(nome=str(q["nome"]), preco=num(q, "preco", .01, 1e9), loja=str(q.get("loja", "?")), tem=q.get("tem", True), moeda="BRL"))
    if not C: raise ValueError("preciso de 'paginas' ou 'concorrentes' com nome e preço")
    if len(C) > 4000: raise ValueError("até 4000 ofertas por vez")
    m = [dict(nome=str(q["nome"]), custo=num(q, "custo", 0, 1e9), preco=None if q.get("preco") is None else num(q, "preco", 0, 1e9)) for q in M]; R = [{"nome": x["nome"]} for x in m] + [{"nome": x["nome"]} for x in C]; T = {"nome": "texto"}; from p_sosia import preparar, parecido; L = [x["nome"] for x in preparar(R, ["nome"], T)]; n = len(m); G = {i: [] for i in range(n)}; duv = []
    gs = achar(R, ["nome"], T, .8)[0] if len(R) >= 30 else []; gr = {i: k for k, g in enumerate(gs) for i in g}
    for j in range(len(C)):
        s = [parecido(L[i], L[n + j]) + (.05 if gr.get(i, -1) == gr.get(n + j, -2) else 0) for i in range(n)]; i = int(np.argmax(s)); seg = sorted(s)[-2] if n > 1 else 0.
        if s[i] >= .9 and s[i] - seg > .02: G[i].append(C[j])
        elif s[i] >= .78: duv.append({"meu": m[i]["nome"], "deles": C[j]["nome"], "loja": C[j]["loja"], "parecido": round(float(min(s[i], 1)), 3)})
    tx = num(p, "taxa_da_loja_pct", 0, 90, 16) / 100; imp = num(p, "imposto_pct", 0, 90, 6) / 100; fr = num(p, "frete_e_embalagem", 0, 1e6, 0); lucro = num(p, "lucro_minimo_pct", 0, 80, 15) / 100; ab = num(p, "abaixo_do_menor_pct", 0, 50, 1) / 100
    if tx + imp + lucro >= .97: raise ValueError("taxa, imposto e lucro somam quase tudo: não existe preço possível")
    out = []
    for i, x in enumerate(m):
        piso = (x["custo"] + fr) / (1 - tx - imp - lucro); empate = (x["custo"] + fr) / (1 - tx - imp); v = sorted((c for c in G[i] if c["tem"] is not False), key=lambda c: c["preco"]); P = np.array([c["preco"] for c in v])
        if len(P): med = float(np.median(P)); bons = [c for c in v if c["preco"] >= .4 * med]; men = bons[0]["preco"]; sug = max(piso, min(men * (1 - ab), med)); sit = "dá para ficar com o menor preço" if piso <= men * (1 - ab) else "o menor preço deles não paga a sua conta: fique perto do meio e venda prazo, foto e garantia" if piso <= med else "seu custo está acima do mercado: reveja custo ou não venda este"
        else: med = men = None; sug = max(piso, x["preco"] or 0); sit = "ninguém igual encontrado: preço só pela sua conta"
        out.append({"nome": x["nome"], "preco_sugerido": round(sug + 1e-9, 2), "preco_minimo": round(piso, 2), "preco_sem_lucro": round(empate, 2), "lucro_por_venda": round(sug * (1 - tx - imp) - x["custo"] - fr, 2), "menor_deles": men, "meio_deles": med, "quantos_vendem": len(v), "sem_estoque_neles": len(G[i]) - len(v), "suspeitos_de_golpe": [c["loja"] for c in v if med and c["preco"] < .4 * med], "situacao": sit})
    return {"produtos": out, "para_voce_conferir": duv[:100], "paginas_sem_preco": ruins}

from functools import lru_cache
import json as _json
_guardado = lru_cache(maxsize=64)(lambda e, p: calcular(_json.loads(e), _json.loads(p)))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return _json.loads(_json.dumps(_guardado(_json.dumps(entrada, sort_keys=True), _json.dumps(parametros or {}, sort_keys=True))))
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
