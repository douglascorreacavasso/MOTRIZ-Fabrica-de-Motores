# -*- coding: utf-8 -*-
"""LABORATÓRIO ESOTÉRICO · treino selado de dezenas (m dezenas de 60 contra um jogo de 6) + Zener e dado pelo motor do Tarô. Claude, 01/12/2026.

Regras (do desenho do doug e do plano 30):
- o programa SORTEIA e TRANCA o alvo antes do palpite (impressão sha256 à mostra) e só revela depois do palpite selado;
- m (quantas dezenas se marca) é fixado no contrato do bloco antes do play; blocos com m diferente nunca se somam;
- modo "sistema": 6 de 60 sorteados pelo programa; modo "passado": um concurso REAL antigo escondido (a pessoa só vê os 10 jogos anteriores a ele);
- a conta do acaso é a hipergeométrica exata e a soma por convolução exata; ao lado de todo placar aparece o esperado e a faixa de quem só chuta;
- o peso no grafo muda só pela diferença ao acaso;
- nenhuma frase diz que o programa prevê; "melhorou" só aparece com dados suficientes e dentro da conta.
Sem modelo de IA: só sorteio, contas e grafo. Aprendizado do grafo = pesos das ligações do uso do doug; o código é infraestrutura do Claude."""
import datetime
import hashlib
import os
import random
import re
import secrets
import threading

from .entrada import inteiro, real
from . import armazem, estatistica as E, formatos as F, ponte_taro
from .mesa_livre import MesaLivre

VERSAO_MOTOR = "lab_treino v1.0"
CANSACO = ["descansado", "normal", "cansado", "exausto"]
MODOS = {"sistema": "Sorteio do programa (6 de 60, trancado antes)", "passado": "Passado às cegas (um concurso real escondido)"}
VISITANTE = "visitante"
MIN_BLOCO, MAX_BLOCO = 5, 100
MIN_PARA_DIZER = 30           # menos de 30 jogos numa série: só descrição, nunca "acima do acaso"


def agora():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def faixa_do_dia(hora):
    return "madrugada" if hora < 6 else "manha" if hora < 12 else "tarde" if hora < 18 else "noite"


def txt_alvo(alvo, concurso=None):
    s = " ".join(f"{x:02d}" for x in alvo)
    return s + (f"|c{concurso}" if concurso else "")


def impressao(bloco_id, n, alvo, sal, concurso=None):
    return hashlib.sha256(f"{bloco_id}|{n}|{txt_alvo(alvo, concurso)}|{sal}".encode()).hexdigest()[:16].upper()


