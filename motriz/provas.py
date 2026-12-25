"""Banco de Provas: provas no espírito do PTSA (contrato, exemplos, reprodutibilidade, entrada inválida, desempenho)."""
import time, json, os, random
from . import contrato as C
def nota(saida, esperado):
    """Compara saída com o esperado, campo a campo. 1 = igual, 0 = nada a ver."""
    if not isinstance(esperado, dict): esperado = {"_": esperado}; saida = {"_": saida}
    if not isinstance(saida, dict): return 0.0
    ns = []
    for k, v in esperado.items():
        s = saida.get(k)
        ns.append(_cmp(s, v))
    return sum(ns) / len(ns) if ns else (1.0 if not saida else 0.0)  # esperado {} só combina com saída vazia
def _cmp(s, v):
    if isinstance(v, dict): return nota(s, v) if isinstance(s, dict) else 0.0
    if isinstance(v, bool) or isinstance(s, bool): return 1.0 if s == v else 0.0
    if isinstance(v, (int, float)) and isinstance(s, (int, float)):
        return max(0.0, 1 - abs(s - v) / (abs(v) + 1.0))
    if isinstance(v, list) and isinstance(s, list):
        if not v: return 1.0 if not s else 0.0
        return sum(_cmp(a, b) for a, b in zip(s, v)) / max(len(v), len(s))
    return 1.0 if s == v else 0.0
def exemplos(pasta, c):
    ex = list(c.get("exemplos", []))
    f = os.path.join(pasta, "dados_treino.json")
    if os.path.exists(f):
        with open(f, encoding="utf-8") as h: ex += json.load(h)
    return ex
def rodar_provas(pasta):
    res = []; t0 = time.time()
    try:
        c = C.ler(pasta)
    except (ValueError, UnicodeError, OSError) as exc:
        res.append({"prova": "Contrato válido", "volume": "—", "ok": False,
                    "detalhe": f"motor.json ilegível ({type(exc).__name__})"})
        return _fecha(res, t0)
    prob = C.validar(c)
    volume = "—" if prob else f"{len(c.get('entradas', []))} entradas · {len(c.get('saidas', []))} saídas"
    res.append({"prova": "Contrato válido", "volume": volume,
                "ok": not prob, "detalhe": "; ".join(prob) or "motor.json completo"})
    if prob:
        return _fecha(res, t0)
    par = C.parametros_padrao(c)
    if not C.arquivo_motor(pasta):
        res.append({"prova": "Executável", "volume": "—", "ok": None, "detalhe": "sem motor.py nem motor.mjs: motor só registrado (fonte extraída). Gere o adaptador na Bancada."})
        return _fecha(res, t0)
    ex = exemplos(pasta, c)
    lote = [{"entrada": e["entrada"], "parametros": par} for e in ex]
    r = C.rodar(pasta, lote + lote)  # duas vezes: reprodutibilidade
    if "erro_carga" in r:
        res.append({"prova": "Carregar o motor", "volume": "1", "ok": False, "detalhe": r["erro_carga"]}); return _fecha(res, t0)
    rr = r["resultados"]; a, b = rr[:len(ex)], rr[len(ex):]
    notas = [nota(x.get("saida"), e.get("esperado")) if x["ok"] else 0 for x, e in zip(a, ex)]
    media = sum(notas) / len(notas) if notas else 0
    # motor que aprende com dados aceita 90%; motor de conta certa precisa acertar todos (antes um caso errado em doze passava)
    minimo = 0.9 if os.path.exists(os.path.join(pasta, "dados_treino.json")) else 1.0
    res.append({"prova": "Exemplos do contrato", "volume": f"{len(ex)} casos", "ok": bool(ex) and media >= minimo - 1e-9,
                "detalhe": f"acerto médio {media*100:.1f}% (mínimo {minimo*100:.0f}%)" if ex else "sem exemplos — escreva exemplos para poder provar", "valor": media})
    igual = all(json.dumps(x.get("saida"), sort_keys=True, default=str) == json.dumps(y.get("saida"), sort_keys=True, default=str) for x, y in zip(a, b))
    res.append({"prova": "Saída reprodutível (mesma entrada)", "volume": f"{len(ex)} × 2", "ok": igual, "detalhe": "idêntica nas duas rodadas" if igual else "mudou entre rodadas"})
    # entradas inválidas: vazio, tipos errados — o motor deve responder com 'erro' e não quebrar
    errado = lambda t: 12345 if t == "texto" else "???"
    ruins = [{}, {k["nome"]: None for k in c.get("entradas", [])}, {k["nome"]: errado(k.get("tipo")) for k in c.get("entradas", [])}]
    ri = C.rodar(pasta, [{"entrada": e, "parametros": par} for e in ruins])
    ok_inv = "resultados" in ri and all(x["ok"] and isinstance(x.get("saida"), dict) and "erro" in x["saida"] for x in ri["resultados"])
    res.append({"prova": "Dados inválidos e vazios", "volume": f"{len(ruins)} casos", "ok": ok_inv,
                "detalhe": "respondeu com erro explicado" if ok_inv else "quebrou ou aceitou entrada inválida sem avisar"})
    ms = sum(x["ms"] for x in rr) / max(1, len(rr)); lim = c.get("limites", {}).get("ms_por_chamada", 500)
    mem = r.get("memoria_kb", 0); limm = c.get("limites", {}).get("memoria_mb", 512) * 1024
    res.append({"prova": "Desempenho (tempo e memória)", "volume": f"limite {lim} ms · {limm//1024} MB", "ok": ms <= lim and mem <= limm,
                "alerta": ms > lim * 0.7, "detalhe": f"{ms:.2f} ms por chamada · pico {mem/1024:.1f} MB"})
    # estresse leve
    n = 300; base = ex[0]["entrada"] if ex else {}
    rs = C.rodar(pasta, [{"entrada": base, "parametros": par}] * n, limite_s=60)
    ok_s = "resultados" in rs and all(x["ok"] for x in rs["resultados"])
    res.append({"prova": f"Estresse ({n} chamadas seguidas)", "volume": str(n), "ok": ok_s, "detalhe": "sem falha" if ok_s else rs.get("erro_carga", "falhou")})
    return _fecha(res, t0)
def _fecha(res, t0):
    aval = [x for x in res if x["ok"] is not None]
    aprovado = bool(aval) and all(x["ok"] for x in aval) and len(aval) == len(res)
    return {"provas": res, "aprovado": aprovado, "segundos": round(time.time() - t0, 2),
            "portoes": {"contrato": res[0]["ok"], "executavel": any(x["prova"].startswith("Exemplos") for x in res),
                        "reprodutivel": any(x["prova"].startswith("Saída") and x["ok"] for x in res),
                        "sem_quebra": any(x["prova"].startswith("Dados inv") and x["ok"] for x in res)}}
