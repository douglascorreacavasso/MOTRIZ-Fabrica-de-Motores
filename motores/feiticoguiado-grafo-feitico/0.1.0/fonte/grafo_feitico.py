# -*- coding: utf-8 -*-
"""Grafo de experiência do Feitiço Guiado no contrato GEP V1: E:\\NERAEL_GEP\\feitico.gep.sqlite (Claude, 01/12/2026).
Nós: tijolos, núcleos, vozes, fundos, categorias, horas, sensações, efeito.bom/efeito.ruim e as fases entrada→núcleo→saída.
Arestas só dos tipos do contrato (causa, coativacao, parte_de, antes_de, similar_a, variavel_de). Episódios: cada geração (uso_programa) e cada prática
(feedback do doug, pela nota calculada). Pessoa: nunca entra (só o apelido pessoa_N, e nem esse é gravado aqui). O programa NUNCA escreve no cérebro.
Estrutura (semear) é origem claude_infraestrutura: não é aprendizado. Pesos só mudam por episódio com feedback."""
from __future__ import annotations
import hashlib
import json
import os
import re
import sys
import time

CONTRATO = r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS"
if CONTRATO not in sys.path:
    sys.path.insert(0, CONTRATO)
from gep import GEP  # noqa: E402

CAMINHO = os.environ.get("FEITICO_GEP") or r"E:\NERAEL_GEP\feitico.gep.sqlite"
INFRA = "claude_infraestrutura"


def abrir(caminho=None):
    return GEP("feitico", caminho or CAMINHO, versao_programa="V2", autor="feitico_v2")


def _slug(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9_.\-]+", "_", t).strip("_")[:100] or "x"


def _sha(t):
    return hashlib.sha256((t or "").encode("utf-8")).hexdigest()


def _neutro(categoria, ident):
    """Texto de entrada do episódio SEM título nem caminho (o título de um áudio pode ter nome de pessoa): só categoria e um código."""
    return "%s · %s" % ((categoria or "sem categoria")[:60], _sha(str(ident))[:12])


def _meta_get(g, k):
    r = g.con.execute("SELECT valor FROM gep_meta WHERE chave=?", (k,)).fetchone()
    return r[0] if r else None


def _meta_set(g, k, v):
    g.con.execute("INSERT OR REPLACE INTO gep_meta VALUES(?,?)", (k, v))
    g._commit()


def _no(g, nome, texto, tipo, camada, fatos=None, origem=INFRA):
    return g.no(nome, str(texto)[:300], tipo=tipo, camada=camada, fatos=fatos or {}, origem=origem)


def semear(g, entradas=(), saidas=(), sono=(), nucleos=(), vozes=(), fundos=(), categorias=()):
    """Cria a estrutura (idempotente). entradas/saidas/sono: lista de textos; nucleos: dicts de tijolos.nucleos();
    vozes: dicts {id, rotulo, tipo}; fundos: {id: rótulo}; categorias: lista de {id, rotulo}."""
    with g.lote():
        fe = _no(g, "fase_entrada", "fase de entrada (relaxar)", "conceito", "fases")
        fn = _no(g, "fase_nucleo", "fase do núcleo (a técnica)", "conceito", "fases")
        fs = _no(g, "fase_saida", "fase de saída (voltar ou dormir)", "conceito", "fases")
        g.aresta(fe, fn, "antes_de", 1.0, origem=INFRA)
        g.aresta(fn, fs, "antes_de", 1.0, origem=INFRA)
        for prefixo, lista, fase in (("tij.entrada", entradas, fe), ("tij.saida", saidas, fs), ("tij.sono", sono, fs)):
            for i, t in enumerate(lista):
                n = _no(g, "%s.%02d" % (prefixo, i), "%s %02d: %s" % (prefixo.split(".")[1], i, t.strip().split("\n")[0][:80]), "procedimento", "tijolos",
                        {"sha256": _sha(t)})
                g.aresta(n, fase, "parte_de", 1.0, origem=INFRA)
        por_fonte = {}
        for nc in nucleos:
            n = _no(g, "tij.nucleo." + nc["id"], nc["tecnica"][:200], "procedimento", "tijolos", {"fonte": nc["fonte"][:200], "grupo": nc["grupo"], "sha256": _sha(nc["nucleo"])})
            g.aresta(n, fn, "parte_de", 1.0, origem=INFRA)
            por_fonte.setdefault(nc["fonte"], []).append(n)
        for lst in por_fonte.values():                          # técnicas do mesmo livro se parecem (ligação em cadeia, sem explodir o grafo)
            for a, b in zip(lst, lst[1:]):
                g.aresta(a, b, "similar_a", 0.3, origem=INFRA)
        for v in vozes:
            _no(g, "voz." + v["id"], v["rotulo"][:200], "entidade", "vozes", {"tipo": v.get("tipo", "")})
        for k, r in dict(fundos).items():
            _no(g, "fundo." + k, r[:200], "entidade", "fundos")
        for c in categorias:
            _no(g, "cat." + _slug(c["rotulo"]), c["rotulo"][:200], "conceito", "categorias", {"id_fixo": c["id"]})
        for h in range(24):
            _no(g, "hora.%02dh" % h, "prática às %02d horas" % h, "estado", "momentos")
        _no(g, "efeito.bom", "a prática foi bem", "estado", "efeitos")
        _no(g, "efeito.ruim", "a prática foi mal", "estado", "efeitos")
        _no(g, "mixagem", "mixagem do áudio (variáveis de som)", "procedimento", "mixagem")
    return resumo(g)


