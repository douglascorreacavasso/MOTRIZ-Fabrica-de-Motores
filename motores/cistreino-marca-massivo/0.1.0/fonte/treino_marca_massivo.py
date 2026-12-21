# -*- coding: utf-8 -*-
"""TREINO MASSIVO da remoção de marca d'água do CIS (Claude, 22/11/2026; infraestrutura). Pedido do doug:
"treina, ensina, testa, arruma... até 3 milhões de testes, remoção de marca d'água com 100% de ênfase".

Dados com resposta conhecida: fotos LIMPAS do doug (Downloads\\DESAFIO IMAGENS + entradas do CIS) com marcas postas por
este programa (texto, logo, mosaico, contorno, sujo e a logo REAL das fotos do Titanic, repetida em grade, com cópias
cortadas na borda). Como a foto limpa é conhecida, a nota é exata (PSNR e "extração boa" só na área da marca).

Ciclo (repete até o orçamento de testes; 1 teste = 1 receita num cenário):
  1. TESTA  -> ciclos de testar_receitas_marca: cenários NUNCA vistos, toda a população de receitas, juízes às cegas;
  2. ENSINA -> a população evolui (troca ordem, repete passo, cruza receitas, variáveis);
  3. TREINA -> a cada RODADA_BUSCA ciclos, busca nova a partir das melhores e grava livro + juiz do app;
  4. ARRUMA -> valida nos 300 cenários fixos de prova (sementes 900000+). SÓ FICA O QUE SOBE: se o app piorou na prova,
     o livro e o juiz anteriores voltam.
No fim (ou a cada validação): galeria das 300 provas (com marca | CIS | original) + as fotos reais do Titanic,
na pasta Downloads\\Feedbacks, com nota/voz/salvar arquivo.

Retoma sozinho (estado em testes\\treino_massivo\\estado.json). Escreve FIM.txt quando acaba.
Uso: python -X utf8 ferramentas\\treino_marca_massivo.py [--orcamento 3000000] [--por-ciclo 200] [--proc 2] [--so-galeria]
"""
import argparse
import html
import json
import os
import shutil
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from caminhos_cis import SAIDAS  # noqa: E402
os.chdir(RAIZ)
PASTA = os.path.join(RAIZ, "testes", "treino_massivo")
os.makedirs(PASTA, exist_ok=True)
os.environ.setdefault("CIS_CICLOS", os.path.join(PASTA, "ciclos"))
os.environ.setdefault("CIS_MARCA_LOGO_REAL", os.path.join(RAIZ, "aprendizado", "marca_treino", "logo_real_escadaria.npz"))
os.environ.setdefault("CIS_FOTOS_LIMPAS", r"C:\Users\Douglas\Downloads\DESAFIO IMAGENS")
# (01/12, pedido do doug: uma pasta só do CIS em Feedbacks, com subpastas "marca d'água" e "461 sites")
FEEDBACKS = r"C:\Users\Douglas\Downloads\Feedbacks\01 CIS\marca d'água\galeria"
PROVA_INI, PROVA_N = 900000, 300
RODADA_BUSCA = 5          # ciclos entre uma busca (que grava o livro do app) e a próxima

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import testar_receitas_marca as TRM  # noqa: E402
import testar_marca_dagua as TM  # noqa: E402
import receitas_marca as RM  # noqa: E402


def gravar_img(arq, im, params=None):
    """(01/12) grava JPEG/PNG em caminho com acento: o cv2.imwrite falha calado em "marca d'água" no Windows."""
    ok, buf = cv2.imencode(os.path.splitext(arq)[1] or ".jpg", im, params or [])
    if ok:
        buf.tofile(arq)
    return ok

ARQ_ESTADO = os.path.join(PASTA, "estado.json")
ARQ_LOG = os.path.join(PASTA, "PROGRESSO.md")


def estado():
    try:
        return json.load(open(ARQ_ESTADO, encoding="utf-8"))
    except Exception:
        return dict(testes=0, ciclos=0, rodadas=[], antes=None, melhor=None, criado=time.strftime("%Y-%m-%d %H:%M"))