class Lab:
    def __init__(self, pasta_dados, resultados, gep=None, gep_treino=None, taro_dados=None):
        self.dados = pasta_dados
        os.makedirs(pasta_dados, exist_ok=True)
        self.res = resultados
        self.gep = gep                       # laboratorio.gep.sqlite
        self.gep_treino = gep_treino         # motor_treino.gep.sqlite (comum a 11, 12 e 30)
        self.taro_dados = taro_dados or os.environ.get("LAB_TARO_DADOS") or r"E:\PROJETOS\TAROT\PROGRAMA_V1\DADOS"
        self.trava = threading.RLock()
        self.aviso_gep = ""
        self.livre = MesaLivre(pasta_dados, resultados, self._perfil_ok, gep, gep_treino)   # técnicas anotadas e chutes selados (concursos futuros)

    # ------------------------------------------------------------------ arquivos e grafos
    def _arq(self, nome):
        return os.path.join(self.dados, nome)

    def _blocos(self):
        return armazem.ler(self._arq("blocos_lab.json"), {"blocos": []})["blocos"]

    def _salvar_blocos(self, bs):
        armazem.gravar(self._arq("blocos_lab.json"), {"blocos": bs})

    def _pedir(self, fio, pedido):
        if not fio:
            return None
        try:
            return fio.pedir(pedido)
        except Exception as e:                       # sem grafo o programa segue
            self.aviso_gep = str(e)
            return None

    # ------------------------------------------------------------------ perfis (os do Tarô, só leitura; perfis com senha ficam só no Tarô)
    def perfis(self):
        out = [{"id": "doug", "nome": "Doug", "tipo": "dono"}]
        pessoas = armazem.ler(os.path.join(self.taro_dados, "pessoas.json"), {"pessoas": []}).get("pessoas", []) if self.taro_dados else []
        for p in pessoas:
            if p.get("id") and p["id"] not in ("doug", VISITANTE) and not p.get("senha"):
                out.append({"id": str(p["id"]), "nome": str(p.get("nome", p["id"]))[:40], "tipo": p.get("tipo", "pessoa")})
        out.append({"id": VISITANTE, "nome": "Visitante (não grava)", "tipo": "visitante"})
        return out

    def _perfil_ok(self, pid, gravar=True):
        pid = str(pid or "doug")
        if pid == VISITANTE:
            if gravar:
                raise ValueError("Visitante não grava. Escolha um perfil para treinar.")
            return pid
        if not any(p["id"] == pid for p in self.perfis()):
            raise ValueError("perfil desconhecido")
        return pid

    # ------------------------------------------------------------------ blocos de dezenas
    def bloco_aberto(self, perfil):
        return next((b for b in reversed(self._blocos()) if b["perfil"] == perfil and b["estado"] in ("aberto", "completo_aguardando_cansaco")), None)

    def iniciar(self, perfil, d):
        perfil = self._perfil_ok(perfil)
        modo = str(d.get("modo", "sistema"))
        if modo not in MODOS:
            raise ValueError("modo desconhecido")
        try:
            m, tamanho = inteiro(d.get("m", 10), "m"), inteiro(d.get("tamanho", 20), "tamanho")
        except (TypeError, ValueError):
            raise ValueError("m e tamanho precisam ser números")
        if not 1 <= m <= 30:
            raise ValueError("Marque de 1 a 30 dezenas por jogo (o padrão é 10).")
        if not MIN_BLOCO <= tamanho <= MAX_BLOCO:
            raise ValueError(f"O bloco precisa ter de {MIN_BLOCO} a {MAX_BLOCO} jogos.")
        cansaco = str(d.get("cansaco", ""))
        if cansaco not in CANSACO:
            raise ValueError("Diga como você está: " + ", ".join(CANSACO))
        try:
            estresse = int(d.get("estresse", 0))
        except (TypeError, ValueError):
            estresse = 0
        if not 0 <= estresse <= 5:
            raise ValueError("Estresse de 1 a 5 (ou deixe em branco).")
        with self.trava:
            if self.bloco_aberto(perfil) or self.bloco_simples_aberto(perfil):
                raise ValueError("Já existe um bloco aberto. Termine ou feche como incompleto antes de começar outro.")
            bs = self._blocos()
            semente = secrets.randbits(64)
            rng = random.Random(f"lab|{semente}")
            bid = "L-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + secrets.token_hex(12)
            if modo == "sistema":
                alvos = [(sorted(rng.sample(range(1, 61), 6)), None) for _ in range(tamanho)]
            else:
                usados = {t["concurso"] for b in bs if b["perfil"] == perfil and b.get("modo") == "passado" for t in b["tentativas"] if t.get("concurso")}
                elegiveis = [c for c, _ in self.res.lista if c >= 11 and c not in usados]
                if len(elegiveis) < tamanho:
                    raise ValueError("Não há concursos passados novos suficientes para este perfil.")
                alvos = [(list(self.res.dezenas(c)), c) for c in rng.sample(elegiveis, tamanho)]
            tent = []
            for i, (alvo, conc) in enumerate(alvos):
                sal = secrets.token_hex(24)
                tent.append({"n": i + 1, "alvo": alvo, "concurso": conc, "sal": sal, "impressao": impressao(bid, i + 1, alvo, sal, conc),
                             "trancado": agora(), "palpite": None, "confianca": None, "nota": "", "tempo_s": None, "pausas_s": 0,
                             "formato": None, "ordem": None, "selado": None, "acertos": None, "revisao": "", "episodio": None})
            b = {"id": bid, "perfil": perfil, "tipo": "dezenas", "modo": modo, "m": m, "tamanho": tamanho, "acaso_jogo": E.esperado_jogo(m),
                 "criado": agora(), "contrato": {"tamanho": tamanho, "m": m, "modo": modo, "motor": VERSAO_MOTOR, "semente_alvos": str(semente),
                                                "regra_acaso": "hipergeométrica exata: m de 60 contra 6 sorteadas"},
                 "cansaco_antes": cansaco, "estresse_antes": estresse, "hipotese": str(d.get("hipotese", ""))[:300], "estado": "aberto",
                 "cansaco_fim": None, "fechado": None, "tentativas": tent}
            bs.append(b)
            self._salvar_blocos(bs)
        return self.vista(b)

    def _referencia(self, b, t):
        """o que a pessoa pode ver da tentativa: sistema = os 10 últimos jogos reais; passado = os 10 anteriores ao concurso escondido."""
        if b["modo"] == "passado":
            ant = self.res.anteriores(t["concurso"], 10)
            hist = self.res.historico_ate(t["concurso"])
        else:
            ant = [{"concurso": c, "dezenas": d} for c, d in reversed(self.res.lista[-10:])]
            hist = self.res.lista
        # no passado às cegas o número do concurso escondido e os anteriores com número poderiam entregar a data: mostra só "jogo -1, -2…"
        jogos = [{"rotulo": f"jogo -{i + 1}" if b["modo"] == "passado" else f"concurso {x['concurso']}", "dezenas": x["dezenas"]} for i, x in enumerate(ant)]
        return jogos, hist

    def vista(self, b):
        """o que a tela pode ver: alvo de tentativa não selada fica escondido (só a impressão aparece)."""
        out = {k: v for k, v in b.items() if k != "tentativas"}
        out["contrato"] = {k: v for k, v in b["contrato"].items() if k != "semente_alvos" or b["estado"] != "aberto"}
        out["modo_nome"] = MODOS[b["modo"]]
        out["tentativas"] = []
        for t in b["tentativas"]:
            if t["selado"]:
                out["tentativas"].append(t)
            else:
                out["tentativas"].append({"n": t["n"], "impressao": t["impressao"], "trancado": t["trancado"], "selado": None})
        out["feitas"] = sum(1 for t in b["tentativas"] if t["selado"])
        out["proxima"] = next((t["n"] for t in b["tentativas"] if not t["selado"]), None)
        out["acertos_total"] = sum(t["acertos"] or 0 for t in b["tentativas"] if t["selado"])
        out["esperado_ate_aqui"] = round(out["feitas"] * b["acaso_jogo"], 2)
        if out["proxima"] and b["estado"] == "aberto":
            t = next(x for x in b["tentativas"] if x["n"] == out["proxima"])
            jogos, _ = self._referencia(b, t)
            out["referencia"] = jogos
        return out

    def ver(self, perfil):
        b = self.bloco_aberto(self._perfil_ok(perfil, gravar=False)) if perfil != VISITANTE else None
        return self.vista(b) if b else None

    def mesa(self, perfil, formato, ordem, semente=1):
        """posição de cada dezena na mesa, com ordens por frequência e atraso calculadas SÓ com jogos anteriores ao ponto do treino."""
        if formato not in F.FORMATOS or ordem not in F.ORDENS:
            raise ValueError("formato ou ordem desconhecidos")
        perfil = self._perfil_ok(perfil, gravar=False)
        b = self.bloco_aberto(perfil) if perfil != VISITANTE else None
        t = next((x for x in b["tentativas"] if not x["selado"]), None) if b and b["estado"] == "aberto" else None
        if b and t:
            _, hist = self._referencia(b, t)
        else:
            hist = self.res.lista
        return F.mesa(formato, ordem, hist, semente)

    def selar(self, perfil, d):
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self._blocos()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] == "aberto"), None)
            if b is None:
                raise ValueError("Nenhum bloco aberto.")
            n = inteiro(d.get("n"), "tentativa")
            t = next((x for x in b["tentativas"] if x["n"] == n), None)
            if t is None:
                raise ValueError("tentativa não existe")
            if t["selado"]:
                raise ValueError("Esta tentativa já foi selada; depois de selado não dá para trocar.")
            if any(not x["selado"] for x in b["tentativas"] if x["n"] < n):
                raise ValueError("Sele as tentativas na ordem.")
            pal = d.get("palpite")
            if not isinstance(pal, (list, tuple)) or any(isinstance(x, bool) or not isinstance(x, int) for x in pal):
                raise ValueError("Mande a lista de dezenas marcadas.")
            if len(set(pal)) != len(pal):
                raise ValueError("Dezena repetida.")
            if any(not 1 <= x <= 60 for x in pal):
                raise ValueError("Dezenas de 1 a 60.")
            if len(pal) != b["m"]:
                raise ValueError(f"Este bloco é de {b['m']} dezenas por jogo: marque exatamente {b['m']} (agora {len(pal)}).")
            conf = inteiro(d.get("confianca"), "Confiança", 0)
            if not 1 <= conf <= 5:
                raise ValueError("Confiança de 1 a 5.")
            tempo = real(d.get("tempo_s"), "tempo")
            if not 0 <= tempo < 24 * 3600:
                raise ValueError("tempo inválido")
            formato, ordem = str(d.get("formato", "")), str(d.get("ordem", ""))
            if formato not in F.FORMATOS or ordem not in F.ORDENS:
                raise ValueError("Diga em qual formato e ordem você marcou.")
            ac = len(set(pal) & set(t["alvo"]))
            t.update({"palpite": sorted(pal), "confianca": conf, "nota": str(d.get("nota", ""))[:300], "tempo_s": round(tempo, 1),
                      "pausas_s": round(real(d.get("pausas_s"), "pausas", 0.0, 0, 24 * 3600), 1), "formato": formato, "ordem": ordem, "selado": agora(), "acertos": ac})
            if impressao(b["id"], t["n"], t["alvo"], t["sal"], t["concurso"]) != t["impressao"]:
                raise ValueError("Selo de alvo inconsistente; tentativa não gravada.")
            if all(x["selado"] for x in b["tentativas"]):
                b["estado"] = "completo_aguardando_cansaco"
            self._salvar_blocos(bs)
        ep = self._grafo_tentativa(b, t)
        if ep:
            with self.trava:
                bs = self._blocos()
                bb = next(x for x in bs if x["id"] == b["id"])
                next(x for x in bb["tentativas"] if x["n"] == t["n"])["episodio"] = ep
                self._salvar_blocos(bs)
        return {"tentativa": t, "acaso_jogo": b["acaso_jogo"], "bloco": self.vista(b)}

    def _grafo_tentativa(self, b, t):
        """episódio no laboratorio.gep (dezenas, formato, ordem, condições) e no motor_treino comum; o peso só mexe pela diferença ao acaso."""
        hora = int(t["selado"][11:13])
        nota = E.nota_pelo_acaso_dezenas(t["acertos"], b["m"])
        nos = [{"nome": f"treino_dezenas_m{b['m']}", "texto": f"treino de dezenas, {b['m']} por jogo", "camada": "tipos"},
               {"nome": f"modo_{b['modo']}", "texto": MODOS[b["modo"]], "camada": "tipos"},
               {"nome": f"formato_{t['formato']}", "texto": "formato de mesa: " + F.FORMATOS[t["formato"]], "camada": "formatos"},
               {"nome": f"ordem_{t['ordem']}", "texto": "ordem das dezenas: " + F.ORDENS[t["ordem"]], "camada": "ordens"},
               {"nome": f"cansaco_{b['cansaco_antes']}", "texto": f"cansaço declarado: {b['cansaco_antes']}", "tipo": "estado", "camada": "estados"},
               {"nome": f"hora_{faixa_do_dia(hora)}", "texto": f"horário: {faixa_do_dia(hora)}", "tipo": "estado", "camada": "estados"},
               {"nome": f"confianca_{t['confianca']}", "texto": f"confiança {t['confianca']}", "tipo": "estado", "camada": "estados"}]
        if b.get("estresse_antes"):
            nos.append({"nome": f"estresse_{b['estresse_antes']}", "texto": f"estresse declarado {b['estresse_antes']} de 5", "tipo": "estado", "camada": "estados"})
        pedido_treino = {"acao": "episodio", "origem": "uso_programa", "nos": nos,
                         "entrada": f"laboratorio {b['id']} #{t['n']} dezenas m={b['m']} {b['modo']} acertos={t['acertos']} tempo={t['tempo_s']}s"}
        ep = self._pedir(self.gep_treino, pedido_treino)
        if ep:
            self._pedir(self.gep_treino, {"acao": "feedback", "episodio": ep["episodio"], "nota": nota, "origem": "uso_programa",
                                          "texto": f"{t['acertos']} acertos (esperado {b['acaso_jogo']:.2f})"})
        nos_lab = nos + [{"nome": f"dezena_{x:02d}", "texto": f"dezena {x:02d}", "camada": "dezenas"} for x in t["palpite"][:25]]
        ep2 = self._pedir(self.gep, {"acao": "episodio", "origem": "uso_programa", "nos": nos_lab[:40], "entrada": pedido_treino["entrada"]})
        if ep2:
            self._pedir(self.gep, {"acao": "feedback", "episodio": ep2["episodio"], "nota": nota, "origem": "uso_programa",
                                   "texto": f"{t['acertos']} acertos (esperado {b['acaso_jogo']:.2f})"})
        return (ep2 or ep or {}).get("episodio")

    def revisar(self, perfil, n, texto):
        """revisão depois de ver a resposta: fica marcada e FORA da conta."""
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self._blocos()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil), None)
            t = next((x for x in (b or {}).get("tentativas", []) if x["n"] == inteiro(n, "tentativa")), None)
            if not t or not t["selado"]:
                raise ValueError("Só dá para revisar tentativa já revelada.")
            t["revisao"] = (str(texto)[:300] + f"  [revisão {agora()}]") if texto else ""
            self._salvar_blocos(bs)
        return True

    def fechar(self, perfil, cansaco_fim):
        perfil = self._perfil_ok(perfil)
        if cansaco_fim not in CANSACO:
            raise ValueError("Diga como você está: " + ", ".join(CANSACO))
        with self.trava:
            bs = self._blocos()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] in ("aberto", "completo_aguardando_cansaco")), None)
            if b is None:
                raise ValueError("Nenhum bloco aberto.")
            feitas = sum(1 for t in b["tentativas"] if t["selado"])
            b["estado"] = "completo" if feitas == b["tamanho"] else "incompleto"
            b["cansaco_fim"], b["fechado"] = cansaco_fim, agora()
            self._salvar_blocos(bs)
        return self.resultado_bloco(b)

    # ------------------------------------------------------------------ resultado e precisão
    def resultado_bloco(self, b):
        feitas = [t for t in b["tentativas"] if t["selado"]]
        n = len(feitas)
        m = b["m"]
        S = sum(t["acertos"] for t in feitas)
        pmf = E.pmf_soma(E.pmf_jogo(m), n)
        frase, lo, hi, p_mais = E.leitura_do_placar(S, n, pmf)
        base = E.pmf_jogo(m)
        dist = [{"k": k, "feitos": sum(1 for t in feitas if t["acertos"] == k), "esperados": round(n * base[k], 2)} for k in range(7)]
        tempos = [t["tempo_s"] for t in feitas if t["tempo_s"] is not None]
        lento = None
        if len(tempos) >= 10:
            ini, fim = sum(tempos[:5]) / 5, sum(tempos[-5:]) / 5
            lento = (fim - ini) / ini if ini > 0 else None
        return {"id": b["id"], "tipo": "dezenas", "tipo_nome": f"Dezenas ({m} por jogo)", "modo": b["modo"], "modo_nome": MODOS[b["modo"]], "m": m,
                "estado": b["estado"], "feitas": n, "tamanho": b["tamanho"], "acertos": S, "esperado": round(n * b["acaso_jogo"], 2),
                "media_por_jogo": round(S / n, 3) if n else None, "esperado_por_jogo": b["acaso_jogo"], "faixa95": [lo, hi],
                "p_valor": round(p_mais, 4), "frase": frase, "distribuicao": dist,
                "chance_ao_menos_1_por_jogo": round(E.p_ao_menos(m, 1), 4), "tempos": tempos,
                "lentidao": None if lento is None else round(lento, 3), "cansaco_antes": b["cansaco_antes"], "cansaco_fim": b["cansaco_fim"],
                "hipotese": b["hipotese"], "criado": b["criado"],
                "tentativas": [{k: t[k] for k in ("n", "alvo", "concurso", "palpite", "acertos", "confianca", "tempo_s", "formato", "ordem", "impressao", "sal")}
                               for t in feitas]}

    def resultado(self, bid, perfil=None):
        for b in self._blocos():
            if b["id"] == bid and (perfil is None or b["perfil"] == perfil):
                if b["estado"] in ("aberto", "completo_aguardando_cansaco"):
                    raise ValueError("O bloco ainda está aberto.")
                return self.resultado_bloco(b)
        for b in self._blocos_simples():
            if b["id"] == bid and (perfil is None or b["perfil"] == perfil):
                if b["estado"] in ("aberto", "completo_aguardando_cansaco"):
                    raise ValueError("O bloco ainda está aberto.")
                return self.resultado_simples(b)
        raise ValueError("bloco não encontrado")

    def lista_blocos(self, perfil):
        out = []
        for b in self._blocos():
            if b["perfil"] == perfil and b["estado"] in ("completo", "incompleto"):
                r = self.resultado_bloco(b)
                out.append({k: v for k, v in r.items() if k not in ("tentativas", "tempos", "distribuicao")})
        for b in self._blocos_simples():
            if b["perfil"] == perfil and b["estado"] in ("completo", "incompleto"):
                r = self.resultado_simples(b)
                out.append({k: v for k, v in r.items() if k not in ("tentativas", "tempos")} | {"criado": b["criado"]})
        return sorted(out, key=lambda x: x["criado"], reverse=True)[:100]

    def precisao(self, perfil):
        """uma série por tipo (e, em dezenas, por modo e por m); nunca soma séries diferentes."""
        perfil = self._perfil_ok(perfil, gravar=False)
        series = {}
        for b in self._blocos():
            if b["perfil"] != perfil or b["estado"] not in ("completo", "incompleto"):
                continue
            chave = f"dezenas|{b['modo']}|m{b['m']}"
            s = series.setdefault(chave, {"serie": chave, "tipo": "dezenas", "modo": b["modo"], "m": b["m"],
                                          "nome": f"Dezenas, {b['m']} por jogo, {'sorteio do programa' if b['modo'] == 'sistema' else 'passado às cegas'}",
                                          "n": 0, "acertos": 0, "blocos": 0, "por_jogo": []})
            s["blocos"] += 1
            for t in b["tentativas"]:
                if t["selado"]:
                    s["n"] += 1
                    s["acertos"] += t["acertos"]
                    s["por_jogo"].append(t["acertos"])
        for m, f in self.livre.series_futuro(perfil).items():                  # chutes para o futuro, já conferidos: série própria
            series[f"dezenas|futuro|m{m}"] = {"serie": f"dezenas|futuro|m{m}", "tipo": "dezenas", "modo": "futuro", "m": m,
                                              "nome": f"Dezenas, {m} por chute, concurso futuro (selado antes)", "n": f["n"], "acertos": f["acertos"], "blocos": f["n"],
                                              "por_jogo": f["por_jogo"]}
        for s in series.values():
            m, n, S = s["m"], s["n"], s["acertos"]
            pmf = E.pmf_soma(E.pmf_jogo(m), n)
            lo, hi = E.faixa95(pmf)
            s.update({"esperado": round(n * E.esperado_jogo(m), 2), "esperado_por_jogo": E.esperado_jogo(m), "faixa95": [lo, hi],
                      "media_por_jogo": round(S / n, 3) if n else None, "p_valor": round(E.cauda_ao_menos(pmf, S), 4),
                      "chance_ao_menos_1": round(E.p_ao_menos(m, 1), 4),
                      "sorteios_para_ver_mais_0_1": E.sorteios_para_ver_ganho(m, 0.1)})
            s["leitura"] = self._leitura_serie(n, S, lo, hi, "jogos")
            s["curva"] = self._curva(s.pop("por_jogo"), m)
        simples = self._precisao_simples(perfil)
        return list(series.values()) + simples

    # ------------------------------------------------------------------ condições (cansaço, horário, formato…) com recortes corrigidos
    def linhas_de_treino(self, perfil):
        """uma linha por jogo selado (blocos) ou chute conferido: o que a análise de condições lê."""
        linhas = []
        for b in self._blocos():
            if b["perfil"] != perfil or b["estado"] not in ("completo", "incompleto"):
                continue
            for t in b["tentativas"]:
                if t["selado"]:
                    linhas.append({"serie": f"dezenas|{b['modo']}|m{b['m']}", "m": b["m"], "acertos": t["acertos"], "formato": t["formato"], "ordem": t["ordem"],
                                   "cansaco": b["cansaco_antes"], "hora": faixa_do_dia(int(t["selado"][11:13])), "estresse": b.get("estresse_antes") or 0,
                                   "posicao": t["n"], "tempo_s": t["tempo_s"], "quando": t["selado"], "bloco": b["id"]})
        for c in self.livre._chutes():
            if c["perfil"] == perfil and c["estado"] == "conferido":
                linhas.append({"serie": f"dezenas|futuro|m{c['m']}", "m": c["m"], "acertos": c["acertos"], "formato": c["formato"], "ordem": c["ordem"], "cansaco": c["cansaco"],
                               "hora": faixa_do_dia(int(c["selado_em"][11:13])), "estresse": c.get("estresse") or 0, "posicao": None, "tempo_s": None,
                               "quando": c["selado_em"], "bloco": c["id"]})
        return linhas

    def condicoes(self, perfil):
        from . import condicoes as C
        perfil = self._perfil_ok(perfil, gravar=False)
        return C.analisar(self.linhas_de_treino(perfil))

    @staticmethod
    def _leitura_serie(n, S, lo, hi, unidade):
        if n < MIN_PARA_DIZER:
            return f"Só {n} {unidade}: menos de {MIN_PARA_DIZER} ainda é cedo para dizer qualquer coisa."
        if S > hi:
            return "Acima da faixa do acaso. Confirme com blocos novos antes de acreditar."
        if S < lo:
            return "Abaixo da faixa do acaso."
        return "Dentro da faixa do acaso: por enquanto, igual a chutar."

    @staticmethod
    def _curva(por_jogo, m, pontos=40):
        """média acumulada de acertos por jogo com a faixa exata de 95% (nos pontos escolhidos)."""
        n = len(por_jogo)
        if not n:
            return []
        idx = sorted({max(1, round(n * (i + 1) / min(n, pontos))) for i in range(min(n, pontos))})
        base = E.pmf_jogo(m)
        out, soma, k = [], 0, 0
        acum = [0]
        for x in por_jogo:
            acum.append(acum[-1] + x)
        for i in idx:
            lo, hi = E.faixa95(E.pmf_soma(base, i))
            out.append({"n": i, "media": round(acum[i] / i, 4), "lo": round(lo / i, 4), "hi": round(hi / i, 4)})
        return out

    # ------------------------------------------------------------------ Zener e dado (motor do Tarô, importado)
    def _blocos_simples(self):
        return armazem.ler(self._arq("blocos_simples.json"), {"blocos": []})["blocos"]

    def _salvar_simples(self, bs):
        armazem.gravar(self._arq("blocos_simples.json"), {"blocos": bs})

    def _tr(self):
        tr = ponte_taro.carregar()
        if tr is None:
            raise RuntimeError("O motor de treino do Tarô não carregou: " + ponte_taro.erro())
        problemas = ponte_taro.verificar()
        if problemas:
            raise RuntimeError("O contrato com o motor do Tarô mudou: " + "; ".join(problemas))
        return tr

    def bloco_simples_aberto(self, perfil):
        return next((b for b in reversed(self._blocos_simples()) if b["perfil"] == perfil and b["estado"] in ("aberto", "completo_aguardando_cansaco")), None)

    def iniciar_simples(self, perfil, d):
        tr = self._tr()
        perfil = self._perfil_ok(perfil)
        tipo = str(d.get("tipo", "zener"))
        if tipo not in ("zener", "dado"):
            raise ValueError("Tipos simples: zener ou dado.")
        with self.trava:
            if self.bloco_aberto(perfil) or self.bloco_simples_aberto(perfil):
                raise ValueError("Já existe um bloco aberto. Termine ou feche como incompleto antes de começar outro.")
            b = tr.novo_bloco(perfil, tipo, d.get("tamanho", 25), str(d.get("cansaco", "")), d.get("hipotese", ""))
            b["origem_motor"] = tr.__name__
            bs = self._blocos_simples() + [b]
            self._salvar_simples(bs)
        return tr.vista_bloco(b)

    def ver_simples(self, perfil):
        tr = self._tr()
        b = self.bloco_simples_aberto(self._perfil_ok(perfil, gravar=False)) if perfil != VISITANTE else None
        return tr.vista_bloco(b) if b else None

    def selar_simples(self, perfil, d):
        tr = self._tr()
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self._blocos_simples()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] == "aberto"), None)
            if b is None:
                raise ValueError("Nenhum bloco aberto.")
            t = tr.selar_palpite(b, d.get("n"), d.get("palpite"), d.get("confianca"), d.get("nota"), d.get("tempo_s"), d.get("pausas_s"), [])
            self._salvar_simples(bs)
        hora = int(t["selado"][11:13])
        nos = [{"nome": f"tipo_{b['tipo']}", "texto": tr.TIPOS[b["tipo"]]["nome"], "camada": "tipos"},
               {"nome": f"palpite_{b['tipo']}_{t['palpite']}", "texto": f"palpite {t['palpite']}", "camada": "palpites"},
               {"nome": f"cansaco_{b['cansaco_antes']}", "texto": f"cansaço declarado: {b['cansaco_antes']}", "tipo": "estado", "camada": "estados"},
               {"nome": f"hora_{faixa_do_dia(hora)}", "texto": f"horário: {faixa_do_dia(hora)}", "tipo": "estado", "camada": "estados"},
               {"nome": f"confianca_{t['confianca']}", "texto": f"confiança {t['confianca']}", "tipo": "estado", "camada": "estados"}]
        ep = self._pedir(self.gep_treino, {"acao": "episodio", "origem": "uso_programa", "nos": nos,
                                           "entrada": f"laboratorio {b['id']} #{t['n']} {b['tipo']} palpite={t['palpite']} alvo={t['alvo']} tempo={t['tempo_s']}s"})
        if ep:
            self._pedir(self.gep_treino, {"acao": "feedback", "episodio": ep["episodio"], "nota": tr.nota_pelo_acaso(t["acertou"], b["acaso"]),
                                          "origem": "uso_programa", "texto": ("acertou" if t["acertou"] else "errou") + f" (acaso {b['acaso']:.3f})"})
        self._pedir(self.gep, {"acao": "episodio", "origem": "uso_programa", "nos": nos, "entrada": f"{b['tipo']} #{t['n']} {'acertou' if t['acertou'] else 'errou'}"})
        return {"tentativa": t, "acaso": b["acaso"], "bloco": tr.vista_bloco(b)}

    def fechar_simples(self, perfil, cansaco):
        tr = self._tr()
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self._blocos_simples()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] in ("aberto", "completo_aguardando_cansaco")), None)
            if b is None:
                raise ValueError("Nenhum bloco aberto.")
            tr.fechar_bloco(b, cansaco)
            self._salvar_simples(bs)
        return self.resultado_simples(b)

    def resultado_simples(self, b):
        """usa a conta EXATA (binomial), não a aproximação normal do Tarô."""
        tr = self._tr()
        feitas = [t for t in b["tentativas"] if t["selado"]]
        n, k, p = len(feitas), sum(1 for t in feitas if t["acertou"]), b["acaso"]
        pmf = E.pmf_binomial(n, p)
        frase, lo, hi, p_mais = E.leitura_do_placar(k, n, pmf)
        frase = frase.replace(f"{k}:", f"{k} de {n}:", 1)
        frase += " Referência binomial descritiva; alvos balanceados podem não ser independentes."
        tempos = [t["tempo_s"] for t in feitas if t["tempo_s"] is not None]
        return {"id": b["id"], "tipo": b["tipo"], "tipo_nome": tr.TIPOS[b["tipo"]]["nome"], "estado": b["estado"], "feitas": n, "tamanho": b["tamanho"],
                "acertos": k, "acaso": p, "esperado": round(n * p, 2), "faixa95": [lo, hi], "p_valor": round(p_mais, 4), "frase": frase, "tempos": tempos,
                "cansaco_antes": b["cansaco_antes"], "cansaco_fim": b["cansaco_fim"], "hipotese": b["hipotese"], "criado": b["criado"],
                "tentativas": [{k2: t[k2] for k2 in ("n", "alvo", "palpite", "acertou", "confianca", "tempo_s", "impressao", "sal")} for t in feitas]}

    def _precisao_simples(self, perfil):
        out = {}
        for b in self._blocos_simples():
            if b["perfil"] != perfil or b["estado"] not in ("completo", "incompleto"):
                continue
            s = out.setdefault(b["tipo"], {"serie": b["tipo"], "tipo": b["tipo"], "nome": {"zener": "Cartas de Zener", "dado": "Número do dado"}[b["tipo"]],
                                           "acaso": b["acaso"], "n": 0, "acertos": 0, "blocos": 0, "curva": [], "esperado_por_jogo": b["acaso"]})
            s["blocos"] += 1
            for t in b["tentativas"]:
                if t["selado"]:
                    s["n"] += 1
                    s["acertos"] += 1 if t["acertou"] else 0
                    s.setdefault("por_t", []).append(1 if t["acertou"] else 0)
        for s in out.values():
            pmf = E.pmf_binomial(s["n"], s["acaso"])
            lo, hi = E.faixa95(pmf)
            s.update({"faixa95": [lo, hi], "esperado": round(s["n"] * s["acaso"], 2), "media_por_jogo": round(s["acertos"] / s["n"], 3) if s["n"] else None,
                      "p_valor": round(E.cauda_ao_menos(pmf, s["acertos"]), 4),
                      "leitura": self._leitura_serie(s["n"], s["acertos"], lo, hi, "tentativas")})
            s["leitura"] += " Referência descritiva para blocos balanceados ou de protocolo não identificado."
            s["curva"] = self._curva_binomial(s.pop("por_t", []), s["acaso"])
        return list(out.values())

    @staticmethod
    def _curva_binomial(por_t, p, pontos=40):
        """média acumulada de acertos com a faixa EXATA de 95% (binomial) nos pontos escolhidos, como nas dezenas."""
        n = len(por_t)
        if not n:
            return []
        idx = sorted({max(1, round(n * (i + 1) / min(n, pontos))) for i in range(min(n, pontos))})
        acum = [0]
        for x in por_t:
            acum.append(acum[-1] + x)
        out = []
        for i in idx:
            lo, hi = E.faixa95(E.pmf_binomial(i, p))
            out.append({"n": i, "media": round(acum[i] / i, 4), "lo": round(lo / i, 4), "hi": round(hi / i, 4)})
        return out
