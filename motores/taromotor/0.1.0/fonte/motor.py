# -*- coding: utf-8 -*-
"""TARÔ · motor do programa: tiragens, sorteio com semente gravada, histórico, retorno com carta de controle,
ligação com o ASTRAL, aprendizado pelo fio GEP do núcleo e exportação. Claude, 20/11/2026.

Tudo offline. Dados do programa em DADOS\\ (historico.json, pessoas.json, meus_sentidos.json, com cópia .bak).
Arquivos exportados em SAIDA\\. Nada é escrito no cérebro do Nerael."""
import datetime
import hashlib
import json
import os
import random
import re
import secrets
import threading

from . import cartas as C
from . import desenho as D
from . import astral_ponte as A
from .treino_api import TreinoAPI, VISITANTE
from .exercicios import ExerciciosAPI
from .aulas import AulasAPI
from .numeros import NumerosAPI
from .tiragens_proprias import TiragensPropriasAPI
from .manual_baralho import ManualBaralhoAPI
from . import tipos_baralho as TB

ALGORITMO_V2 = "taro-v2: random.Random('taro-v2|<tipo de baralho>|<semente>'), embaralha só as cartas do tipo, respeita o naipe de cada posição quando a tiragem pede, depois sorteia invertidas e controle"
ALGORITMO = "taro-v1: random.Random('taro-v1|<semente>'), embaralha as 78, pega as primeiras; depois sorteia invertidas, controle e lugar do controle"

from . import acervo as AC  # noqa: E402

# 21/11: as 31 tiragens do acervo (desenho V2, tela 14) + a carta do dia. As chaves antigas (uma, tres, cruz_celta, sim_nao)
# continuam iguais, então o histórico antigo abre do mesmo jeito.
TIRAGENS = {k: {"nome": nome, "grupo": grupo, "posicoes": pos} for k, (grupo, nome, pos) in AC.TIRAGENS.items()}
from .tiragens_expandidas import EXPANSOES
TIRAGENS.update(EXPANSOES)
TIRAGENS["do_dia"] = {"nome": "Carta do dia", "grupo": "dia", "posicoes": ["A carta do dia"]}
# 22/11: tiragens PRÓPRIAS de cada tipo de baralho (maiores, menores, figuras, decanos...), em dicionário à parte para não mudar as 32 de antes
TIRAGENS_BARALHO = {k: {"nome": v["nome"], "grupo": v["grupo"], "posicoes": v["posicoes"], "baralho": v["baralho"], "regras": v["regras"]}
                    for k, v in TB.TIRAGENS_TIPO.items()}


def _tir(k):
    return TIRAGENS[k] if k in TIRAGENS else TIRAGENS_BARALHO[k]


_ELEM = {"paus": "Fogo (Paus: ação, vontade)", "copas": "Água (Copas: sentimentos)", "espadas": "Ar (Espadas: mente, conflito)",
         "ouros": "Terra (Ouros: matéria, dinheiro)"}
_CORTE = {"Valete", "Cavaleiro", "Rainha", "Rei"}


def _resumo_tiragem(cartas):
    """(29/11, revisão do Claude) Padrões que o tarô tradicional lê na tiragem inteira, só contando: quantos arcanos maiores,
    naipe/elemento que domina, invertidas, cartas da corte e números repetidos. Só aparece com 3 cartas ou mais."""
    if len(cartas) < 3:
        return []
    n = len(cartas); out = []
    maiores = [c for c in cartas if c.get("naipe") == "maiores"]
    out.append(f"Arcanos maiores: {len(maiores)} de {n}" + (" (muitos: o assunto é de fase de vida, não do dia a dia)" if len(maiores) > n / 2 else
                                                            " (poucos: o assunto está nas mãos do dia a dia)" if not maiores else ""))
    naipes = {}
    for c in cartas:
        if c.get("naipe") in _ELEM:
            naipes[c["naipe"]] = naipes.get(c["naipe"], 0) + 1
    if naipes:
        top = max(naipes.values()); dom = [k for k, x in naipes.items() if x == top]
        if top >= 2 and len(dom) == 1:
            out.append(f"Elemento que domina: {_ELEM[dom[0]]}, {top} cartas")
        faltam = [k for k in _ELEM if k not in naipes]
        if n >= 6 and faltam:
            out.append("Elemento que falta: " + ", ".join(_ELEM[k].split(" (")[0] for k in faltam))
    inv = sum(1 for c in cartas if c.get("invertida"))
    out.append(f"Invertidas: {inv} de {n}" + (" (a energia está travada ou voltada para dentro)" if inv > n / 2 else ""))
    corte = [c["nome"] for c in cartas if str(c.get("numero")) in _CORTE]
    if corte:
        out.append("Cartas da corte (pessoas ou jeitos de agir): " + ", ".join(corte))
    nums = {}
    for c in cartas:
        k = str(c.get("numero"))
        if c.get("naipe") != "maiores" and k not in _CORTE:
            nums[k] = nums.get(k, 0) + 1
    rep = [f"{k} ({x} vezes)" for k, x in nums.items() if x >= 2]
    if rep:
        out.append("Número que se repete: " + ", ".join(rep))
    return out