def gravar(e):
    tmp = ARQ_ESTADO + ".tmp"
    json.dump(e, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ_ESTADO)
    linhas = ["# Treino massivo da marca d'água (CIS)", "", f"Atualizado {time.strftime('%d/%m %H:%M')}. Testes feitos: **{e['testes']:,}** de "
              f"{e.get('orcamento', 0):,} · ciclos: {e['ciclos']}.".replace(",", "."), ""]
    if e.get("antes"):
        a = e["antes"]
        linhas.append(f"Prova (300 cenários fixos, nunca usados no treino) ANTES: extração boa {100 * a['boa']:.1f}% · {a['db']:.2f} dB "
                      f"· logo real (Titanic) {100 * a.get('boa_logo_real', 0):.1f}%")
    for r in e["rodadas"][-12:]:
        linhas.append(f"- {r['quando']}: prova {100 * r['boa']:.1f}% · {r['db']:.2f} dB · logo real {100 * r.get('boa_logo_real', 0):.1f}% · "
                      f"{'FICOU' if r['ficou'] else 'voltou o anterior'} ({r.get('motivo', 'subiu' if r['ficou'] else 'não subiu')})")
    if e.get("pesos_foco"):
        linhas += ["", "Foco do treino agora (quanto cada tipo de marca aparece; o mais fraco aparece mais): " +
                   " · ".join(f"{t} {100 * v:.0f}%" for t, v in sorted(e["pesos_foco"].items(), key=lambda x: -x[1]))]
    if e.get("notas_doug"):
        linhas.append("Suas notas na galeria que já entram no treino: " + " · ".join(
            f"{t}: {v['reprovados']} com problema, {v['aprovados']} boas" for t, v in e["notas_doug"].items()))
    open(ARQ_LOG, "w", encoding="utf-8").write("\n".join(linhas) + "\n")


def prova(nproc):
    tab, res = TRM.validar(PROVA_N, nproc, inicio=PROVA_INI)
    t = tab.get("TODOS", {})
    lr = tab.get("logo_real", {})
    return dict(boa=float(t.get("boa_receita", 0)), db=float(t.get("media_receita", 0)), boa_atual_motor=float(t.get("boa_atual", 0)),
                boa_logo_real=float(lr.get("boa_receita", 0)), db_logo_real=float(lr.get("media_receita", 0)),
                por_tipo={k: dict(boa=round(v["boa_receita"], 4), db=round(v["media_receita"], 2)) for k, v in tab.items() if isinstance(v, dict) and "boa_receita" in v},
                quando=time.strftime("%Y-%m-%d %H:%M"))


def _arqs_app():
    """Arquivos do app que o treino grava e devolve: livro, juiz por dB e (24/11) o juiz da régua do olho."""
    out = [os.path.join(RAIZ, "aprendizado", "marca_receitas.json"), RM.ARQ_JUIZ]
    if hasattr(RM, "ARQ_JUIZ_OLHO"):
        out.append(RM.ARQ_JUIZ_OLHO)
    return out


def guardar_app(dst):
    os.makedirs(dst, exist_ok=True)
    for a in _arqs_app():
        if os.path.isfile(a):
            shutil.copy2(a, os.path.join(dst, os.path.basename(a)))


def voltar_app(src):
    for a in _arqs_app():
        b = os.path.join(src, os.path.basename(a))
        if os.path.isfile(b):
            shutil.copy2(b, a)


# ------------------------------------------------------------------ galeria
def _cena_imagens(sem):
    if not TM.FOTOS:
        # (Opus 30/11, rodada 8) a galeria montava as provas sem carregar as fotos (só textura sintética), e a prova de
        # verdade (validar) usa as fotos: agora a galeria mostra os MESMOS cenários que a prova mede
        TM.carregar(None)
    c = TRM._montar(sem)
    if c is None:
        return None
    import carimbo as CB
    import restaurador as RS
    if c["ac"] is not None:
        Ja, _ = CB.tirar(c["I"], c["ac"])
        atual = "carimbo"
    else:
        Ja, rel, _ = RS.restaurar(c["I"], c["M"])
        atual = rel.get("escolhido") or "nada"
    m = RM.melhorar(c["I"], c["M"], carimbo=c["ac"], base=(Ja, np.zeros(c["M"].shape, np.uint8), atual))
    J = m["J"] if (m is not None and m.get("ganhou")) else Ja
    return dict(tipo=c["tipo"], I=c["I"], J=J, O=c["J"], db=TM.psnr(J, c["J"], c["area"]), boa=TRM._boa(J, c["J"], c["area"]),
                receita=m["receita"] if (m is not None and m.get("ganhou")) else atual)


