# -*- coding: utf-8 -*-
"""Laboratório das RECEITAS ENCADEADAS de marca d'água (15/11). Usa os mesmos 5 atacantes do testar_marca_dagua.py
(texto, logo colorido, mosaico, contorno/sombra, sujo) sobre fotos onde a resposta é conhecida.

  python testar_receitas_marca.py buscar 8 150      # 8 gerações × 150 cenários: troca ordem, repete, cruza receitas
  python testar_receitas_marca.py validar 500       # cenários NOVOS (semente 100000+): jeito atual × com receitas
  python testar_receitas_marca.py ciclos 8 100       # ciclos: cenários novos -> juízes (só ciclos anteriores) -> evolui
  python testar_receitas_marca.py juiz_olho 400      # (24/11) juiz da régua do olho com os ciclos do motor atual
  opções: --proc 2 (processos; padrão 2, a máquina é dividida com outros programas)

Busca: cada geração roda todas as receitas da população nos mesmos cenários, mede a nota verdadeira (PSNR na área
da marca) e guarda as medidas para o JUIZ. As melhores ficam; as outras são trocadas por mutações (trocar letra,
trocar área, inserir passo, tirar passo, trocar a ordem, repetir um passo) e cruzamentos (começo de uma + fim de
outra). No fim grava o livro (aprendizado/marca_receitas.json) e o juiz (aprendizado/marca_juiz.npz).
Validar: só conta cenário que a busca nunca viu. "Só fica o que sobe": o relatório diz se a receita ganhou ou perdeu
do jeito atual em cada atacante.
"""
import json
import os
import random
import re
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
import marca_dagua as MD  # noqa: E402
import receitas_marca as RM  # noqa: E402
import restaurador as RS  # noqa: E402
import testar_marca_dagua as TM  # noqa: E402

SIMPLES = ["C:m", "F:m", "P:m", "T:m", "N:m", "X:m", "O:m", "G:m", "K:m"]
SEMENTES = SIMPLES + ["C:m>C:r", "C:m>G:o", "C:m>P:o", "C:m>G:r", "O:m>C:r", "C:m>G:o>C:r", "C:m>P:o>C:r",
                      "K:m>C:r", "K:m>G:o", "K:m>C:r>G:o", "C:m>C:r>C:r", "C:m>T:o>C:r", "F:m>C:r", "C:m>F:b",
                      "K:m>K:r", "K:m>K:r>C:r", "K:m>K:r>G:o", "K:m>K:r>P:o"]
LETRAS_BUSCA = [l for l in RM.LETRAS if l != "L"]


def _montar(sem):
    tipo, J, I, verdade, rng = TM.cenario(sem)
    if not verdade.any():
        return None
    alvo = verdade
    if tipo == "mosaico":
        n, lab, st, cen = cv2.connectedComponentsWithStats(cv2.dilate(verdade, MD._ker(6)))
        if n > 2:
            k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            alvo = ((lab == k) * 255).astype(np.uint8) & verdade
    pincel = cv2.dilate(alvo, MD._ker(int(rng.integers(3, 9))))
    esc = MD.escanear(I, pincel)
    M = esc["mascara"]
    if not M.any():
        return None
    import carimbo as CB
    try:
        ac = CB.achar(I, pincel)
        if ac.get("erro"):
            ac = None
    except Exception:
        ac = None
    area = cv2.dilate(alvo, MD._ker(2))
    return dict(tipo=tipo, J=J, I=I, M=M, ac=ac, area=area, verdade=verdade, pincel=pincel)


def _boa(Jr, Jv, area, tol=10):
    """Extração com qualidade: fração dos pixels da área da marca que voltaram a até 10 tons da foto verdadeira."""
    if os.environ.get("CIS_REGUA_OLHO") == "1":
        return _boa_olho(Jr, Jv, area, tol)
    d = np.abs(Jr.astype(np.int16) - Jv.astype(np.int16)).max(2)[area > 0]
    return float((d <= tol).mean()) if d.size else 1.0


