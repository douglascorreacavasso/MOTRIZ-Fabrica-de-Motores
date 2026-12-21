# -*- coding: utf-8 -*-
"""TARÔ · parte do motor que guarda perfis, mesa livre, blocos de treino/dado, agenda e pulsos (DADOS\\*.json).
O aprendizado do treino vai para o grafo comum E:\\NERAEL_GEP\\motor_treino.gep.sqlite (o mesmo para 11, 12 e 30);
a mesa selada vai para tarot.gep.sqlite. Claude, 20/11/2026."""
import datetime
import hashlib
import json
import re
import secrets

from . import cartas as C
from . import treino as TR

PULSOS_PADRAO = [
    {"id": "claro", "letra": "C", "nome": "Claro", "sentido": "sim, sentido positivo", "intensidade": False, "teste": False},
    {"id": "escuro", "letra": "E", "nome": "Escuro", "sentido": "não, equivalente à invertida (lado negativo)", "intensidade": False, "teste": False},
    {"id": "vermelho", "letra": "V", "nome": "Vermelho", "sentido": "intensidade variável (1 a 5); sem sim/não fixo", "intensidade": True, "teste": False},
    {"id": "dourado", "letra": "D", "nome": "Dourado", "sentido": "em teste", "intensidade": False, "teste": True},
]
VISITANTE = "visitante"