def _reais():
    """Fotos REAIS do doug com marca (sessões da marca d'água que têm carimbo): tira com o carimbo guardado."""
    import carimbo as CB
    out = []
    base = os.path.join(SAIDAS, "_marca")
    for d in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        p = os.path.join(base, d)
        for f in sorted(os.listdir(p)):
            if f.endswith("_carimbo.npz"):
                idx = f.split("_")[0]
                im = cv2.imread(os.path.join(p, idx + ".png"))
                if im is None:
                    continue
                try:
                    J, _ = CB.tirar(im, CB.carregar(os.path.join(p, f)))
                    out.append(dict(nome=f"{d}/{idx}", I=im, J=J))
                except Exception as ex:
                    print("real falhou", d, ex)
    return out


def galeria(n=PROVA_N, rotulo=""):
    os.makedirs(os.path.join(FEEDBACKS, "img"), exist_ok=True)
    itens = []
    for r in _reais():
        k = len(itens) + 1
        lado = 520 / max(r["I"].shape[:2])
        a = cv2.resize(np.hstack([r["I"], r["J"]]), None, fx=lado, fy=lado, interpolation=cv2.INTER_AREA)
        gravar_img(os.path.join(FEEDBACKS, "img", f"{k:03d}.jpg"), a, [cv2.IMWRITE_JPEG_QUALITY, 86])
        itens.append(dict(n=k, titulo=f"Foto real {r['nome']} (sem gabarito)", sub="esquerda: com marca · direita: o CIS tirou", img=f"img/{k:03d}.jpg"))
    for s in range(PROVA_INI, PROVA_INI + n):
        c = _cena_imagens(s)
        if c is None:
            continue
        k = len(itens) + 1
        gravar_img(os.path.join(FEEDBACKS, "img", f"{k:03d}.jpg"), np.hstack([c["I"], c["J"], c["O"]]), [cv2.IMWRITE_JPEG_QUALITY, 86])
        itens.append(dict(n=k, titulo=f"Prova {s} · marca: {c['tipo']}", img=f"img/{k:03d}.jpg",
                          sub=f"com marca · o CIS tirou ({html.escape(c['receita'])}) · original — {c['db']:.1f} dB, extração boa {100 * c['boa']:.0f}%"))
    escrever_html(itens, rotulo)
    return len(itens)


FBP_JS = r"C:\Users\Douglas\Downloads\Feedbacks\_montar\feedback_padrao.js"
ETIQUETAS_MARCA = ["sobrou marca", "fantasma/contorno", "borrão", "mancha escura", "mexeu fora da marca", "cor errada", "textura falsa",
                   "emenda", "cópia cortada na borda", "ficou perfeito"]


LEG_REAL = ["1 · COM a marca (foto que chegou)", "2 · SEM a marca (o que o CIS fez)"]
LEG_PROVA = ["1 · COM a marca (posta de propósito)", "2 · o CIS TIROU (resultado a julgar)", "3 · ORIGINAL sem marca (gabarito)"]


def legenda_colunas(sub):
    cols = LEG_REAL if sub.startswith("esquerda:") else LEG_PROVA
    return ('<div class="leg" style="display:grid;grid-template-columns:repeat(%d,1fr);gap:4px;margin:0 0 4px">%s</div>'
            % (len(cols), "".join('<span style="background:%s;color:#fff;border-radius:6px;padding:3px 6px;font-size:14px;font-weight:600;text-align:center">%s</span>'
                                  % (("#8a5a2b", "#2f6f4f", "#3b5b8c")[i], html.escape(c)) for i, c in enumerate(cols))))


