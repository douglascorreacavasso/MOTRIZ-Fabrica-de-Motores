"""Treino de um motor específico: busca dos parâmetros (evolução 1+λ) com divisão treino/validação/teste e alerta de sobreajuste.
Também é usado pela Melhoria. Honesto: só treina o que tem parâmetros com faixa e exemplos suficientes."""
import random, time, copy
from . import contrato as C
from .provas import nota, exemplos
def treinavel(c, ex):
    ps = [p for p in c.get("parametros", []) if ("faixa" in p) or ("opcoes" in p)]
    if not ps: return False, "o contrato não declara parâmetros com faixa ou opções"
    if len(ex) < 6: return False, f"precisa de pelo menos 6 exemplos (tem {len(ex)})"
    return True, ""
def _mutar(par, specs, rnd, forca):
    n = dict(par)
    for p in rnd.sample(specs, max(1, len(specs) // 2)):
        k = p["nome"]
        if "opcoes" in p: n[k] = rnd.choice(p["opcoes"])
        else:
            a, b = p["faixa"]; v = n.get(k, p["padrao"]) + rnd.gauss(0, (b - a) * forca)
            v = min(b, max(a, v)); n[k] = int(round(v)) if isinstance(p["padrao"], int) and not isinstance(p["padrao"], bool) else round(v, 6)
    return n
def _avaliar(pasta, cands, conj):
    lote = [{"entrada": e["entrada"], "parametros": p} for p in cands for e in conj]
    r = C.rodar(pasta, lote, limite_s=120)
    if "erro_carga" in r: raise RuntimeError(r["erro_carga"])
    out = []; rr = r["resultados"]; n = len(conj)
    for i in range(len(cands)):
        seg = rr[i * n:(i + 1) * n]
        out.append(sum(nota(x.get("saida"), e["esperado"]) if x["ok"] else 0 for x, e in zip(seg, conj)) / n)
    return out
def treinar(pasta, epocas=30, lam=6, semente=2026, progresso=None, parar=lambda: False):
    c = C.ler(pasta); ex = exemplos(pasta, c); ok, motivo = treinavel(c, ex)
    if not ok: return {"ok": False, "motivo": motivo}
    rnd = random.Random(semente); ex = ex[:]; rnd.shuffle(ex)
    n = len(ex); ntr = max(3, int(n * .7)); nva = max(1, int(n * .15))
    tr, va, te = ex[:ntr], ex[ntr:ntr + nva], ex[ntr + nva:] or ex[ntr:ntr + nva]
    specs = [p for p in c["parametros"] if ("faixa" in p) or ("opcoes" in p)]
    melhor = C.parametros_padrao(c)
    base_tr, base_va, base_te = _avaliar(pasta, [melhor], tr)[0], _avaliar(pasta, [melhor], va)[0], _avaliar(pasta, [melhor], te)[0]
    atual, a_tr = melhor, base_tr; guard, g_va, g_tr = melhor, base_va, base_tr
    curva = [{"epoca": 0, "treino": base_tr, "validacao": base_va}]; parado = 0; queda = 0; alerta = None; t0 = time.time()
    for ep in range(1, epocas + 1):
        if parar(): break
        forca = 0.25 * (1 - ep / (epocas + 1)) + 0.03
        cands = [_mutar(atual, specs, rnd, forca) for _ in range(lam)]
        nt = _avaliar(pasta, cands, tr); i = max(range(lam), key=lambda k: nt[k])
        if nt[i] >= a_tr:
            atual, a_tr = cands[i], nt[i]
            v = _avaliar(pasta, [atual], va)[0]
            if v > g_va + 1e-9 or (abs(v - g_va) <= 1e-9 and a_tr > g_tr): guard, g_va, g_tr, parado, queda = atual, v, a_tr, 0, 0
            else:
                parado += 1
                if v < g_va - 1e-9: queda += 1
        else: parado += 1; v = g_va
        if queda >= 5 and alerta is None: alerta = "decorando, não aprendendo: o treino sobe e a validação cai — parada sugerida"
        curva.append({"epoca": ep, "treino": a_tr, "validacao": v})
        if progresso: progresso(ep, epocas, curva)
        if parado >= 12: break
    melhor = guard; m_tr = g_tr
    final_te = _avaliar(pasta, [melhor], te)[0]
    return {"ok": True, "parametros": melhor, "curva": curva, "alerta": alerta, "segundos": round(time.time() - t0, 1),
            "divisao": [len(tr), len(va), len(te)], "teste_antes": base_te, "teste_depois": final_te,
            "ganho": final_te - base_te, "receita": {"epocas": epocas, "lambda": lam, "semente": semente, "exemplos": n}}