def _garantir(g, nome, texto, tipo, camada, origem="uso_programa"):
    return g.no(nome, texto[:300], tipo=tipo, camada=camada, origem=origem)


def _nos_da_pratica_ou_geracao(g, tijolos, voz, fundo, categoria, hora):
    nos = []
    t = tijolos or {}
    for papel in ("entrada", "nucleo", "saida"):
        if t.get(papel):
            nos.append(_garantir(g, t[papel], t[papel], "procedimento", "tijolos"))
    if voz:
        nos.append(_garantir(g, "voz." + voz, voz, "entidade", "vozes"))
    if fundo:
        nos.append(_garantir(g, "fundo." + fundo, fundo, "entidade", "fundos"))
    if categoria:
        nos.append(_garantir(g, "cat." + _slug(categoria), categoria, "conceito", "categorias"))
    if hora is not None:
        nos.append(_garantir(g, "hora.%02dh" % int(hora), "prática às %02d horas" % int(hora), "estado", "momentos"))
    return nos


def registrar_geracao(g, item):
    """Um episódio por áudio gerado (uso_programa) + as variáveis de som. Idempotente pelo id do áudio."""
    chave = "ger:" + item["id"]
    if _meta_get(g, chave):
        return _meta_get(g, chave)
    nos = _nos_da_pratica_ou_geracao(g, item.get("tijolos"), item.get("voz"), item.get("fundo"), item.get("categoria"),
                                     (item.get("criado") or "")[11:13] or None)
    mix = g.no("mixagem", "mixagem do áudio (variáveis de som)", tipo="procedimento", camada="mixagem", origem=INFRA)
    m = item.get("medidas") or {}
    for nome, val, lo, hi, un in (("velocidade_fala", item.get("velocidade"), 60, 200, "ppm"), ("pausa_entre", item.get("pausa_entre"), 0, 10, "s"),
                                  ("nivel_fundo_ducking", m.get("ducking_db_medido"), 0, 12, "dB"), ("volume_final", m.get("lufs_arquivo", m.get("lufs")), -30, -5, "LUFS")):
        if val is not None:
            g.variavel(nome, float(val), lo, hi, un, de=mix)
    ep = g.episodio(entrada=_neutro(item.get("categoria"), item["id"]), nos=nos, origem="uso_programa")   # sem título e sem caminho: nome de pessoa nunca entra
    _meta_set(g, chave, ep)
    return ep


def _sens(g, texto):
    return g.no("sens." + _slug(texto), texto, tipo="estado", camada="sensacoes", origem="douglas_feedback")


def _momento(p):
    fr = (p.get("tijolos") or {}).get("fracoes")
    pos = p.get("posicao_frac")
    t = p.get("tijolos") or {}
    if pos is None or not fr:
        return None
    if pos < fr[0] and t.get("entrada"):
        return t["entrada"]
    if pos < fr[1] and t.get("nucleo"):
        return t["nucleo"]
    return t.get("saida")