def _boa_olho(Jr, Jv, area, tol=10):
    """(22/11, aval do doug nas 29 provas: fantasma/contorno em 27, borrão em 22, mancha escura em 22, mexeu fora da marca
    em 12; nenhuma aprovada) RÉGUA DO OLHO: o pixel só conta como bom se (1) voltou a até 10 tons, (2) não ficou mais
    ESCURO que a foto verdadeira (mancha escura), (3) não perdeu a textura (borrão: a borda da foto some) e (4) em volta
    da marca nada mudou (fantasma/contorno e "mexeu fora da marca", no anel de 4 px).
    Só vale com CIS_REGUA_OLHO=1 (o treino novo liga; o que já roda continua com a régua de sempre)."""
    a = area > 0
    if not a.any():
        return 1.0
    anel = (cv2.dilate(a.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~a
    R, V = Jr.astype(np.int16), Jv.astype(np.int16)
    d = np.abs(R - V).max(2)
    escuro = (V.mean(2) - R.mean(2)) > 6

    def gr(im):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        return cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
    borrao = (gr(Jv) - gr(Jr)) > 40
    ok_area = (d <= tol) & ~escuro & ~borrao
    # multiplica (não soma): o anel em volta não pode "diluir" a nota; estragar em volta só tira
    anel_ok = float((d <= tol)[anel].mean()) if anel.any() else 1.0
    return float(ok_area[a].mean()) * anel_ok


def rodar_receitas(args):
    sem, receitas = args
    c = _montar(sem)
    if c is None:
        return None
    K = RM.tirar_carimbo(c["I"], c["ac"])           # igual ao app: as cópias que o carimbo achou também contam
    M = c["M"] | K["M2"] if K is not None else c["M"]
    P = RM.preparar(c["I"], M, K=K, carimbo=c["ac"])
    sit = RS.situacao(P["cv"])
    notas, boas, X = {}, {}, []
    for rec in receitas:
        if rec.startswith("K") and c["ac"] is None:
            continue
        r = RM.aplicar(P, rec)
        if r is None:
            continue
        J, tipo, feito = r                # passo sem efeito (ex.: nada sobrou para o "resto") conta como feito
        notas[rec] = TM.psnr(J, c["J"], c["area"])
        boas[rec] = _boa(J, c["J"], c["area"])
        X.append((RM.medidas(P, J, tipo).tolist(), min(60.0, notas[rec])))
    return dict(tipo=c["tipo"], sit=sit, notas=notas, boas=boas, X=X, nada=TM.psnr(c["I"], c["J"], c["area"]))


def _valida(ps):
    """Carimbo: K:m só como 1º passo; K:r (carimbo de novo) só logo depois do K:m."""
    out = []
    for p in ps:
        if p.startswith("K:"):
            if not out and p == "K:m":
                out.append(p)
            elif out == ["K:m"] and p == "K:r":
                out.append(p)
            continue
        out.append(p)
    return out


def _mutar(r, rng):
    ps = RM._passos(r)
    op = rng.choice(["letra", "area", "inserir", "tirar", "trocar", "repetir"])
    if op == "letra" and ps:
        i = rng.randrange(len(ps)); ps[i] = rng.choice(LETRAS_BUSCA) + ":" + ps[i].split(":")[1]
    elif op == "area" and ps:
        i = rng.randrange(len(ps)); ps[i] = ps[i].split(":")[0] + ":" + rng.choice("mrob")
    elif op == "inserir" and len(ps) < 5:
        ps.insert(rng.randrange(len(ps) + 1), rng.choice(LETRAS_BUSCA) + ":" + rng.choice("rob"))
    elif op == "tirar" and len(ps) > 1:
        ps.pop(rng.randrange(len(ps)))
    elif op == "trocar" and len(ps) > 1:
        i = rng.randrange(len(ps) - 1); ps[i], ps[i + 1] = ps[i + 1], ps[i]
    elif op == "repetir" and len(ps) < 5 and ps:
        i = rng.randrange(len(ps)); ps.insert(i + 1, ps[i].split(":")[0] + ":r")
    ps = _valida(ps)
    return ">".join(ps) if ps else r


def _cruzar(a, b, rng):
    pa, pb = RM._passos(a), RM._passos(b)
    i, j = rng.randint(1, len(pa)), rng.randint(0, len(pb) - 1)
    ps = _valida((pa[:i] + pb[j:])[:5])
    return ">".join(ps)


def _pool(n):
    return Pool(n, initializer=TM.carregar, initargs=(None,))


def buscar(geracoes, por_geracao, nproc):
    rng = random.Random(15)
    pop = list(SEMENTES)
    while len(pop) < 40:
        pop.append(_mutar(rng.choice(SEMENTES[9:]), rng))
    pop = list(dict.fromkeys(pop))
    hist = defaultdict(lambda: defaultdict(list))         # receita -> situação -> notas (todas as gerações)
    boas_hist = defaultdict(list)
    tipo_hist = defaultdict(lambda: defaultdict(list))
    X, y = [], []
    # (Opus 24/11) com a RÉGUA DO OLHO ligada, a busca ORDENA e escolhe as receitas do livro pela régua do olho
    # (fração da área da marca que voltou certa, sem mancha escura/borrão/fantasma) em vez de dB. O livro continua no
    # mesmo formato (receita, media_db, ganho_db, n, texto) e ganha media_olho/ganho_olho; o juiz de dB não muda.
    olho = os.environ.get("CIS_REGUA_OLHO") == "1"
    hist_db = defaultdict(lambda: defaultdict(list))
    sem_ini = int(os.environ.get("CIS_BUSCA_SEM0", "0"))          # (22/11) treino massivo: sementes novas a cada rodada
    sem0 = sem_ini
    t0 = time.time()
    with _pool(nproc) as pool:
        for g in range(geracoes):
            args = [(s, pop) for s in range(sem0, sem0 + por_geracao)]
            sem0 += por_geracao
            res = [r for r in pool.imap_unordered(rodar_receitas, args, chunksize=2) if r]
            media = defaultdict(list)
            for r in res:
                for k, v in r["notas"].items():
                    vv = 100.0 * r["boas"][k] if olho else v          # nota usada para ordenar (olho em pontos %)
                    media[k].append(vv)
                    hist[k][r["sit"]].append(vv)
                    hist_db[k][r["sit"]].append(v)
                    tipo_hist[k][r["tipo"]].append(vv)
                    boas_hist[k].append(r["boas"][k])
                for x, v in r["X"]:
                    X.append(x); y.append(v)
            # nota da geração: média nos cenários onde a receita rodou inteira (precisa de 30% dos cenários)
            nota = {k: float(np.mean(v)) for k, v in media.items() if len(v) >= 0.3 * len(res)}
            ordem = sorted(nota, key=lambda k: -nota[k])
            ms = max((nota[k] for k in SIMPLES if k in nota), default=0)
            print("geração %d/%d: %d cenários, %d receitas, melhor %s = %.2f %s (melhor motor único %.2f) · %.0fs" % (
                g + 1, geracoes, len(res), len(nota), ordem[0] if ordem else "-", nota[ordem[0]] if ordem else 0,
                "% olho" if olho else "dB", ms, time.time() - t0), flush=True)
            # melhores por situação também sobrevivem (uma receita pode ser ótima só num tipo de foto)
            por_sit = defaultdict(lambda: defaultdict(list))
            for r in res:
                for k, v in r["notas"].items():
                    por_sit[r["sit"]][k].append(100.0 * r["boas"][k] if olho else v)
            vivos = list(ordem[:14])
            for sit, dd in por_sit.items():
                m = {k: np.mean(v) for k, v in dd.items() if len(v) >= 4}
                vivos += sorted(m, key=lambda k: -m[k])[:2]
            vivos = list(dict.fromkeys(vivos + SIMPLES))
            novos = []
            while len(novos) < 26:
                if rng.random() < 0.6:
                    c = _mutar(rng.choice(vivos[:14] or vivos), rng)
                else:
                    c = _cruzar(rng.choice(vivos[:14] or vivos), rng.choice(vivos), rng)
                if c and c not in vivos and c not in novos:
                    novos.append(c)
            pop = vivos + novos
    # livro: por situação, as receitas que GANHAM do melhor motor único da mesma situação
    sits = set(s for k in hist for s in hist[k])
    livro = RM.livro()
    livro["por_situacao"] = {}
    for sit in sits:
        m = {k: (float(np.mean(v[sit])), len(v[sit])) for k, v in hist.items() if len(v.get(sit, [])) >= 12}
        if not m:
            continue
        ms = max((m[k][0] for k in SIMPLES if k in m), default=-99)
        mdb = {k: float(np.mean(hist_db[k][sit])) for k in m}
        msdb = max((mdb[k] for k in SIMPLES if k in mdb), default=-99)
        # margem: 0,2 dB no jeito antigo; 0,5 ponto da régua do olho
        boas = sorted([k for k in m if m[k][0] > ms + (0.5 if olho else 0.2) and k not in SIMPLES], key=lambda k: -m[k][0])[:4]
        if boas:
            livro["por_situacao"][sit] = [dict(receita=k, media_db=round(mdb[k], 2), n=m[k][1], ganho_db=round(mdb[k] - msdb, 2),
                                               texto=RM.descrever(k), **(dict(media_olho=round(m[k][0], 2), ganho_olho=round(m[k][0] - ms, 2)) if olho else {}))
                                          for k in boas]
    geral = {k: (float(np.mean([x for v in hist[k].values() for x in v])), sum(len(v) for v in hist[k].values())) for k in hist}
    geral = {k: v for k, v in geral.items() if v[1] >= 0.25 * (sem0 - sem_ini)}
    gdb = {k: float(np.mean([x for v in hist_db[k].values() for x in v])) for k in geral}
    livro["geral"] = [dict(receita=k, media_db=round(gdb[k], 2), n=v[1], texto=RM.descrever(k),
                           extracao_boa=round(float(np.mean(boas_hist[k])), 3), **(dict(media_olho=round(v[0], 2)) if olho else {}))
                      for k, v in sorted(geral.items(), key=lambda kv: -kv[1][0])[:6]]
    livro["busca"] = dict(quando=time.strftime("%Y-%m-%d %H:%M"), regua="olho" if olho else "dB", geracoes=geracoes, cenarios=sem0,
                          receitas_testadas=len(hist), exemplos_juiz=len(y), segundos=round(time.time() - t0))
    RM.gravar_livro(livro)
    np.savez_compressed(RM.ARQ_JUIZ, X=np.array(X, np.float32), y=np.array(y, np.float32))
    por_tipo = {k: {t: round(float(np.median(v)), 2) for t, v in d.items()} for k, d in tipo_hist.items()}
    return dict(livro=livro, por_tipo=por_tipo)


def rodar_validacao(sem):
    c = _montar(sem)
    if c is None:
        return None
    t = time.time()
    # JEITO ATUAL do app: com a logo achada (carimbo) sai só o carimbo; senão os motores concorrem no seletor
    if c["ac"] is not None:
        import carimbo as CB
        Ja, inf = CB.tirar(c["I"], c["ac"])
        Ma = inf.pop("mascara")
        ta = np.where(Ma > 0, RS.RECUP, 0).astype(np.uint8)
        atual = "carimbo"
    else:
        Ja, rel, cands = RS.restaurar(c["I"], c["M"])
        ta = cands[rel["escolhido"]][1] if rel.get("escolhido") in cands else np.zeros(c["M"].shape, np.uint8)
        atual = rel.get("escolhido") or "nada"
    ta_s = time.time() - t
    Jm, rel_m, cands_m = RS.restaurar(c["I"], c["M"])          # motores antigos (botão "comparar")
    t = time.time()
    m = RM.melhorar(c["I"], c["M"], carimbo=c["ac"], base=(Ja, ta, atual))
    tm = time.time() - t
    if m is not None and m["ganhou"]:
        Jn, nome = m["J"], m["receita"]
    else:
        Jn, nome = Ja, atual
    o = c["J"]
    fora = (cv2.dilate(c["verdade"], MD._ker(4)) == 0).astype(np.uint8)
    return dict(tipo=c["tipo"], nada=TM.psnr(c["I"], o, c["area"]), atual=TM.psnr(Ja, o, c["area"]),
                antigos=TM.psnr(Jm, o, c["area"]), nova=TM.psnr(Jn, o, c["area"]),
                boa_atual=_boa(Ja, o, c["area"]), boa_nova=_boa(Jn, o, c["area"]), boa_antigos=_boa(Jm, o, c["area"]),
                receita=nome, usou_receita=nome != atual, seg_atual=ta_s, seg_receita=tm,
                fora_nova=TM.psnr(Jn, c["I"], fora), fora_atual=TM.psnr(Ja, c["I"], fora), fora_antigos=TM.psnr(Jm, c["I"], fora))


def validar(n, nproc, inicio=100000):
    with _pool(nproc) as pool:
        res = [r for r in pool.imap_unordered(rodar_validacao, range(inicio, inicio + n), chunksize=2) if r]
    tab = {}
    print("%-9s %5s %7s %8s %8s %8s   %s" % ("atacante", "n", "nada", "antigos", "ATUAL", "RECEITA", "extração boa atual→receita · ganhou/perdeu"))
    for tp in ["texto", "logo", "mosaico", "contorno", "sujo", "logo_real", "TODOS"]:
        rr = [r for r in res if tp == "TODOS" or r["tipo"] == tp]
        if not rr:
            continue
        md = lambda k: float(np.median([r[k] for r in rr]))
        mm = lambda k: float(np.mean([r[k] for r in rr]))
        sub = sum(r["nova"] > r["atual"] + 0.1 for r in rr); caiu = sum(r["nova"] < r["atual"] - 0.1 for r in rr)
        tab[tp] = dict(n=len(rr), nada=md("nada"), antigos=md("antigos"), atual=md("atual"), receita=md("nova"),
                       media_atual=mm("atual"), media_receita=mm("nova"), boa_atual=mm("boa_atual"), boa_receita=mm("boa_nova"),
                       boa_antigos=mm("boa_antigos"), subiu=sub, caiu=caiu, usou=sum(r["usou_receita"] for r in rr),
                       seg_receita=md("seg_receita"), mexeu_fora=float(np.mean([r["fora_nova"] < 40 for r in rr])),
                       mexeu_fora_atual=float(np.mean([r["fora_atual"] < 40 for r in rr])),
                       mexeu_fora_antigos=float(np.mean([r["fora_antigos"] < 40 for r in rr])))
        print("%-9s %5d %7.2f %8.2f %8.2f %8.2f   %5.1f%% → %5.1f%% · ↑%d ↓%d (receita usada em %d)" % (
            tp, len(rr), tab[tp]["nada"], tab[tp]["antigos"], tab[tp]["atual"], tab[tp]["receita"],
            100 * tab[tp]["boa_atual"], 100 * tab[tp]["boa_receita"], sub, caiu, tab[tp]["usou"]))
    from collections import Counter
    tab["receitas_usadas"] = Counter(r["receita"] for r in res).most_common(12)
    return tab, res


# ====================================================================== CICLOS (15/11 noite)
# Cada ciclo: cenários NOVOS (sementes nunca usadas) → todas as receitas da população + o jeito atual, com a nota
# verdadeira e as medidas do juiz. Os juízes treinados SÓ nos ciclos anteriores escolhem; a escolha deles é comparada
# com o jeito atual (validação cega a cada ciclo). Depois a população evolui (mutação/cruzamento das que mais ganham).
PASTA_CICLOS = os.environ.get("CIS_CICLOS") or os.path.join(RAIZ, "testes", "ciclos_receitas")


def _prioridade_baixa():
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    except Exception:
        pass


def _ini_ciclo():
    _prioridade_baixa()
    TM.carregar(None)


def medir_um(args):
    """Um cenário: (receita -> [nota, extração boa, medidas]) + o jeito atual + nada. Igual ao app: recorte em volta."""
    sem, pop = args
    c = _montar(sem)
    if c is None:
        return None
    I, Jv, area = c["I"], c["J"], c["area"]
    H, W = I.shape[:2]
    t0 = time.time()
    K = RM.tirar_carimbo(I, c["ac"]) if c["ac"] is not None else None
    M = c["M"] | K["M2"] if K is not None else c["M"]
    caixa = RM.recorte(M, H, W)
    x0, y0, x1, y1 = caixa
    P = RM.preparar(I, M, caixa=caixa, K=K)
    if not P["M"].any():
        return None
    sit = RS.situacao(P["cv"])

    def cheia(Jc):
        J = I.copy()
        J[y0:y1, x0:x1] = Jc
        return J

    def ficha(Jc, tipo):
        J = cheia(Jc)
        return [round(float(TM.psnr(J, Jv, area)), 3), round(_boa(J, Jv, area), 4),
                [round(float(v), 4) for v in RM.medidas(P, Jc, tipo)]]

    # jeito atual do app (mesmo de rodar_validacao)
    if c["ac"] is not None:
        import carimbo as CB
        Ja, inf = CB.tirar(I, c["ac"])
        ta = np.where(inf.pop("mascara") > 0, RS.RECUP, 0).astype(np.uint8)
        atual = "carimbo"
    else:
        Ja, rel, cands = RS.restaurar(I, c["M"])
        ta = cands[rel["escolhido"]][1] if rel.get("escolhido") in cands else np.zeros(c["M"].shape, np.uint8)
        atual = rel.get("escolhido") or "nada"
    out = dict(sem=sem, tipo=c["tipo"], sit=sit, atual_nome=atual,
               nada=ficha(P["img"], np.zeros(P["M"].shape, np.uint8)),
               atual=ficha(Ja[y0:y1, x0:x1], ta[y0:y1, x0:x1]), cands={})
    for rec in pop:
        if rec.startswith("K") and P.get("K") is None:
            continue
        r = RM.aplicar(P, rec)
        if r is None:
            continue
        Jc, tipo, feito = r
        if feito in out["cands"]:
            continue
        out["cands"][feito] = ficha(Jc, tipo)
    out["seg"] = round(time.time() - t0, 1)
    return out


def ler_ciclos(ate=None):
    """Ciclos já medidos: [(n, [cenários])]."""
    if not os.path.isdir(PASTA_CICLOS):
        return []
    out = []
    for f in sorted(os.listdir(PASTA_CICLOS)):
        m = re.fullmatch(r"ciclo_(\d+)\.jsonl", f)
        if m and (ate is None or int(m.group(1)) < ate):
            out.append((int(m.group(1)), [json.loads(l) for l in open(os.path.join(PASTA_CICLOS, f), encoding="utf-8")
                                          if l.strip()]))
    return sorted(out)


def _linhas(cens):
    """Exemplos para o juiz: medidas, medidas da foto sem nada feito, nota, nota de 'nada', id do cenário."""
    X, X0, y, y0, g = [], [], [], [], []
    for i, c in enumerate(cens):
        for v in list(c["cands"].values()) + [c["atual"]]:
            X.append(v[2]); X0.append(c["nada"][2]); y.append(min(60.0, v[0])); y0.append(c["nada"][0]); g.append(i)
    return [np.array(a, np.float32) for a in (X, X0, y, y0)] + [np.array(g)]


def _preds(cens, juiz):
    """Notas do juiz para cada cenário: (nomes das receitas, notas; a última nota é a do jeito atual)."""
    out = []
    for c in cens:
        nomes = list(c["cands"])
        Xs = np.array([c["cands"][k][2] for k in nomes] + [c["atual"][2]], np.float32)
        out.append((nomes, juiz.notas(Xs, np.array(c["nada"][2], np.float32))))
    return out


def politica(cens, preds, margem):
    """O que o app faria: o juiz dá nota a todas as receitas e ao jeito atual; troca só se a receita passar o atual
    por 'margem'. Devolve (nota verdadeira, extração boa, nome escolhido) por cenário."""
    out = []
    for c, (nomes, p) in zip(cens, preds):
        if not nomes:
            out.append((c["atual"][0], c["atual"][1], "atual"))
            continue
        i = int(np.argmax(p[:-1]))
        if p[i] > p[-1] + margem:
            v = c["cands"][nomes[i]]
            out.append((v[0], v[1], nomes[i]))
        else:
            out.append((c["atual"][0], c["atual"][1], "atual"))
    return out


def resumo_politica(cens, esc):
    at = np.array([c["atual"][0] for c in cens]); nv = np.array([e[0] for e in esc])
    ba = np.array([c["atual"][1] for c in cens]); bn = np.array([e[1] for e in esc])
    return dict(n=len(cens), atual_db=round(float(np.mean(at)), 2), nova_db=round(float(np.mean(nv)), 2),
                atual_med=round(float(np.median(at)), 2), nova_med=round(float(np.median(nv)), 2),
                boa_atual=round(float(np.mean(ba)), 3), boa_nova=round(float(np.mean(bn)), 3),
                subiu=int((nv > at + 0.1).sum()), caiu=int((nv < at - 0.1).sum()),
                trocou=int(sum(e[2] != "atual" for e in esc)))


def oraculo(cens):
    """Teto: a melhor receita de cada cenário (precisa da resposta; só para medir quanto o juiz perde)."""
    out = []
    for c in cens:
        tudo = list(c["cands"].items()) + [("atual", c["atual"])]
        k, v = max(tudo, key=lambda kv: kv[1][0])
        out.append((v[0], v[1], k))
    return out


def avaliar_juizes(treino, teste):
    """Treina cada tipo de juiz só no 'treino' e mede no 'teste'. Margem escolhida no próprio treino."""
    Xtr = _linhas(treino)
    res = {}
    orc = oraculo(teste)
    for nome in RM.TIPOS_JUIZ:
        jz = RM.Juiz.treinar(nome, *Xtr)
        amostra = treino[-300:]
        pa = _preds(amostra, jz)
        melhor_m = max([0.0, 0.25, 0.5, 1.0, 2.0], key=lambda m: np.mean([e[0] for e in politica(amostra, pa, m)]))
        esc = politica(teste, _preds(teste, jz), melhor_m)
        r = resumo_politica(teste, esc)
        # acerto do juiz: em quantos cenários escolheu algo a até 0,5 dB da melhor possível
        r["perto_do_teto"] = round(float(np.mean([e[0] >= o[0] - 0.5 for e, o in zip(esc, orc)])), 3)
        r["margem"] = melhor_m
        r["por_tipo"] = {}
        for tp in ["texto", "logo", "mosaico", "contorno", "sujo"]:
            ii = [i for i, c in enumerate(teste) if c["tipo"] == tp]
            if ii:
                r["por_tipo"][tp] = resumo_politica([teste[i] for i in ii], [esc[i] for i in ii])
        res[nome] = r
    res["_teto"] = resumo_politica(teste, orc)
    return res


def evoluir(cens, pop, rng, n_novos=18, manter=34):
    """Nova população: ficam as receitas que mais vezes chegam perto do teto (e as que ganham do jeito atual);
    entram mutações e cruzamentos das melhores. As simples e o carimbo sempre ficam."""
    pts = defaultdict(float); ganho = defaultdict(list)
    # (Opus 24/11) régua do olho: compara pela fração boa (índice 1 da ficha) em pontos %, não por dB (índice 0)
    olho = os.environ.get("CIS_REGUA_OLHO") == "1"
    ix, esc, tol = (1, 100.0, 1.0) if olho else (0, 1.0, 0.5)
    for c in cens:
        if not c["cands"]:
            continue
        top = max(v[ix] * esc for v in c["cands"].values())
        for k, v in c["cands"].items():
            ganho[k].append(v[ix] * esc - c["atual"][ix] * esc)
            if v[ix] * esc >= top - tol:
                pts[k] += 1.0
    nota = {k: pts[k] + (0.05 if olho else 0.2) * max(0.0, float(np.mean(ganho[k]))) for k in ganho}
    ordem = sorted(nota, key=lambda k: -nota[k])
    vivos = list(dict.fromkeys(ordem[:manter] + SIMPLES + ["K:m>K:r"]))
    novos, tent = [], 0
    while len(novos) < n_novos and tent < 500:
        tent += 1
        a = rng.choice(ordem[:12]); b = rng.choice(ordem[:manter])
        c = _mutar(a, rng) if rng.random() < 0.55 else _cruzar(a, b, rng)
        if c and c not in vivos and c not in novos and c not in pop:
            novos.append(c)
    return vivos + novos, ordem[:12]


def pop_inicial():
    lv = RM.livro()
    pop = []
    for rr in (lv.get("por_situacao") or {}).values():
        pop += [r["receita"] for r in rr]
    pop += [r["receita"] for r in lv.get("geral") or []]
    # as melhores por atacante na busca de 15/11 (bancada/busca.json)
    pop += SEMENTES + ["C:o", "F:o", "G:m>G:r", "O:r>C:r>C:r", "F:m>C:r", "P:o>C:m>C:r", "C:m>T:o>C:r>N:o"]
    return list(dict.fromkeys(pop))


def ciclos(n_ciclos, por_ciclo, nproc, parar_apos=2):
    _prioridade_baixa()
    os.makedirs(PASTA_CICLOS, exist_ok=True)
    rng = random.Random(1511)
    feitos = ler_ciclos()
    arq_pop = os.path.join(PASTA_CICLOS, "populacao.json")
    arq_hist = os.path.join(PASTA_CICLOS, "historico.json")
    pop = json.load(open(arq_pop, encoding="utf-8")) if os.path.isfile(arq_pop) else pop_inicial()
    hist = json.load(open(arq_hist, encoding="utf-8")) if os.path.isfile(arq_hist) else []
    sem_subir = 0
    melhor_ganho = max([h["ganho_melhor_juiz"] for h in hist if "ganho_melhor_juiz" in h], default=-99)
    with Pool(nproc, initializer=_ini_ciclo) as pool:
        for k in range(len(feitos), len(feitos) + n_ciclos):
            t0 = time.time()
            ini = 200000 + 1000 * k                   # sementes nunca vistas (busca: 0..599, validar: 100000+)
            args = [(s, pop) for s in range(ini, ini + por_ciclo)]
            cens = sorted([r for r in pool.imap_unordered(medir_um, args, chunksize=1) if r], key=lambda c: c["sem"])
            with open(os.path.join(PASTA_CICLOS, "ciclo_%02d.jsonl" % k), "w", encoding="utf-8") as fh:
                for c in cens:
                    fh.write(json.dumps(c, ensure_ascii=False) + "\n")
            antes = [c for _, cc in ler_ciclos(ate=k) for c in cc]
            reg = dict(ciclo=k, cenarios=len(cens), receitas=len(pop), segundos=round(time.time() - t0))
            if len(antes) >= 60:
                av = avaliar_juizes(antes, cens)
                reg["juizes"] = av
                vivos = {n: v for n, v in av.items() if not n.startswith("_")}
                bj = max(vivos, key=lambda n: vivos[n]["nova_db"] - vivos[n]["atual_db"])
                reg["melhor_juiz"] = bj
                reg["ganho_melhor_juiz"] = round(vivos[bj]["nova_db"] - vivos[bj]["atual_db"], 2)
                if reg["ganho_melhor_juiz"] > melhor_ganho + 0.1:
                    melhor_ganho = reg["ganho_melhor_juiz"]
                    sem_subir = 0
                else:
                    sem_subir += 1
            pop, top = evoluir(cens, pop, rng)
            reg["top"] = top
            hist.append(reg)
            json.dump(pop, open(arq_pop, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            json.dump(hist, open(arq_hist, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            linha = "ciclo %d: %d cenários, %d receitas, %.0fs" % (k, len(cens), reg["receitas"], reg["segundos"])
            if "juizes" in reg:
                tt = reg["juizes"]["_teto"]
                linha += " · atual %.2f dB · teto %.2f · " % (tt["atual_db"], tt["nova_db"]) + " · ".join(
                    "%s %.2f (perto do teto %d%%, ↑%d ↓%d)" % (n, v["nova_db"], 100 * v["perto_do_teto"], v["subiu"], v["caiu"])
                    for n, v in reg["juizes"].items() if not n.startswith("_"))
            print(linha, "· top:", ", ".join(top[:5]), flush=True)
            if sem_subir >= parar_apos:
                print("PAROU: o ganho na validação cega não subiu em %d ciclos seguidos" % parar_apos, flush=True)
                break
    return hist


# ====================================================================== JUIZ DA RÉGUA DO OLHO (Opus 24/11)
def ciclos_do_motor_atual():
    """Cenários dos ciclos medidos com o carimbo.py de AGORA (o ciclo começou depois que o motor foi instalado: o
    arquivo do ciclo anterior é mais novo que o carimbo.py). Ciclos de motor antigo não servem: o 'atual' mudou."""
    import carimbo as CB
    t_motor = os.path.getmtime(CB.__file__)
    cc = ler_ciclos()
    if not os.path.isdir(PASTA_CICLOS):
        return []
    mt = {k: os.path.getmtime(os.path.join(PASTA_CICLOS, "ciclo_%02d.jsonl" % k)) for k, _ in cc}
    return [c for k, cens in cc if mt.get(k - 1, 0) > t_motor for c in cens]


def treinar_juiz_olho(cens=None, minimo=400, arq=None):
    """Juiz da régua do olho (receitas_marca.JuizOlho) a partir dos ciclos do motor atual: exemplo = (medidas do
    resultado da receita, medidas do resultado do motor) -> ganho na régua do olho sobre o motor. Vizinhos e margem
    escolhidos por validação cruzada (por cenário). Só grava com 'minimo' cenários; senão fica o juiz que já existe.
    Devolve o resumo (ou None)."""
    if os.environ.get("CIS_REGUA_OLHO") != "1":
        return None                       # a nota 'boa' dos ciclos só é a régua do olho com CIS_REGUA_OLHO=1
    cens = ciclos_do_motor_atual() if cens is None else cens
    cens = [c for c in cens if c.get("cands")]
    if len(cens) < minimo:
        return None
    rows = [(i, RM._feat_olho(v[2], c["atual"][2]), v[1] - c["atual"][1]) for i, c in enumerate(cens) for v in c["cands"].values()]
    g = np.array([r[0] for r in rows]); X = np.stack([r[1] for r in rows]); y = np.array([r[2] for r in rows], np.float32)
    parte = np.random.default_rng(24).integers(0, 5, len(cens))
    melhor = None
    for viz in (8, 16, 32):
        for margem in (0.0, 0.01, 0.02, 0.04, 0.08):
            tot = 0.0
            for k in range(5):
                tr = parte[g] != k
                jz = RM.JuizOlho(X[tr], y[tr], viz, margem)
                for i in np.nonzero(parte == k)[0]:
                    m = g == i
                    p = jz.ganhos(X[m][:, :RM.N_MEDIDAS], np.array(cens[i]["atual"][2], np.float32))
                    j = int(np.argmax(p))
                    tot += float(y[m][j]) if p[j] > margem else 0.0
            ganho = tot / len(cens)
            if melhor is None or ganho > melhor[0]:
                melhor = (ganho, viz, margem)
    # só fica o que sobe: o juiz que já existe é medido nos mesmos cenários; o novo só entra se ganhar dele
    velho = RM.JuizOlho.carregar(arq)
    if velho is not None:
        tot = 0.0
        for i in range(len(cens)):
            m = g == i
            p = velho.ganhos(X[m][:, :RM.N_MEDIDAS], np.array(cens[i]["atual"][2], np.float32))
            j = int(np.argmax(p))
            tot += float(y[m][j]) if p[j] > velho.margem else 0.0
        if tot / len(cens) >= melhor[0] - 0.002:
            return dict(ficou="o juiz que já existe", ganho_existente=round(tot / len(cens), 4), ganho_novo_cv=round(melhor[0], 4))
    jz = RM.JuizOlho(X, y, melhor[1], melhor[2], dict(cenarios=len(cens), ganho_cv=round(melhor[0], 4),
                                                      origem="ciclos do motor atual", quando=time.strftime("%Y-%m-%d %H:%M")))
    if melhor[0] <= 0:
        jz.margem = 9.0                   # nenhuma margem ganhou do motor na validação: o motor sempre fica
    jz.gravar(arq)
    return jz.extra


def main():
    a = sys.argv[1:]
    nproc = int(a[a.index("--proc") + 1]) if "--proc" in a else 2
    TM.carregar(None)
    if a and a[0] == "buscar":
        g = int(a[1]) if len(a) > 1 else 8
        n = int(a[2]) if len(a) > 2 else 150
        r = buscar(g, n, nproc)
        print(json.dumps(r["livro"]["geral"], ensure_ascii=False, indent=1))
        if "--json" in a:
            json.dump(r, open(a[a.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif a and a[0] == "validar":
        n = int(a[1]) if len(a) > 1 else 500
        tab, res = validar(n, nproc)
        print(json.dumps(tab["receitas_usadas"], ensure_ascii=False))
        if "--json" in a:
            json.dump(dict(tabela=tab, casos=res), open(a[a.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif a and a[0] == "juiz_olho":
        os.environ["CIS_REGUA_OLHO"] = "1"
        print(treinar_juiz_olho(minimo=int(a[1]) if len(a) > 1 else 400))
    elif a and a[0] == "ciclos":
        n = int(a[1]) if len(a) > 1 else 6
        por = int(a[2]) if len(a) > 2 else 100
        ciclos(n, por, nproc)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