class TreinoAPI:
    # ------------------------------------------------------------------ perfis
    def perfis(self):
        ps = [{k: v for k, v in p.items() if k != "senha"} | {"protegido": bool(p.get("senha"))} for p in self.pessoas()]   # o resumo da senha nunca sai
        if not any(p["id"] == "doug" for p in ps):
            ps = [{"id": "doug", "nome": "Doug", "tipo": "dono", "nascimento": "", "hora": "", "protegido": False}] + ps
        return ps

    def _perfil_ok(self, pid, gravar=True):
        pid = str(pid or "doug")
        if pid == VISITANTE:
            if gravar:
                raise ValueError("Visitante não grava. Escolha um perfil para treinar ou salvar.")
            return pid
        if not any(p["id"] == pid for p in self.perfis()):
            raise ValueError("perfil desconhecido")
        return pid

    # ------------------------------------------------------------------ pulsos
    def pulsos(self):
        salvos = self._ler_arq("pulsos.json", {"pulsos": PULSOS_PADRAO})["pulsos"]
        por_id = {p['id']:p for p in salvos}
        return [dict(por_id.get(p['id'],{}), **p) if p['id'] in ('claro','escuro') else por_id.get(p['id'],p) for p in PULSOS_PADRAO] + [p for p in salvos if p['id'] not in {x['id'] for x in PULSOS_PADRAO}]

    def salvar_pulso(self, d):
        nome = str(d.get("nome", "")).strip()[:30]
        letra = str(d.get("letra", "")).strip().upper()[:1]
        if not nome or not re.match(r"^[A-Z]$", letra):
            raise ValueError("Pulso precisa de nome e de uma letra (A a Z).")
        ps = self.pulsos()
        pid = str(d.get("id") or re.sub(r"[^a-z0-9]", "", nome.lower())[:20] or "pulso" + secrets.token_hex(2))
        if any(p["letra"] == letra and p["id"] != pid for p in ps):
            raise ValueError("Essa letra já é de outro pulso.")
        novo = {"id": pid, "letra": letra, "nome": nome, "sentido": str(d.get("sentido", ""))[:80],
                "intensidade": bool(d.get("intensidade")), "teste": bool(d.get("teste", True)), "criado": TR.agora()}
        ps = [p for p in ps if p["id"] != pid] + [novo]
        self._gravar_arq("pulsos.json", {"pulsos": ps})
        return pid

    # ------------------------------------------------------------------ mesa livre
    def mesa(self, perfil):
        perfil = self._perfil_ok(perfil, gravar=False)
        m = self._ler_arq(f"mesa_{perfil}.json", None) if perfil != VISITANTE else None
        m = m or {"cartas": [], "pergunta": "", "fora": [], "eventos": []}
        m.setdefault("revisao",0)
        m["chances"] = TR.chances_sem_repor(m["fora"])
        return m

    def salvar_mesa(self, perfil, d):
        perfil = self._perfil_ok(perfil, gravar=False)
        atual=self.mesa(perfil)
        if "revisao" in d and int(d["revisao"])!=atual["revisao"]:
            raise ValueError("A mesa mudou em outra sessão. Reabra a mesa para evitar sobrescrever dados.")
        cartas = []
        for c in (d.get("cartas") or [])[:78]:
            cid = str(c.get("id", ""))
            if cid not in C.POR_ID:
                raise ValueError("carta desconhecida: " + cid)
            cartas.append({"id": cid, "invertida": bool(c.get("invertida")), "x": float(c.get("x", 0)), "y": float(c.get("y", 0)),
                           "giro": float(c.get("giro", 0)) % 360, "tamanho": max(0.4, min(2.5, float(c.get("tamanho", 1)))),
                           "pulso": str(c.get("pulso", ""))[:20], "intensidade": max(0, min(5, int(c.get("intensidade") or 0))),
                           "nota": str(c.get("nota", ""))[:500], "ordem": int(c.get("ordem", len(cartas) + 1)), "t": str(c.get("t", ""))[:40],
                           # 02/12 (feedback do doug): etiquetas, brilho branco/escuro e figurinha animada na carta
                           "tags": [str(x)[:30] for x in (c.get("tags") or []) if str(x).strip()][:8],
                           "brilho": str(c.get("brilho", "")) if c.get("brilho") in ("branco", "escuro") else "",
                           "gif": re.sub(r"[^A-Za-z0-9_.\- ]", "", str(c.get("gif", "")))[:80]})
        fora = [f for f in (d.get("fora") or []) if f in C.POR_ID][:78]
        for c in cartas:
            if c["id"] not in fora:
                fora.append(c["id"])
        m = {"cartas": cartas, "pergunta": str(d.get("pergunta", ""))[:300], "fora": fora, "eventos": (d.get("eventos") or [])[-200:],
             "tiragem": re.sub(r"[^a-zA-Z0-9_-]", "", str(d.get("tiragem", "")))[:120],
             "treino": bool(d.get("treino")), "correta": str(d.get("correta", ""))[:120],
             "rotulo": d.get("rotulo") if d.get("rotulo") in ("nome", "numero", "nada") else "nome", "tracado": bool(d.get("tracado", True)),"revisao":atual["revisao"]+1}     # tiragem modelo (só dá nome às posições)
        if perfil != VISITANTE:
            self._gravar_arq(f"mesa_{perfil}.json", m)
        m["chances"] = TR.chances_sem_repor(fora)
        return m

    def embaralhei(self, perfil):
        perfil = self._perfil_ok(perfil, gravar=False)
        m = self.mesa(perfil)
        m["fora"] = [c["id"] for c in m["cartas"]]          # o que está na mesa continua fora do baralho
        m.setdefault("eventos", []).append({"quando": TR.agora(), "o_que": "embaralhei de novo"})
        m.pop("chances", None)
        return self.salvar_mesa(perfil, m)

    def guardar_mesa(self, perfil, selar, d):
        """Salvar no diário (fora do medidor) ou Selar e conferir em data (entra na série 'perguntas da vida')."""
        perfil = self._perfil_ok(perfil)
        m = self.mesa(perfil)
        if not m["cartas"]:
            raise ValueError("A mesa está vazia.")
        reg = {"id": "M" + datetime.datetime.now().strftime("%Y%m%d%H%M%S") + secrets.token_hex(2), "perfil": perfil, "quando": TR.agora(),
               "pergunta": m["pergunta"], "cartas": m["cartas"], "selado": bool(selar)}
        if selar:
            palpite = str(d.get("palpite", ""))
            if palpite not in ("sim", "nao"):
                raise ValueError("Para selar, diga a sua resposta: SIM ou NÃO.")
            if not m["pergunta"].strip():
                raise ValueError("Para selar, escreva a pergunta.")
            data = str(d.get("conferir_em", ""))
            try:
                dc = datetime.date.fromisoformat(data)
            except Exception:
                raise ValueError("Escolha a data para conferir.")
            if dc < datetime.date.today():
                raise ValueError("A data para conferir não pode ser no passado.")
            reg.update({"palpite": palpite, "conferir_em": data, "conferido": None, "conferido_quando": None})
            reg["impressao"] = hashlib.sha256(json.dumps([reg["pergunta"], palpite, data, reg["cartas"]], sort_keys=True).encode()).hexdigest()[:16].upper()
            r = self._gep({"acao": "episodio", "origem": "uso_programa", "entrada": f"mesa selada {reg['id']}: {reg['pergunta']}"[:600],
                           "nos": [{"nome": c["id"], "texto": C.POR_ID[c["id"]]["nome"], "camada": "cartas"} for c in reg["cartas"][:20]]
                           + [{"nome": "pulso_" + c["pulso"], "texto": "pulso " + c["pulso"], "camada": "pulsos"} for c in reg["cartas"][:20] if c["pulso"]]})
            reg["episodio"] = r["episodio"] if r else None
            sel = self._ler_arq("selados.json", {"selados": []})["selados"] + [reg]
            self._gravar_arq("selados.json", {"selados": sel})
        else:
            di = self._ler_arq("diario.json", {"diario": []})["diario"] + [reg]
            self._gravar_arq("diario.json", {"diario": di[-5000:]})
        return {"id": reg["id"], "selado": bool(selar), "impressao": reg.get("impressao")}

    def selados(self, perfil=None):
        s = self._ler_arq("selados.json", {"selados": []})["selados"]
        return [x for x in s if perfil is None or x["perfil"] == perfil]

    def conferir(self, sid, resposta):
        if resposta not in ("caiu", "nao_caiu", "nao_sei"):
            raise ValueError("Resposta: caiu, não caiu ou ainda não sei.")
        s = self.selados()
        x = next((y for y in s if y["id"] == sid), None)
        if x is None:
            raise ValueError("Leitura selada não encontrada.")
        if x["conferido"] in ("caiu", "nao_caiu"):
            raise ValueError("Já conferida.")
        if datetime.date.fromisoformat(x["conferir_em"]) > datetime.date.today():
            raise ValueError("Ainda não chegou a data marcada para conferir (" + x["conferir_em"] + ").")
        x["conferido"], x["conferido_quando"] = resposta, TR.agora()
        self._gravar_arq("selados.json", {"selados": s})
        if resposta != "nao_sei" and x.get("episodio"):
            acertou = (resposta == "caiu") == (x["palpite"] == "sim")
            self._gep({"acao": "feedback", "episodio": x["episodio"], "nota": TR.nota_pelo_acaso(acertou, 0.5),
                       "texto": f"conferido: {resposta}", "origem": "douglas_feedback"})
        return {"ok": True}

    # ------------------------------------------------------------------ blocos de treino e dado
    def blocos(self):
        return self._ler_arq("blocos.json", {"blocos": []})["blocos"]

    def _salvar_blocos(self, bs):
        self._gravar_arq("blocos.json", {"blocos": bs})

    def bloco_aberto(self, perfil):
        return next((b for b in reversed(self.blocos()) if b["perfil"] == perfil and b["estado"] in ("aberto", "completo_aguardando_cansaco")), None)

    def iniciar_bloco(self, perfil, d):
        perfil = self._perfil_ok(perfil)
        with self.trava:
            if self.bloco_aberto(perfil):
                raise ValueError("Já existe um bloco aberto. Termine ou feche como incompleto antes de começar outro.")
            b = TR.novo_bloco(perfil, str(d.get("tipo", "sim_nao")), d.get("tamanho", 30 if d.get("tipo") == "dado" else 20),
                              str(d.get("cansaco", "")), d.get("hipotese", ""))
            bs = self.blocos() + [b]
            self._salvar_blocos(bs)
        return TR.vista_bloco(b)

    def ver_bloco(self, perfil):
        b = self.bloco_aberto(self._perfil_ok(perfil, gravar=False)) if perfil != VISITANTE else None
        return TR.vista_bloco(b) if b else None

    def selar(self, perfil, d):
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self.blocos()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] == "aberto"), None)
            if b is None:
                raise ValueError("Nenhum bloco aberto.")
            t = TR.selar_palpite(b, d.get("n"), d.get("palpite"), d.get("confianca"), d.get("nota"), d.get("tempo_s"), d.get("pausas_s"), d.get("cartas"))
            self._salvar_blocos(bs)
        # grafo comum do motor de treino: o peso só muda pela diferença ao acaso
        hora = int(t["selado"][11:13])
        faixa = "madrugada" if hora < 6 else "manha" if hora < 12 else "tarde" if hora < 18 else "noite"
        nos = [{"nome": f"tipo_{b['tipo']}", "texto": TR.TIPOS[b["tipo"]]["nome"], "camada": "tipos"},
               {"nome": f"palpite_{b['tipo']}_{t['palpite']}", "texto": f"palpite {t['palpite']}", "camada": "palpites"},
               {"nome": f"cansaco_{b['cansaco_antes']}", "texto": f"cansaço declarado: {b['cansaco_antes']}", "tipo": "estado", "camada": "estados"},
               {"nome": f"hora_{faixa}", "texto": f"horário: {faixa}", "tipo": "estado", "camada": "estados"},
               {"nome": f"confianca_{t['confianca']}", "texto": f"confiança {t['confianca']}", "tipo": "estado", "camada": "estados"}]
        for c in t["cartas"][:10]:
            nos.append({"nome": f"tarot_{c['id']}", "texto": C.POR_ID[c["id"]]["nome"], "camada": "cartas"})
            if c["pulso"]:
                nos.append({"nome": f"pulso_{c['pulso']}", "texto": "pulso " + c["pulso"], "camada": "pulsos"})
        nos = list({n["nome"]: n for n in nos}.values())
        ep = self._gep_treino({"acao": "episodio", "origem": "uso_programa", "nos": nos,
                               "entrada": f"tarot {b['id']} #{t['n']} {b['tipo']} palpite={t['palpite']} alvo={t['alvo']} tempo={t['tempo_s']}s"})
        if ep:
            self._gep_treino({"acao": "feedback", "episodio": ep["episodio"], "nota": TR.nota_pelo_acaso(t["acertou"], b["acaso"]),
                              "texto": ("acertou" if t["acertou"] else "errou") + f" (acaso {b['acaso']:.3f})", "origem": "uso_programa"})
            with self.trava:
                bs = self.blocos()
                bb = next(x for x in bs if x["id"] == b["id"])
                next(x for x in bb["tentativas"] if x["n"] == t["n"])["episodio"] = ep["episodio"]
                self._salvar_blocos(bs)
        return {"tentativa": t, "acaso": b["acaso"], "bloco": TR.vista_bloco(b)}

    def revisar(self, perfil, n, texto):
        """revisão depois de ver a resposta: fica marcada e FORA da conta."""
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self.blocos()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] != "completo" and x["estado"] != "incompleto"), None) \
                or next((x for x in reversed(bs) if x["perfil"] == perfil), None)
            t = next((x for x in (b or {}).get("tentativas", []) if x["n"] == int(n)), None)
            if not t or not t["selado"]:
                raise ValueError("Só dá para revisar tentativa já revelada.")
            t["revisao"] = (str(texto)[:300] + f"  [revisão {TR.agora()}]") if texto else ""
            self._salvar_blocos(bs)
        return True

    def fechar(self, perfil, cansaco):
        perfil = self._perfil_ok(perfil)
        with self.trava:
            bs = self.blocos()
            b = next((x for x in reversed(bs) if x["perfil"] == perfil and x["estado"] in ("aberto", "completo_aguardando_cansaco")), None)
            if b is None:
                raise ValueError("Nenhum bloco aberto.")
            r = TR.fechar_bloco(b, cansaco)
            self._salvar_blocos(bs)
        return r

    def resultado(self, bid):
        b = next((x for x in self.blocos() if x["id"] == bid), None)
        if b is None:
            raise ValueError("bloco não encontrado")
        if b["estado"] == "aberto":
            raise ValueError("O bloco ainda está aberto.")
        return TR.resultado_bloco(b)

    def lista_blocos(self, perfil):
        return [{k: v for k, v in TR.resultado_bloco(b).items() if k not in ("tentativas", "tempos")} | {"criado": b["criado"]}
                for b in reversed(self.blocos()) if b["perfil"] == perfil and b["estado"] in ("completo", "incompleto")][:100]

    def precisao(self, perfil):
        return TR.precisao([b for b in self.blocos() if b["estado"] in ("completo", "incompleto")], self.selados(), self._perfil_ok(perfil, gravar=False))

    def agenda(self, perfil, mes):
        perfil = self._perfil_ok(perfil, gravar=False)
        try:
            ano, m = (int(x) for x in str(mes).split("-")[:2])
            datetime.date(ano, m, 1)
        except Exception:
            hoje = datetime.date.today()
            ano, m = hoje.year, hoje.month
        pref = f"{ano:04d}-{m:02d}"
        dias = {}
        for b in self.blocos():
            if b["perfil"] == perfil and b["criado"].startswith(pref):
                d = dias.setdefault(b["criado"][:10], {"blocos": 0, "tentativas": 0, "minutos": 0.0, "incompleto": 0, "cansado": 0})
                d["blocos"] += 1
                d["tentativas"] += sum(1 for t in b["tentativas"] if t["selado"])
                d["minutos"] += sum((t["tempo_s"] or 0) for t in b["tentativas"]) / 60
                d["incompleto"] += 1 if b["estado"] == "incompleto" else 0
                d["cansado"] += 1 if b.get("cansaco_fim") in ("cansado", "exausto") else 0
        for d in dias.values():
            d["minutos"] = round(d["minutos"], 1)
        hoje = datetime.date.today().isoformat()
        pend = [{"id": s["id"], "pergunta": s["pergunta"], "palpite": s["palpite"], "conferir_em": s["conferir_em"], "impressao": s["impressao"],
                 "pode": s["conferir_em"] <= hoje, "conferido": s["conferido"]} for s in self.selados(perfil) if s["conferido"] in (None, "nao_sei")]
        return {"mes": pref, "dias": dias, "pendentes": pend, "sorteios_sem_retorno": sum(1 for l in self.historico() if not l["retorno"] and (l.get("pessoa") or "doug") == perfil)}