def registrar_pratica(g, p, nota):
    """p: prática juntada (diario.praticas). nota: diario.nota_calculada(p) (None = não muda peso). Devolve id do episódio ou None se ainda não está completa.
    Completa = voltou ao corpo, ou tem ficha (preenchida ou pulada). Idempotente."""
    chave = "pr:" + p["pratica"]
    if _meta_get(g, chave):
        return _meta_get(g, chave)
    f = p.get("ficha")
    if not (p.get("voltou_ao_corpo") or f):
        return None
    if p.get("voltou_ao_corpo"):
        alvo = _momento(p)
        nos = []
        if alvo:
            nos.append(_garantir(g, alvo, alvo, "procedimento", "tijolos"))
        nos += [_sens(g, "voltei ao corpo"), g.no("efeito.ruim", "a prática foi mal", tipo="estado", camada="efeitos", origem=INFRA)]
        ep = g.episodio(entrada=_neutro(p.get("categoria"), p["pratica"]), nos=nos, origem="douglas_feedback")
        g.feedback(ep, 0.0, "apertou 'Voltar ao corpo agora' no momento deste tijolo", origem="douglas_feedback")
        if alvo:
            g.aresta(nos[0], nos[-1], "causa", 0.1, origem="douglas_feedback")
        _meta_set(g, chave, ep)
        return ep
    base = _nos_da_pratica_ou_geracao(g, p.get("tijolos"), p.get("voz"), p.get("fundo"), p.get("categoria"), p.get("hora"))
    if f.get("pulou") or nota is None and not f.get("adormeci"):
        ep = g.episodio(entrada=_neutro(p.get("categoria"), p["pratica"]), nos=base, origem="uso_programa")          # só registra que ouviu: sem nota, sem peso
    elif f.get("adormeci"):
        ep = g.episodio(entrada=_neutro(p.get("categoria"), p["pratica"]), nos=base + [_sens(g, "adormeci")], origem="uso_programa")   # estado, não falha: sem nota
    else:
        sens = [_sens(g, s) for s in (f.get("emocoes") or []) + (f.get("corpo") or []) if s and "nada em especial" not in s.lower()]
        if f.get("incomodo"):
            sens.append(_sens(g, "incomodo"))
        efeito = g.no("efeito.bom" if nota >= 0.5 else "efeito.ruim", "a prática foi " + ("bem" if nota >= 0.5 else "mal"), tipo="estado", camada="efeitos", origem=INFRA)
        ep = g.episodio(entrada=_neutro(p.get("categoria"), p["pratica"]), nos=base + sens + [efeito], origem="douglas_feedback")
        g.feedback(ep, float(nota), ("nitidez %s" % f.get("nitidez")) + ("; incomodou" if f.get("incomodo") else ""), origem="douglas_feedback")
        for tij in [n for n in base if ":tij." in n]:
            g.aresta(tij, efeito, "causa", 0.1, origem="douglas_feedback")
    _meta_set(g, chave, ep)
    return ep


def sincronizar(g, praticas, nota_fn):
    novos = 0
    for p in praticas:
        if _meta_get(g, "pr:" + p["pratica"]) is None and registrar_pratica(g, p, nota_fn(p)):
            novos += 1
    return novos


def resumo(g):
    c = lambda t: g.con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
    por = dict(g.con.execute("SELECT origem, COUNT(*) FROM gep_episodios GROUP BY origem").fetchall())
    return {"nos": c("gep_nos"), "arestas": c("gep_arestas"), "variaveis": c("gep_variaveis"), "episodios": c("gep_episodios"),
            "episodios_por_origem": por, "arquivo": g.con.execute("PRAGMA database_list").fetchone()[2]}


def validar(caminho=None):
    """Roda o validador oficial do contrato. Devolve (passou, erros, avisos, contagens)."""
    import validar_gep as V
    d = V.carregar(caminho or CAMINHO)
    erros, avisos = V.validar(d)
    return (not erros), erros, avisos, {"nos": len(d["nos"]), "arestas": len(d["arestas"]), "episodios": len(d["episodios"])}