def escrever_html(itens, rotulo, arquivo="GALERIA_AVAL.html"):
    """Galeria simples: cada trio (com marca | o CIS tirou | original) é UM item. O aval é o FEEDBACK PADRÃO do doug
    (Feedbacks/_montar/feedback_padrao.js: ✅/❌/🟡, etiquetas, caixa de texto, 🎤 falar, salvar), embutido aqui para
    continuar valendo quando a galeria é refeita (ANTES e DEPOIS do treino)."""
    # (30/11, doug: "faltou um índice de legenda, estou chutando qual é qual") cada coluna da imagem com o nome em cima
    # (06/12, rodada 10) item pode ter uma 2ª imagem (img2) com a própria legenda (leg2) e um texto (txt2): o RISQUINHO
    # medido antes/depois do acabamento e onde o acabamento mexeu
    def _extra(it):
        if not it.get("img2"):
            return ""
        cols = it.get("leg2") or []
        leg = ('<div class="leg" style="display:grid;grid-template-columns:repeat(%d,1fr);gap:4px;margin:8px 0 4px">%s</div>'
               % (len(cols), "".join('<span style="background:%s;color:#fff;border-radius:6px;padding:3px 6px;font-size:14px;font-weight:600;text-align:center">%s</span>'
                                     % (("#6b4f8a", "#8a3b3b", "#2f5f6f")[i % 3], html.escape(c)) for i, c in enumerate(cols)))) if cols else ""
        txt = '<div class="sub" style="margin-top:6px">%s</div>' % it["txt2"] if it.get("txt2") else ""
        return '%s%s<img loading="lazy" src="%s" alt="">' % (txt, leg, it["img2"])
    cards = "\n".join('<div class="it"><h3>%d. %s</h3><div class="sub">%s</div>%s<img loading="lazy" src="%s" alt="">%s</div>'
                      % (it["n"], html.escape(it["titulo"]), it["sub"], legenda_colunas(it["sub"]), it["img"], _extra(it)) for it in itens)
    try:
        js = open(FBP_JS, encoding="utf-8").read().replace("</script", "<\\/script")
        cfg = json.dumps(dict(seletor=".it", etiquetas=ETIQUETAS_MARCA), ensure_ascii=False)
        bloco = "\n<!-- FBP-INICIO -->\n<script>window.FBP_CFG=%s;</script>\n<script>\n%s\n</script>\n<!-- FBP-FIM -->\n" % (cfg, js)
        try:   # (01/12, doug) toda página de feedback tem 🎤 Falar + 📍 marcar ponto (componente único, Feedbacks\_montar\feedback_voz.js)
            sys.path.insert(0, os.path.dirname(FBP_JS))
            import injetar_voz
            bloco += injetar_voz.bloco()
        except Exception as ex:
            print("componente de voz não entrou na galeria:", ex, flush=True)
    except OSError:
        bloco = "<p>(bloco de feedback não encontrado em %s)</p>" % html.escape(FBP_JS)
    pagina = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CIS marca d'água: galeria de aval</title><style>