TEMAS = {"geral": "Geral", "amor": "Amor", "trabalho": "Trabalho", "dinheiro": "Dinheiro", "saude": "Saúde", "espiritual": "Espiritual"}
RESPOSTAS = {"sim": 1.0, "parte": 0.5, "nao": 0.0}
SN_TEXTO = {"sim": "SIM", "nao": "NÃO", "talvez": "TALVEZ"}


def sortear(semente, n, invertidas=True):
    """Puro e repetível: a mesma semente dá sempre as mesmas cartas, a mesma carta de controle e o mesmo lugar dela."""
    rng = random.Random(f"taro-v1|{int(semente)}")
    baralho = [c["id"] for c in C.CARTAS]
    rng.shuffle(baralho)
    escolhidas = baralho[:n]
    inv = [rng.random() < 0.5 if invertidas else False for _ in escolhidas]
    controle = {"id": baralho[n], "invertida": rng.random() < 0.5 if invertidas else False, "ordem": rng.randrange(n + 1)}
    return [{"id": i, "invertida": v} for i, v in zip(escolhidas, inv)], controle


def semente_do_dia(pessoa_id, dia):
    return int(hashlib.sha256(f"taro-dia|{pessoa_id or 'doug'}|{dia}".encode()).hexdigest()[:8], 16)