body{margin:0;background:#f4f1ea;color:#2b2b2b;font:17px/1.45 'Segoe UI',system-ui,sans-serif}
header{padding:12px 14px;border-bottom:1px solid #ddd5c6}main{max-width:1100px;margin:auto;padding:12px}
.it{background:#fff;border:1px solid #e2dacb;border-radius:14px;padding:12px;margin:12px 0}
.it img{width:100%%;height:auto;border-radius:8px}.it h3{margin:0 0 4px;font-size:18px}.sub{color:#6b6357;font-size:15px;margin-bottom:8px}
</style></head><body><header><b>CIS · marca d'água · %s</b> — cada item: com marca | o CIS tirou | original (fotos reais: com marca | o CIS tirou)</header>
<main>%s</main>%s</body></html>""" % (html.escape(rotulo or "galeria"), cards, bloco)
    open(os.path.join(FEEDBACKS, arquivo), "w", encoding="utf-8").write(pagina)
    try:                       # (22/11) o feedback do Claude entra em cada item, separado do aval do doug
        import feedback_claude_marca as FCM
        FCM.aplicar(os.path.join(FEEDBACKS, arquivo))
    except Exception as ex:
        print("feedback do Claude na galeria:", ex, flush=True)


# ------------------------------------------------------------------ lógica de aprendizado (22/11, pedido do doug)
TIPOS = ("texto", "logo", "mosaico", "contorno", "sujo", "logo_real")
QUEDA_MAX_TIPO = 0.03         # nenhum tipo pode cair mais que 3 pontos para a rodada ficar


def notas_do_doug():
    """As notas que o doug salvou na galeria (💾 do feedback padrão: Downloads\\FEEDBACK_GALERIA_AVAL_*.json e a pasta da
    galeria). Devolve {tipo: [reprovados, aprovados]} e a lista de notas por prova (semente, veredito, etiquetas)."""
    import glob
    import re
    por_tipo, lista, vistos = {}, [], set()
    arqs = glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "FEEDBACK_GALERIA_AVAL_*.json")) + \
        glob.glob(os.path.join(FEEDBACKS, "FEEDBACK_GALERIA_AVAL_*.json"))
    for arq in sorted(arqs, key=os.path.getmtime):
        try:
            d = json.load(open(arq, encoding="utf-8"))
        except Exception:
            continue
        for n in (d.get("notas") or {}).values():
            m = re.search(r"Prova (\d+) · marca: (\w+)", str(n.get("rotulo") or ""))
            if not m or not (n.get("veredito") or n.get("etiquetas") or n.get("nota")):
                continue
            sem, tipo = int(m.group(1)), m.group(2)
            vistos.discard(sem)
            vistos.add(sem)
            v = str(n.get("veredito") or "")
            lista = [q for q in lista if q["sem"] != sem] + [dict(sem=sem, tipo=tipo, veredito=v, etiquetas=n.get("etiquetas") or [], nota=n.get("nota") or "")]
    for q in lista:
        r = por_tipo.setdefault(q["tipo"], [0, 0])
        ruim = q["veredito"].startswith(("repro", "❌", "revis", "🟡")) or any(e != "ficou perfeito" for e in q["etiquetas"])
        r[0 if ruim else 1] += 1
    return por_tipo, lista


def pesos_do_foco(prova_atual, doug):
    """Quanto cada tipo aparece no treino: metade igual para todos (não esquece nada) e metade pelo que está fraco:
    (1 - extração boa)^1,5, aumentado pelas reprovações do doug naquele tipo."""
    pt = (prova_atual or {}).get("por_tipo") or {}
    fraco = {}
    for t in TIPOS:
        boa = float((pt.get(t) or {}).get("boa", 0.5))
        rp, ap = (doug.get(t) or [0, 0])
        fraco[t] = (1.0 - boa) ** 1.5 * (1.0 + 0.5 * rp / float(max(1, rp + ap)))
    tot = sum(fraco.values()) or 1.0
    return {t: round(0.5 / len(TIPOS) + 0.5 * fraco[t] / tot, 4) for t in TIPOS}


def decide_ficar(p, melhor):
    """SÓ FICA O QUE SOBE, sem esconder piora: o total sobe (ou fica igual e o tipo mais fraco sobe 2 pontos) e
    nenhum tipo cai mais que 3 pontos. Devolve (ficou, motivo)."""
    pt, mt = p.get("por_tipo") or {}, melhor.get("por_tipo") or {}
    quedas = {t: round(mt[t]["boa"] - pt[t]["boa"], 4) for t in mt if t in pt and t != "TODOS" and mt[t]["boa"] - pt[t]["boa"] > QUEDA_MAX_TIPO}
    if quedas:
        return False, "um tipo caiu mais de 3 pontos: %s" % quedas
    if p["boa"] > melhor["boa"] + 0.002 or (p["boa"] >= melhor["boa"] and p["db"] > melhor["db"] + 0.1):
        return True, "o total subiu"
    fr = min((t for t in mt if t != "TODOS" and t in pt), key=lambda t: mt[t]["boa"], default=None)
    if fr and p["boa"] >= melhor["boa"] - 0.001 and pt[fr]["boa"] > mt[fr]["boa"] + 0.02:
        return True, "o total ficou igual e o tipo mais fraco (%s) subiu" % fr
    return False, "não subiu"


def para_o_grafo(p, ficou, motivo, doug_lista, ja_mandados):
    """Cada prova vira experiência no grafo do CIS (GEP): o livro do app em cada tipo de marca, com a nota da prova;
    as notas do doug que ainda não foram, como feedback dele."""
    try:
        import gep_cis as GC
        livro = RM.livro()
        top = [r["receita"] for r in (livro.get("geral") or [])[:5]]
        for t, v in (p.get("por_tipo") or {}).items():
            if t == "TODOS":
                continue
            for rc in top:
                GC.episodio(rc, "treino massivo · marca %s" % t, float(v["boa"]), texto="prova 300 fixa; rodada %s (%s)" % ("ficou" if ficou else "voltou", motivo),
                            origem="simulacao_propria", entrada="prova %s · %s · %s" % (p["quando"], t, rc))
        for q in doug_lista:
            chave = "%d|%s|%s" % (q["sem"], q["veredito"], ",".join(q["etiquetas"]))
            if chave in ja_mandados:
                continue
            ja_mandados.append(chave)
            nota = 1.0 if (q["veredito"].startswith(("aprov", "✅")) or q["etiquetas"] == ["ficou perfeito"]) else 0.0
            GC.episodio("app_atual", "galeria · marca %s" % q["tipo"], nota, texto=("%s %s %s" % (q["veredito"], ", ".join(q["etiquetas"]), q["nota"]))[:590],
                        origem="douglas_feedback", entrada="prova %d · %s" % (q["sem"], q["tipo"]))
    except Exception as ex:
        print("grafo:", ex, flush=True)


# ------------------------------------------------------------------ laço
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orcamento", type=int, default=3_000_000)
    ap.add_argument("--por-ciclo", type=int, default=200)
    ap.add_argument("--proc", type=int, default=2)
    ap.add_argument("--so-galeria", action="store_true")
    ap.add_argument("--galeria-n", type=int, default=PROVA_N)
    a = ap.parse_args()
    if a.so_galeria:
        print("galeria:", galeria(a.galeria_n, "teste"), "itens")
        return
    e = estado()
    e["orcamento"] = a.orcamento
    # (22/11) RÉGUA DO OLHO (testar_receitas_marca._boa_olho): pune mancha escura, borrão e fantasma em volta, os defeitos
    # que o doug marcou nas 29 provas. Régua nova = prova "antes" nova (a comparação só vale na mesma régua).
    os.environ["CIS_REGUA_OLHO"] = "1"
    if e.get("regua") != "olho_v1":
        if e.get("antes"):
            e.setdefault("reguas_antigas", []).append(dict(regua=e.get("regua") or "10_tons", antes=e["antes"], melhor=e.get("melhor"),
                                                           testes=e.get("testes"), ciclos=e.get("ciclos")))
        e["antes"], e["melhor"], e["regua"] = None, None, "olho_v1"
        gravar(e)
    if not e.get("antes"):
        print("PROVA ANTES (300 cenários fixos)...", flush=True)
        guardar_app(os.path.join(PASTA, "app_antes"))
        e["antes"] = prova(a.proc)
        e["melhor"] = dict(e["antes"])
        guardar_app(os.path.join(PASTA, "app_melhor"))
        gravar(e)
        galeria(PROVA_N, "ANTES do treino")
    while e["testes"] < a.orcamento:
        doug, doug_lista = notas_do_doug()
        e["pesos_foco"] = pesos_do_foco(e.get("melhor"), doug)
        e["notas_doug"] = {t: dict(reprovados=v[0], aprovados=v[1]) for t, v in doug.items()}
        os.environ["CIS_PESOS_TIPO"] = json.dumps(e["pesos_foco"])     # os processos do ciclo herdam
        hist = TRM.ciclos(1, a.por_ciclo, a.proc, parar_apos=10 ** 9)
        ult = hist[-1] if hist else {}
        e["testes"] += int(ult.get("cenarios", 0)) * int(ult.get("receitas", 0))
        e["ciclos"] += 1
        gravar(e)
        print(f"testes {e['testes']:,} de {a.orcamento:,}", flush=True)
        if e["ciclos"] % RODADA_BUSCA == 0 or e["testes"] >= a.orcamento:
            pop = json.load(open(os.path.join(os.environ["CIS_CICLOS"], "populacao.json"), encoding="utf-8"))
            TRM.SEMENTES = list(TRM.SIMPLES) + [p for p in pop if p not in TRM.SIMPLES][:30]
            os.environ["CIS_BUSCA_SEM0"] = str(1_000_000 + 10_000 * e["ciclos"])
            r = TRM.buscar(3, 120, a.proc)
            e["testes"] += 3 * 120 * 40
            try:                       # (Opus 24/11) juiz da régua do olho com os ciclos do motor atual (a prova decide se fica)
                jo = TRM.treinar_juiz_olho() if hasattr(TRM, "treinar_juiz_olho") else None
                if jo:
                    print("juiz do olho:", jo, flush=True)
            except Exception as ex:
                print("juiz do olho falhou:", ex, flush=True)
            p = prova(a.proc)
            ficou, motivo = decide_ficar(p, e["melhor"])
            p["motivo"] = motivo
            para_o_grafo(p, ficou, motivo, doug_lista, e.setdefault("doug_no_grafo", []))
            if ficou:
                e["melhor"] = p
                guardar_app(os.path.join(PASTA, "app_melhor"))
            else:
                voltar_app(os.path.join(PASTA, "app_melhor"))          # só fica o que sobe
            e["rodadas"].append(dict(p, ficou=ficou))
            gravar(e)
    galeria(PROVA_N, "DEPOIS do treino")
    open(os.path.join(PASTA, "FIM.txt"), "w", encoding="utf-8").write(time.strftime("%Y-%m-%d %H:%M") + "\n")
    print("FIM", flush=True)


if __name__ == "__main__":
    main()