def _ler(caminho, padrao):
    for c in (caminho, caminho + ".bak"):
        try:
            with open(c, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            continue
    return padrao


def _gravar(caminho, dados):
    bruto = json.dumps(dados, ensure_ascii=False, indent=1).encode("utf-8")
    tmp = caminho + ".tmp"
    with open(tmp, "wb") as f:
        f.write(bruto)
        f.flush()
        os.fsync(f.fileno())
    if os.path.exists(caminho):
        import shutil
        try:
            with open(caminho,encoding="utf8") as f:json.load(f)
            shutil.copyfile(caminho,caminho+".bak.tmp")
            os.replace(caminho+".bak.tmp",caminho+".bak")
        except (OSError,ValueError):pass  # não sobrescreve backup saudável com arquivo inválido
    os.replace(tmp, caminho)


class Taro(TreinoAPI, ExerciciosAPI, AulasAPI, NumerosAPI, TiragensPropriasAPI, ManualBaralhoAPI):
    def __init__(self, pasta_dados, gep=None, gep_treino=None):
        self.dados = pasta_dados
        os.makedirs(pasta_dados, exist_ok=True)
        self.gep = gep                  # tarot.gep.sqlite (cartas, sentidos, posições, pulsos)
        self.gep_treino = gep_treino    # motor_treino.gep.sqlite (tempo, cansaço, acaso; comum a 11, 12 e 30)
        self.trava = threading.RLock()
        self.aviso_gep = ""
        self.tp_carregar()              # tiragens próprias do doug entram na lista

    # ------------------------------------------------------------------ arquivos
    def _arq(self, nome):
        return os.path.join(self.dados, nome)

    def _ler_arq(self, nome, padrao):
        return _ler(self._arq(nome), padrao)

    def _gravar_arq(self, nome, dados):
        with self.trava:
            _gravar(self._arq(nome), dados)

    def _pedir(self, fio, pedido):
        """um só caminho para os dois grafos (o SUTIL apontou a cópia em 21/11). Sem grafo o programa segue;
        o aviso fica guardado e aparece em Config."""
        if not fio:
            return None
        try:
            return fio.pedir(pedido)
        except Exception as e:
            self.aviso_gep = str(e)
            return None

    def _gep_treino(self, pedido):
        return self._pedir(self.gep_treino, pedido)

    def historico(self):
        return _ler(self._arq("historico.json"), {"leituras": []})["leituras"]

    def _salvar_hist(self, leituras):
        _gravar(self._arq("historico.json"), {"leituras": leituras})

    def pessoas(self):
        return _ler(self._arq("pessoas.json"), {"pessoas": []})["pessoas"]

    def meus_sentidos(self, perfil="doug"):
        if perfil == "doug":
            return _ler(self._arq("meus_sentidos.json"), {})
        return _ler(self._arq("sentidos_perfis.json"), {}).get(perfil, {})

    def _tiragens_dict(self):
        return TIRAGENS

    def _gep(self, pedido):
        return self._pedir(self.gep, pedido)

    # ------------------------------------------------------------------ pessoas
    def salvar_pessoa(self, d):
        nome = str(d.get("nome", "")).strip()[:60]
        if not nome:
            raise ValueError("Escreva o nome.")
        nasc = str(d.get("nascimento", "") or "").strip()
        if nasc:
            try:
                datetime.date.fromisoformat(nasc)
            except Exception:
                raise ValueError("Data de nascimento no formato AAAA-MM-DD (ou deixe em branco).")
        tipo = "dono" if str(d.get("id")) == "doug" else "terceiro"
        hora = str(d.get("hora", "") or "").strip()
        if hora and not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", hora):
            raise ValueError("Hora no formato HH:MM (ou deixe em branco).")
        with self.trava:
            ps = self.pessoas()
            pid = str(d.get("id") or "") or "p" + secrets.token_hex(4)
            if pid == VISITANTE or not re.match(r"^[a-z0-9]{1,20}$", pid):
                raise ValueError("identificador de perfil inválido")
            antigo = next((p for p in ps if p["id"] == pid), {})
            mao = str(d.get("mao", "") or "").strip()
            if mao not in ("", "direita", "esquerda", "ambas"):
                raise ValueError("Mão que tira: direita, esquerda ou ambas (ou deixe em branco).")
            bp = str(d.get("baralho_padrao", "") or "").strip()
            if bp and bp not in TB.TIPOS:
                raise ValueError("Baralho padrão desconhecido.")
            novo = {"id": pid, "nome": nome, "tipo": tipo, "nascimento": nasc, "hora": hora, "mao": mao, "baralho_padrao": bp}
            senha = str(d.get("senha") or "")
            if senha:                                   # senha do perfil (desenho: terceiro com senha); só o resumo é guardado
                if len(senha) < 4:
                    raise ValueError("A senha precisa ter pelo menos 4 caracteres.")
                novo["senha"] = _resumo_senha(senha)
            elif antigo.get("senha") and not d.get("tirar_senha"):
                novo["senha"] = antigo["senha"]
            ps = [p for p in ps if p["id"] != pid] + [novo]
            _gravar(self._arq("pessoas.json"), {"pessoas": ps})
        return pid

    def tem_senha(self, pid):
        return bool(next((p for p in self.pessoas() if p["id"] == pid), {}).get("senha"))

    def conferir_senha(self, pid, senha):
        p = next((p for p in self.pessoas() if p["id"] == pid), None)
        if not p or not p.get("senha"):
            return True
        return secrets.compare_digest(_resumo_senha(str(senha or ""), p["senha"]["sal"])["resumo"], p["senha"]["resumo"])

    def apagar_pessoa(self, pid, motivo=""):
        motivo = str(motivo or "").strip()[:200]
        if pid == "doug":
            raise ValueError("O perfil do dono não se apaga.")
        if not motivo:
            raise ValueError("Escreva o motivo para apagar o perfil (fica registrado).")
        with self.trava:
            ps = self.pessoas()
            sai = next((p for p in ps if p["id"] == pid), None)
            if not sai:
                raise ValueError("perfil não encontrado")
            ps = [p for p in ps if p["id"] != pid]
            _gravar(self._arq("pessoas.json"), {"pessoas": ps})
            reg = _ler(self._arq("perfis_apagados.json"), {"apagados": []})
            reg["apagados"].append({"id": pid, "nome": sai["nome"], "motivo": motivo, "quando": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
            _gravar(self._arq("perfis_apagados.json"), reg)
        return True

    def pessoa(self, pid):
        return next((p for p in self.perfis() if p["id"] == pid), None) if pid else None

    # ------------------------------------------------------------------ tiragem
    def tirar(self, d):
        tiragem = str(d.get("tiragem", "tres"))
        if tiragem not in TIRAGENS and tiragem not in TIRAGENS_BARALHO:
            raise ValueError("tiragem desconhecida: " + tiragem)
        tema = str(d.get("tema", "geral"))
        if tema not in TEMAS:
            tema = "geral"
        pessoa = self.pessoa(d.get("pessoa"))
        invertidas = bool(d.get("invertidas", True))
        pergunta = str(d.get("pergunta", "")).strip()[:300]
        hoje = datetime.date.today().isoformat()
        if tiragem == "do_dia":
            semente = semente_do_dia(pessoa["id"] if pessoa else None, hoje)
            invertidas = True
            with self.trava:                       # a carta do dia é uma só por dia e por pessoa
                for l in self.historico():
                    if l["tiragem"] == "do_dia" and l["quando"][:10] == hoje and l.get("pessoa") == (pessoa["id"] if pessoa else None):
                        return self.ver(l["id"])
            pergunta = pergunta or "Carta do dia"
        else:
            bruta = d.get("semente")
            if bruta in (None, ""):
                semente = secrets.randbelow(10 ** 9)
            else:
                try:
                    semente = int(str(bruta).strip())
                except ValueError:
                    raise ValueError("A semente precisa ser um número inteiro.")
                if not 0 <= semente < 10 ** 12:
                    raise ValueError("Semente fora do intervalo (0 a 999.999.999.999).")
        n = len(_tir(tiragem)["posicoes"])
        tdef = _tir(tiragem)
        baralho = str(d.get("baralho") or (tdef.get("baralho") or ["completo_78"])[0])
        if baralho not in TB.TIPOS:
            raise ValueError("tipo de baralho desconhecido: " + baralho)
        if tdef.get("baralho") and baralho not in tdef["baralho"]:
            raise ValueError(f"A tiragem «{tdef['nome']}» não serve para o baralho «{TB.TIPOS[baralho]['nome']}».")
        if baralho == "completo_78" and not tdef.get("regras"):
            cartas, controle = sortear(semente, n, invertidas)           # o jeito de antes: as leituras antigas se repetem igual
            alg = ALGORITMO
        else:
            cartas, controle = TB.sortear_tipo(semente, baralho, n, invertidas, tdef.get("regras"))
            alg = ALGORITMO_V2
        for i, c in enumerate(cartas):
            c["posicao"] = i
        agora = datetime.datetime.now()
        leitura = {"id": "L" + agora.strftime("%Y%m%d%H%M%S") + secrets.token_hex(2), "quando": agora.strftime("%Y-%m-%d %H:%M:%S"),
                   "pessoa": pessoa["id"] if pessoa else None, "pessoa_nome": pessoa["nome"] if pessoa else "",
                   "pergunta": pergunta, "tema": tema, "tiragem": tiragem, "tiragem_snapshot": {"nome":tdef["nome"],"posicoes":list(tdef["posicoes"])}, "semente": semente, "algoritmo": alg, "baralho": baralho,
                   "invertidas": invertidas, "cartas": cartas, "controle": controle, "retorno": None,
                   "repete": str(d.get("repete") or "")[:40] or None}
        ctx=d.get('acervo_snapshot') or {}
        if ctx.get('nome'):
            ids={c['id'] for c in cartas}
            leitura['acervo_snapshot']={'nome':ctx['nome'],'titulo':ctx['titulo'],'cartas':{cid:c for cid,c in ctx['cartas'].items() if cid in ids}}
        if tiragem == "sim_nao":
            leitura["sim_nao"] = self._sim_nao(cartas)
        if str(d.get("pessoa")) == VISITANTE:       # visitante: mostra, mas não grava nada
            leitura.update({"pessoa": VISITANTE, "pessoa_nome": "Visitante", "visitante": True, "episodio": None})
            return self._vista(leitura)
        r = self._gep({"acao": "episodio", "origem": "uso_programa", "entrada": f"tiragem {tiragem} tema {tema} semente {semente}",
                       "nos": [{"nome": f"tiragem_{tiragem}", "texto": _tir(tiragem)["nome"], "tipo": "receita", "camada": "tiragens"},
                               {"nome": f"tema_{tema}", "texto": f"assunto da pergunta: {tema}", "camada": "temas"}]
                       + [{"nome": f"{c['id']}", "texto": C.POR_ID[c["id"]]["nome"], "camada": "cartas"} for c in cartas]})
        leitura["episodio"] = r["episodio"] if r else None
        with self.trava:
            h = self.historico()
            h.append(leitura)
            self._salvar_hist(h[-5000:])
        return self.ver(leitura["id"])

    @staticmethod
    def _sim_nao(cartas):
        votos = [C.resposta_sim_nao(C.POR_ID[c["id"]], c["invertida"]) for c in cartas]
        s, n = votos.count("sim"), votos.count("nao")
        final = "sim" if s > n and s >= 2 else ("nao" if n > s and n >= 2 else "talvez")
        return {"votos": votos, "resposta": final, "conta": f"{s} sim, {n} não, {votos.count('talvez')} talvez → {SN_TEXTO[final]} (maioria de 2)"}

    def _leitura(self, lid):
        l = next((x for x in self.historico() if x["id"] == lid), None)
        if l is None:
            raise ValueError("Leitura não encontrada.")
        return l

    def _carta_vista(self, cid, invertida, stats=None, meus=None):
        c = C.POR_ID[cid]
        meus = self.meus_sentidos() if meus is None else meus
        st = (stats or {}).get(cid, {})
        return {"id": cid, "nome": c["nome"], "naipe": c["naipe"], "numero": c["numero"], "astro": c["astro"], "invertida": invertida,
                "sentido": C.sentido(c, invertida), "normal": c["normal"], "invertido": c["invertido"],
                "meu_sentido": meus.get(cid, {}).get("invertido" if invertida else "normal", ""),
                "sim_nao": C.resposta_sim_nao(c, invertida), "svg": D.svg_carta(cid), "historico": st,
                "areas": AC.sentidos_area(cid, invertida)}

    def ver(self, lid):
        return self._vista(self._leitura(lid))

    def _vista(self, l):
        stats = self.estatisticas()["por_carta"] if (l.get("pessoa") or "doug") == "doug" else {}
        meus = self.meus_sentidos(l.get("pessoa") or "doug")
        snapshot=l.get("tiragem_snapshot") or _tir(l["tiragem"])
        pos = snapshot["posicoes"]
        out = {k: v for k, v in l.items() if k != "controle"}            # o controle fica escondido até o retorno
        out["tiragem_nome"] = snapshot["nome"]
        out["baralho_nome"] = TB.TIPOS[l.get("baralho") or "completo_78"]["nome"]
        out["tema_nome"] = TEMAS.get(l["tema"], l["tema"])
        out["cartas"] = [dict(self._carta_vista(c["id"], c["invertida"], stats, meus), posicao=pos[c["posicao"]] if 0<=c["posicao"]<len(pos) else f"Posição histórica {c['posicao']+1}") for c in l["cartas"]]
        ctx=l.get('acervo_snapshot') or {}
        for c in out['cartas']:
            item=ctx.get('cartas',{}).get(c['id'],{})
            c.update({'foto_acervo':f"/baralho/{ctx['nome']}/{item['foto']}" if item.get('foto') else '', 'manual':item.get('manual',''),'fonte_manual':item.get('fonte_manual',''),'regioes_simbolicas':item.get('regioes',[])})
        from .evolucao import contexto
        out["contexto_relacional"]=contexto(out["cartas"],l["tema"],l.get("pergunta",""))
        if l["retorno"]:
            out["controle"] = dict(self._carta_vista(l["controle"]["id"], l["controle"]["invertida"], stats, meus), resposta=l["retorno"]["controle"])
        return out

    # ------------------------------------------------------------------ retorno (fez sentido / não), com controle
    def retorno_itens(self, lid):
        l = self._leitura(lid)
        textos = [C.sentido(C.POR_ID[c["id"]], c["invertida"]) for c in l["cartas"]]
        ct = l["controle"]
        textos.insert(ct["ordem"], C.sentido(C.POR_ID[ct["id"]], ct["invertida"]))
        return {"id": lid, "ja_respondido": bool(l["retorno"]), "itens": [{"n": i + 1, "texto": t} for i, t in enumerate(textos)],
                "pergunta": l["pergunta"], "quando": l["quando"]}

    def gravar_retorno(self, lid, respostas):
        with self.trava:
            h = self.historico()
            l = next((x for x in h if x["id"] == lid), None)
            if l is None:
                raise ValueError("Leitura não encontrada.")
            if l["retorno"]:
                raise ValueError("Esta leitura já tem retorno (o primeiro retorno vale; assim o controle não se perde).")
            n = len(l["cartas"])
            if not isinstance(respostas, list) or len(respostas) != n + 1 or any(r not in RESPOSTAS for r in respostas):
                raise ValueError(f"Responda os {n + 1} itens com sim, em parte ou não.")
            ordem = l["controle"]["ordem"]
            r_ctrl = respostas[ordem]
            r_reais = respostas[:ordem] + respostas[ordem + 1:]
            nota = sum(RESPOSTAS[r] for r in r_reais) / n
            l["retorno"] = {"quando": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "cartas": r_reais, "controle": r_ctrl, "nota": round(nota, 3)}
            self._salvar_hist(h)
        # aprendizado no grafo (fora da trava: o fio GEP pode demorar)
        tema = l["tema"]
        for c, r in zip(l["cartas"], r_reais):
            ep = self._gep({"acao": "episodio", "origem": "douglas_feedback", "entrada": f"retorno {lid}: {C.POR_ID[c['id']]['nome']} = {r}",
                            "nos": [{"nome": f"{c['id']}", "texto": C.POR_ID[c["id"]]["nome"], "camada": "cartas"},
                                    {"nome": "sentido_invertido" if c["invertida"] else "sentido_normal", "texto": "carta invertida" if c["invertida"] else "carta em pé", "camada": "sentidos"},
                                    {"nome": f"pos_{l['tiragem']}_{c['posicao'] + 1}", "texto": _tir(l["tiragem"])["posicoes"][c["posicao"]], "camada": "posicoes"},
                                    {"nome": f"tema_{tema}", "texto": f"assunto da pergunta: {tema}", "camada": "temas"}]})
            if ep:
                self._gep({"acao": "feedback", "episodio": ep["episodio"], "nota": RESPOSTAS[r], "texto": f"fez sentido: {r}", "origem": "douglas_feedback"})
        ct = l["controle"]
        ep = self._gep({"acao": "episodio", "origem": "douglas_feedback", "entrada": f"retorno {lid}: controle {C.POR_ID[ct['id']]['nome']} = {r_ctrl}",
                        "nos": [{"nome": f"{ct['id']}", "texto": C.POR_ID[ct["id"]]["nome"], "camada": "cartas"},
                                {"nome": "controle", "texto": "carta de controle", "camada": "controle"},
                                {"nome": f"tema_{tema}", "texto": f"assunto da pergunta: {tema}", "camada": "temas"}]})
        if ep:
            self._gep({"acao": "feedback", "episodio": ep["episodio"], "nota": RESPOSTAS[r_ctrl], "texto": "controle", "origem": "douglas_feedback"})
        if l.get("episodio"):
            self._gep({"acao": "feedback", "episodio": l["episodio"], "nota": nota, "texto": f"retorno da leitura {lid}", "origem": "douglas_feedback"})
        c = C.POR_ID[ct["id"]]
        return {"controle": {"n": ordem + 1, "nome": c["nome"], "invertida": ct["invertida"], "sentido": C.sentido(c, ct["invertida"]),
                             "resposta": r_ctrl, "svg": D.svg_carta(ct["id"])},
                "nota": round(nota, 3), "estatistica": self.estatisticas()["geral"]}

    def estatisticas(self):
        reais = {"sim": 0, "parte": 0, "nao": 0}
        ctrl = {"sim": 0, "parte": 0, "nao": 0}
        por = {}
        n_ret = 0
        for l in self.historico():
            r = l.get("retorno")
            if not r:
                continue
            n_ret += 1
            ctrl[r["controle"]] += 1
            for c, a in zip(l["cartas"], r["cartas"]):
                reais[a] += 1
                por.setdefault(c["id"], {"sim": 0, "parte": 0, "nao": 0})[a] += 1
        tr, tc = sum(reais.values()), sum(ctrl.values())
        tx_r = (reais["sim"] + reais["parte"] / 2) / tr if tr else None
        tx_c = (ctrl["sim"] + ctrl["parte"] / 2) / tc if tc else None
        if n_ret < 20:
            leitura = f"Ainda são {n_ret} retornos. Com menos de 20, a diferença entre as cartas da leitura e as de controle ainda é sorte."
        elif tx_r is not None and tx_c is not None and tx_r - tx_c > 0.1:
            leitura = "As cartas da leitura fazem mais sentido que as de controle (diferença acima de 0,10)."
        else:
            leitura = "As cartas da leitura e as de controle estão parecidas: por enquanto não dá para dizer que a leitura acerta mais que o acaso."
        return {"geral": {"retornos": n_ret, "reais": reais, "controle": ctrl, "taxa_reais": tx_r, "taxa_controle": tx_c,
                          "diferenca": (tx_r - tx_c) if tx_r is not None and tx_c is not None else None, "leitura": leitura},
                "por_carta": por}

    # ------------------------------------------------------------------ meu sentido (o doug escreve o dele)
    def salvar_meu_sentido(self, cid, invertida, texto, perfil="doug"):
        if cid not in C.POR_ID:
            raise ValueError("carta desconhecida")
        self._perfil_ok(perfil)
        texto = str(texto or "").strip()[:500]
        with self.trava:
            m = self.meus_sentidos(perfil)
            m.setdefault(cid, {})["invertido" if invertida else "normal"] = texto
            if perfil == "doug":
                _gravar(self._arq("meus_sentidos.json"), m)
            else:
                todos = self._ler_arq("sentidos_perfis.json", {})
                todos[perfil] = m
                self._gravar_arq("sentidos_perfis.json", todos)
        if texto and perfil == "doug":
            self._gep({"acao": "episodio", "origem": "douglas_feedback", "entrada": f"meu sentido para {C.POR_ID[cid]['nome']}: {texto}"[:600],
                       "nos": [{"nome": f"{cid}", "texto": C.POR_ID[cid]["nome"], "camada": "cartas"},
                               {"nome": "sentido_invertido" if invertida else "sentido_normal", "texto": "carta invertida" if invertida else "carta em pé", "camada": "sentidos"}]})
        return True

    def todas(self, perfil="doug"):
        stats = self.estatisticas()["por_carta"] if perfil == "doug" else {}
        meus = self.meus_sentidos(perfil)
        return [dict(self._carta_vista(c["id"], False, stats, meus), meu_invertido=meus.get(c["id"], {}).get("invertido", ""),
                     areas_inv=AC.sentidos_area(c["id"], True), correspondencias=TB.correspondencias(c["id"])) for c in C.CARTAS]

    # ------------------------------------------------------------------ ASTRAL
    def astral(self, d):
        p = self.pessoa(d.get("pessoa"))
        nasc = p["nascimento"] if p else str(d.get("nascimento", ""))
        hora = p["hora"] if p else str(d.get("hora", "") or "")
        try:
            datetime.date.fromisoformat(nasc)
        except Exception:
            raise ValueError("Escolha uma pessoa ou escreva a data de nascimento (AAAA-MM-DD).")
        r = A.cartas_do_sol(nasc, hora)
        hoje = A.cartas_do_sol(datetime.date.today().isoformat(), datetime.datetime.now().strftime("%H:%M"))
        return {"pessoa": p["nome"] if p else "", "nascimento": nasc, "hora": hora, "natal": r,
                "maior": self._carta_vista(r["maior"], False), "menor": self._carta_vista(r["menor"], False),
                "hoje": hoje, "hoje_maior": self._carta_vista(hoje["maior"], False), "hoje_menor": self._carta_vista(hoje["menor"], False),
                "astral_ligado": A.astral_ligado(), "erro_astral": A.ERRO_ASTRAL}

    # ------------------------------------------------------------------ exportar
    def textos(self, lid):
        v = self.ver(lid)
        cab = f"TARÔ · {v['tiragem_nome']} · {v['quando'][8:10]}/{v['quando'][5:7]}/{v['quando'][:4]} {v['quando'][11:16]}"
        linhas = [cab]
        if v["pessoa_nome"]:
            linhas.append(f"Para: {v['pessoa_nome']}")
        if v["pergunta"]:
            linhas.append(f"Pergunta: {v['pergunta']}")
        linhas.append(f"Assunto: {v['tema_nome']}")
        linhas.append("")
        for i, c in enumerate(v["cartas"], 1):
            linhas.append(f"{i}. {c['posicao']}: {c['nome']}{' (invertida)' if c['invertida'] else ''}")
            linhas.append(f"   {c['sentido']}" + (f"  | meu sentido: {c['meu_sentido']}" if c["meu_sentido"] else ""))
        res = _resumo_tiragem(v["cartas"])
        if res:
            linhas += ["", "Resumo da tiragem:"] + [f"   {x}" for x in res]
        if v.get("sim_nao"):
            linhas += ["", f"Resposta: {SN_TEXTO[v['sim_nao']['resposta']]} ({v['sim_nao']['conta']})"]
        linhas += ["", f"Semente: {v['semente']} (com a mesma semente, a tiragem se repete igual)",
                   "Leitura para reflexão; não é certeza."]
        texto = "\n".join(linhas)
        zap = [f"*TARÔ · {v['tiragem_nome']}*", f"_{v['quando'][8:10]}/{v['quando'][5:7]}/{v['quando'][:4]}_"]
        if v["pergunta"]:
            zap.append(f"Pergunta: {v['pergunta']}")
        for i, c in enumerate(v["cartas"], 1):
            zap.append(f"{i}. *{c['nome']}*{' (invertida)' if c['invertida'] else ''} ({c['posicao']}): {c['sentido']}")
        if v.get("sim_nao"):
            zap.append(f"*Resposta: {SN_TEXTO[v['sim_nao']['resposta']]}*")
        zap.append("Leitura para reflexão; não é certeza.")
        return texto, "\n".join(zap), v

    def svg_tiragem(self, lid):
        v = self.ver(lid)
        n = len(v["cartas"])
        W, H = 120, 200
        if v["tiragem"] == "cruz_celta":
            lug = [(260, 170, 0), (260, 170, 90), (260, 420, 0), (100, 170, 0), (260, -60, 0), (420, 170, 0),
                   (640, 520, 0), (640, 290, 0), (640, 60, 0), (640, -170, 0)]
            larg, alt, dx, dy = 800, 1010, 20, 260
        else:                                         # em linhas de até 7 cartas
            por_linha = min(n, 7)
            linhas = (n + por_linha - 1) // por_linha
            lug = [(30 + (i % por_linha) * 160, 40 + (i // por_linha) * 270, 0) for i in range(n)]
            larg, alt, dx, dy = max(400, 40 + por_linha * 160), 130 + linhas * 270, 0, 90
        partes = [f'<rect width="{larg}" height="{alt}" fill="#2b2335"/>',
                  f'<text x="20" y="34" font-size="22" fill="#f1e4c6" font-family="Constantia,Georgia,serif">{_esc(v["tiragem_nome"])} · {v["quando"][:16]}</text>']
        if v["pergunta"]:
            partes.append(f'<text x="20" y="62" font-size="15" fill="#d9cde8" font-family="Segoe UI,sans-serif">{_esc(v["pergunta"][:90])}</text>')
        for i, (c, (x, y, giro)) in enumerate(zip(v["cartas"], lug)):
            x, y = x + dx, y + dy
            rot = (180 if c["invertida"] else 0) + giro
            sv = c["svg"].replace("<svg ", f'<svg x="{x}" y="{y}" ', 1)
            partes.append(f'<g transform="rotate({rot} {x + W / 2} {y + H / 2})">{sv}</g>' if rot else sv)
            ly = y + H + 18 if giro == 0 else y + H + 30
            partes.append(f'<text x="{x + W / 2}" y="{ly}" text-anchor="middle" font-size="12" fill="#e8dcf3" font-family="Segoe UI,sans-serif">{i + 1}. {_esc(c["posicao"][:22])}</text>')
        partes.append(f'<text x="20" y="{alt - 14}" font-size="12" fill="#a99bb9" font-family="Segoe UI,sans-serif">Semente {v["semente"]} · desenho próprio do programa TARÔ</text>')
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}">{"".join(partes)}</svg>'

    def exportar(self, lid, formatos, pasta_saida):
        formatos = [f for f in (formatos or ["texto", "whatsapp", "json", "imagem"]) if f in ("texto", "whatsapp", "json", "imagem")]
        if not formatos:
            raise ValueError("Escolha pelo menos um formato.")
        texto, zap, v = self.textos(lid)
        nome = f"{v['quando'][:10].replace('-', '')}_{v['quando'][11:19].replace(':', '')}_{lid}"
        pasta = os.path.join(pasta_saida, nome)
        os.makedirs(pasta, exist_ok=True)
        feitos = []

        def grava(arq, conteudo):
            with open(os.path.join(pasta, arq), "w", encoding="utf-8", newline="\n") as f:
                f.write(conteudo)
            feitos.append(arq)
        if "texto" in formatos:
            grava("leitura.txt", texto)
        if "whatsapp" in formatos:
            grava("whatsapp.txt", zap)
        if "json" in formatos:
            limpo = {k: val for k, val in v.items() if k != "cartas"}
            limpo["cartas"] = [{k: c[k] for k in ("id", "nome", "posicao", "invertida", "sentido", "meu_sentido", "sim_nao", "astro")} for c in v["cartas"]]
            if "controle" in limpo:
                limpo["controle"] = {k: limpo["controle"][k] for k in ("id", "nome", "invertida", "sentido", "resposta")}
            grava("leitura.json", json.dumps(limpo, ensure_ascii=False, indent=2))
        if "imagem" in formatos:
            grava("leitura.svg", self.svg_tiragem(lid))
        return {"pasta": pasta, "pasta_rel": nome, "arquivos": feitos, "whatsapp": zap}

    # ------------------------------------------------------------------ resumo para a tela inicial
    def inicio(self):
        h = self.historico()
        return {"tiragens": {k: {"nome": t["nome"], "grupo": t["grupo"], "posicoes": t["posicoes"], **{x:t[x] for x in ("forma","descricao","fonte") if x in t}} for k, t in TIRAGENS.items() if not t.get("oculta")}, "temas": TEMAS,
                "baralhos": {k: {"nome": t["nome"], "n": t["n"], "descricao": t["descricao"]} for k, t in TB.TIPOS.items()},
                "tiragens_baralho": {k: {"nome": t["nome"], "grupo": t["grupo"], "posicoes": t["posicoes"], "baralho": t["baralho"], "regras": t["regras"]} for k, t in TIRAGENS_BARALHO.items()},
                "metodos_conversao": TB.METODOS, "escolas": TB.ESCOLAS,
                "pessoas": self.perfis(), "leituras": len(h), "sem_retorno": sum(1 for l in h if not l["retorno"]),
                "astral_ligado": A.astral_ligado(), "erro_astral": A.ERRO_ASTRAL, "verso": D.svg_verso()}

    def lista(self, limite=200):
        out = []
        for l in reversed(self.historico()[-limite:]):
            out.append({"id": l["id"], "quando": l["quando"], "tiragem": (l.get("tiragem_snapshot") or _tir(l["tiragem"]))["nome"], "pergunta": l["pergunta"],
                        "pessoa": l.get("pessoa_nome", ""), "perfil": l.get("pessoa") or "doug", "tema": TEMAS.get(l["tema"], l["tema"]), "semente": l["semente"],
                        "cartas": ", ".join(C.POR_ID[c["id"]]["nome"] + (" (inv.)" if c["invertida"] else "") for c in l["cartas"]),
                        "retorno": l["retorno"]["nota"] if l["retorno"] else None})
        return out


def _resumo_senha(senha, sal=None):
    """PBKDF2-SHA256 com sal: a senha não fica guardada, só o resumo."""
    sal = sal or secrets.token_hex(16)
    r = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), bytes.fromhex(sal), 200_000).hex()
    return {"sal": sal, "resumo": r, "metodo": "pbkdf2_sha256_200k"}


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
