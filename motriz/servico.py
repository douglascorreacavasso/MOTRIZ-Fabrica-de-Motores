"""Regras do MOTRIZ: tudo que as telas fazem passa por aqui."""
import os, json, time, shutil, threading, zipfile, re, traceback, uuid
from .banco import Banco
from . import contrato as C, design as D, automatico as A, extrator as X, provas as P, treino as T
# pastas do sistema/usuário do Windows que não são programas (código de terceiros, cache, mídia)
SISTEMA = {"del", "System Volume Information", "Recovery", "Boot", "Config.Msi", "AppData", "Application Data", "Dados de Aplicativos", "Configurações Locais",
           "Cookies", "Recent", "SendTo", "Menu Iniciar", "Modelos", "Ambiente de Impressão", "Ambiente de Rede", "Meus Documentos", "Favorites", "Links",
           "Contacts", "Searches", "Saved Games", "3D Objects", "Music", "Pictures", "OneDrive", "npm-cache", "Windows", "Program Files", "Program Files (x86)",
           "ProgramData", "PerfLogs", "Intel", "AMD", "NVIDIA", "MSOCache", "Microsoft"}
EMBARCADOS_CANDIDATOS = [
    {'slug': 'ariadne', 'versao': '0.1.1'},
    {'slug': 'blackboard-operacional', 'versao': '0.1.0'},
    {'slug': 'composicao-visual', 'versao': '0.1.0'},
    {'slug': 'convergencia-competencias', 'versao': '0.1.0'},
    {'slug': 'coreldraw-render-raster', 'versao': '0.1.0'},
    {'slug': 'coreldraw-render-raster', 'versao': '0.1.1'},
    {'slug': 'coreldraw-vetor-editavel', 'versao': '0.1.0'},
    {'slug': 'coreldraw-vetor-editavel', 'versao': '0.1.1'},
    {'slug': 'critica-visual', 'versao': '0.1.0'},
    {'slug': 'desenho-estruturado', 'versao': '0.1.0'},
    {'slug': 'direcao-estilo-criativo', 'versao': '0.1.0'},
    {'slug': 'diretor-visual', 'versao': '0.1.0'},
    {'slug': 'diretor-visual', 'versao': '0.2.0'},
    {'slug': 'folha', 'versao': '0.1.1'},
    {'slug': 'harmonia-cromatica', 'versao': '0.1.0'},
    {'slug': 'identidade-visual', 'versao': '0.1.0'},
    {'slug': 'ilustracao-procedural', 'versao': '0.1.0'},
    {'slug': 'interoperabilidade-visual', 'versao': '0.1.0'},
    {'slug': 'janus', 'versao': '0.1.1'},
    {'slug': 'luz-material-visual', 'versao': '0.1.0'},
    {'slug': 'perspectiva-artistica', 'versao': '0.1.0'},
    {'slug': 'proteu', 'versao': '0.1.1'},
    {'slug': 'texturas-procedurais', 'versao': '0.1.0'},
]

class Fabrica:
    def __init__(self, raiz, raiz_programas=None):
        self.raiz = raiz; self.dir_motores = os.path.join(raiz, "motores"); self.dir_dados = os.path.join(raiz, "dados")
        self.dir_locais = os.path.join(raiz, "motores_locais")  # motores de pastas PRIVADAS: ficam só neste PC (fora do git e da base exportada)
        os.makedirs(self.dir_motores, exist_ok=True)
        self.b = Banco(os.path.join(self.dir_dados, "motriz.db"))
        self.cfg_arq = os.path.join(self.dir_dados, "config.json")
        self.cfg = json.load(open(self.cfg_arq, encoding="utf-8")) if os.path.exists(self.cfg_arq) else {}
        if raiz_programas:
            self.cfg["raiz_programas"] = raiz_programas; self.cfg["raizes"] = [raiz_programas] + [r for r in self.cfg.get("raizes", []) if r != raiz_programas]
        self.cfg.setdefault("raiz_programas", os.path.join(os.path.expanduser("~"), "Documents", "GitHub")); self._salvar_cfg()
        self.trabalhos = {}; self._sem = threading.Semaphore(2)
        if not self.b.q("SELECT 1 FROM nos LIMIT 1"): D.semear(self.b)
        base = os.path.join(self.dir_dados, "base_aprendida.json")
        if not self.b.q("SELECT 1 FROM motores LIMIT 1"):
            if os.path.exists(base): self.importar_base(base)
            else: self._semear_motores()
        self.registrar_embarcados()
        from .seed_robodk import bootstrap as seed_publico
        self.experiencia_publica = seed_publico(self)
    def registrar_embarcados(self):
        """Importacao de inicializacao opt-in; apenas contratos candidatos explicitamente autorizados.
        A bancada/importacao manual continua independente. Sem lista valida, nao abre pastas embarcadas."""
        itens = self.cfg.get("motores_embarcados_autorizados", EMBARCADOS_CANDIDATOS)
        if not isinstance(itens, list) or len(itens) > 10000: return []
        autorizados = set()
        for item in itens:
            if not isinstance(item, dict) or set(item) != {"slug", "versao"}: return []
            sl, v = item["slug"], item["versao"]
            if not isinstance(sl, str) or not re.fullmatch(r"[a-z0-9_-]{1,80}", sl): return []
            if not isinstance(v, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v): return []
            autorizados.add((sl, v))
        tem = {(r["slug"], r["versao"]) for r in self.b.q("SELECT slug,versao FROM versoes")}
        novos = []
        for sl, v in sorted(autorizados - tem):
            # Canonicalize the trusted root first (Windows temp paths can have 8.3 aliases).
            # Only a direct child of the resolved root is allowed; a redirected motor is refused.
            raiz_motores = os.path.realpath(self.dir_motores)
            pasta = os.path.join(raiz_motores, sl, v)
            if os.path.normcase(os.path.realpath(pasta)) != os.path.normcase(pasta): continue
            prova = os.path.join(pasta, "prova_de_fabrica.json")
            contrato = os.path.join(pasta, "motor.json")
            if not os.path.isfile(prova) or not os.path.isfile(contrato): continue
            if any(os.path.normcase(os.path.realpath(x)) != os.path.normcase(x) for x in (prova, contrato)): continue
            try:
                with open(prova, encoding="utf-8") as h: pr = json.load(h)
                if pr.get("aprovado") is not True or pr.get("estado_distribuicao") != "candidata": continue
                c = C.ler(pasta)
                if c.get("versao") != v or C.validar(c): continue
                self.registrar(sl, c, v, pasta, estado="candidata")
                self.b.x("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,?)", (sl, v, pr.get("quando", time.time()), json.dumps(pr, ensure_ascii=False), 1))
                novos.append(sl)
            except Exception: traceback.print_exc()
        return novos
    def _salvar_cfg(self):
        json.dump(self.cfg, open(self.cfg_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ------------------------------------------------------------- registro
    def registrar(self, sl, c, versao, pasta, estado="ativa", svg=None, programa=None):
        ag = time.time(); pal = c.get("paleta") or D.paleta(c.get("categoria", "geral"), self._matizes(), self.b)
        svg = svg or (open(os.path.join(pasta, "icone.svg"), encoding="utf-8").read() if pasta and os.path.exists(os.path.join(pasta, "icone.svg")) else D.icone_svg(c.get("categoria", "geral"), pal))
        ex = self.b.q("SELECT slug FROM motores WHERE slug=?", (sl,))
        if not ex:
            self.b.x("INSERT INTO motores VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (sl, c["nome"], c.get("categoria", "geral"), c.get("descricao", ""), c.get("origem", "proprio"),
                     json.dumps(c.get("pais", []), ensure_ascii=False), versao if estado == "ativa" else None, svg, json.dumps(pal, ensure_ascii=False),
                     c.get("estado_registro", "ok"), programa or c.get("programa"), ag, ag))
        self.b.x("INSERT OR REPLACE INTO versoes VALUES(?,?,?,?,?,?,?,?)", (sl, versao, estado, os.path.relpath(pasta, self.raiz).replace("\\", "/") if pasta else None, json.dumps(c, ensure_ascii=False),
                 json.dumps(C.parametros_padrao(c), ensure_ascii=False), c.get("nota_versao", ""), ag))
        if estado == "ativa": self.b.x("UPDATE motores SET versao_ativa=?, atualizado=? WHERE slug=?", (versao, ag, sl))
        self.b.log(sl, f"versão {versao} registrada ({estado})")
    def _matizes(self):
        return [json.loads(r["paleta"]).get("matiz") for r in self.b.q("SELECT paleta FROM motores") if r["paleta"]]
    def _semear_motores(self):
        for m in json.load(open(os.path.join(self.dir_dados, "motores_conhecidos.json"), encoding="utf-8")):
            sl = C.slug(m["nome"]); pasta = os.path.join(self.dir_motores, sl, m["versao"])
            c = {"nome": m["nome"], "versao": m["versao"], "categoria": m["categoria"], "descricao": m["descricao"], "origem": "registrado",
                 "estado_registro": "pacote local", "entradas": [], "saidas": [], "parametros": [], "consumidores": m["consumidores"],
                 "nota": "Motor registrado a partir da ficha de 17/12/2026. O código está no pacote local do autor; importe pela Bancada ou pelo Extrator."}
            C.gravar(pasta, c)
            ics = os.path.join(self.dir_dados, "icones_motores.json"); ics = json.load(open(ics, encoding="utf-8")) if os.path.exists(ics) else {}
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><image href="{ics[sl]}" width="128" height="128"/></svg>' if sl in ics else None
            self.registrar(sl, c, m["versao"], pasta, svg=svg)
            mm = self.b.no("motor", m["nome"], {"slug": sl}); self.b.liga(mm, self.b.no("conceito", m["categoria"]), "é_do_conceito")
            for p in m["consumidores"]:
                self.b.x("INSERT OR REPLACE INTO consumo VALUES(?,?,?)", (p, sl, m["versao"])); self.b.liga(self.b.no("programa", p), mm, "usa")
        demos = [("ECO", "Acha padrões raros numa série de valores e mede se é padrão real ou acaso: limpar ruído, suavizar, resumo estatístico e comparar com o acaso por permutação.", None),
                 ("PRISMA", "Gera uma paleta de cores harmônica a partir de um matiz para ícones e telas de design.", None),
                 ("PULSO", "Lê um texto, divide em palavras, conta frequência e mede o sentimento positivo ou negativo.", None)]
        for nome, desc, fl in demos:
            try:
                sl, v, pasta, c, plano, svg = A.construir(self.dir_motores, desc, fl, nome, self.b); self.registrar(sl, c, v, pasta, svg=svg)
            except Exception: traceback.print_exc()
        self._motor_limiar()
    def _motor_limiar(self):
        """Motor de demonstração com dados rotulados de verdade: o limiar certo é 0,62 e o padrão começa em 0,5 — o Treino precisa achar."""
        fl = {"nos": [{"id": "a", "rotulo": "entrada"}, {"id": "b", "rotulo": "normalizar"}, {"id": "c", "rotulo": "estatistica"}, {"id": "d", "rotulo": "classificar pelo limiar"}],
              "arestas": [["a", "b"], ["b", "c"], ["c", "d"]]}
        sl, v, pasta, c, plano, svg = A.construir(self.dir_motores, "Classifica uma série como alto ou baixo pela média normalizada, com limiar treinável.", fl, "LIMIAR", self.b)
        import random; r = random.Random(5); dados = []
        for i in range(60):
            mu = r.uniform(0.15, 0.85); vals = [min(1, max(0, r.gauss(mu, 0.12))) for _ in range(10)] + [0.0, 1.0]
            m = sum(vals) / len(vals)
            dados.append({"entrada": {"valores": [round(x, 4) for x in vals]}, "esperado": {"resultado": {"classe": "alto" if m >= 0.40 else "baixo"}}})
        json.dump(dados[6:], open(os.path.join(pasta, "dados_treino.json"), "w", encoding="utf-8"), ensure_ascii=False)
        c["exemplos"] = dados[:6]; c["descricao"] += " Vem com 60 exemplos rotulados (o limiar certo é 0,40; o padrão começa em 0,50 — o Treino precisa achar)."; C.gravar(pasta, c); self.registrar(sl, c, v, pasta, svg=svg)
    # ------------------------------------------------------------- consultas
    def resumo_catalogo(self):
        # Actual installed rows and files; independent from UI list load.
        rows = self.b.q("SELECT m.origem, v.pasta FROM motores m LEFT JOIN versoes v ON v.slug=m.slug AND v.versao=m.versao_ativa")
        jobs = list(self.trabalhos.values())
        return {"motores": len(rows),
                "executaveis": sum(bool(r["pasta"] and C.arquivo_motor(os.path.join(self.raiz, r["pasta"]))) for r in rows),
                "extraidos": sum(r["origem"] == "extraido" for r in rows),
                "rodando": sum(t["estado"] == "rodando" for t in jobs)}
    def motores(self):
        out = []
        for m in self.b.q("SELECT * FROM motores ORDER BY nome"):
            pr = self.b.q("SELECT aprovado,quando FROM provas WHERE slug=? ORDER BY id DESC LIMIT 1", (m["slug"],))
            cons = self.b.q("SELECT COUNT(*) n FROM consumo WHERE slug=?", (m["slug"],))[0]["n"]
            treinando = any(t["slug"] == m["slug"] and t["estado"] == "rodando" and t["tipo"] == "treino" for t in self.trabalhos.values())
            vv = self.b.q("SELECT pasta FROM versoes WHERE slug=? AND versao=?", (m["slug"], m["versao_ativa"]))
            exe = bool(vv) and bool(C.arquivo_motor(os.path.join(self.raiz, vv[0]["pasta"] or "")))
            saude = "treinando" if treinando else ("sem prova" if not pr else ("saudável" if pr[0]["aprovado"] else "falhando"))
            if not exe: saude = "só registro"
            out.append({**{k: m[k] for k in ("slug", "nome", "categoria", "descricao", "origem", "versao_ativa", "programa")},
                        "icone": m["icone_svg"], "paleta": json.loads(m["paleta"] or "{}"), "saude": saude, "falta": C.falta_para_rodar(os.path.join(self.raiz, vv[0]["pasta"] or "")) if exe else None, "consumidores": cons, "executavel": exe, "local": bool(vv) and str(vv[0]["pasta"] or "").startswith("motores_locais/")})
        return out
    def versao_pasta(self, sl, versao=None):
        if not versao: versao = self.b.q("SELECT versao_ativa FROM motores WHERE slug=?", (sl,))[0]["versao_ativa"]
        if not versao:
            r = self.b.q("SELECT versao FROM versoes WHERE slug=? ORDER BY criado DESC LIMIT 1", (sl,)); versao = r[0]["versao"]
        p = self.b.q("SELECT pasta FROM versoes WHERE slug=? AND versao=?", (sl, versao))[0]["pasta"]
        return versao, os.path.normpath(os.path.join(self.raiz, p))
    def detalhe(self, sl):
        m = self.b.q("SELECT * FROM motores WHERE slug=?", (sl,))
        if not m: raise KeyError("motor não encontrado")
        m = m[0]; versao, pasta = self.versao_pasta(sl)
        c = C.ler(pasta); arquivos = []
        for r, ds, fs in os.walk(pasta):
            for f in fs: arquivos.append(os.path.relpath(os.path.join(r, f), pasta).replace("\\", "/"))
        arq = C.arquivo_motor(pasta); codigo = open(arq, encoding="utf-8").read() if arq else ""
        return {"motor": {k: m[k] for k in ("slug", "nome", "categoria", "descricao", "origem", "versao_ativa", "programa", "estado")} | {"icone": m["icone_svg"], "paleta": json.loads(m["paleta"] or "{}")},
                "versao": versao, "contrato": c, "problemas": C.validar(c), "arquivos": sorted(arquivos), "codigo": codigo,
                "versoes": self.b.q("SELECT versao,estado,nota,criado FROM versoes WHERE slug=? ORDER BY criado", (sl,)),
                "provas": [dict(r, resultado=json.loads(r["resultado"])) for r in self.b.q("SELECT * FROM provas WHERE slug=? ORDER BY id DESC LIMIT 5", (sl,))],
                "treinos": [dict(r, curva=json.loads(r["curva"] or "[]"), resultado=json.loads(r["resultado"] or "{}")) for r in self.b.q("SELECT * FROM treinos WHERE slug=? ORDER BY id DESC LIMIT 5", (sl,))],
                "diario": self.b.q("SELECT quando,texto FROM diario WHERE slug=? ORDER BY id DESC LIMIT 15", (sl,)),
                "consumidores": self.b.q("SELECT programa,versao FROM consumo WHERE slug=?", (sl,)),
                "executavel": bool(codigo), "falta": C.falta_para_rodar(pasta), "pode_adaptar": c.get("origem") in ("extraido", "codigo_importado") and not codigo and c.get("linguagem") == "Python" and bool(c.get("funcao_principal")),
                "codigo_importado": self._importados(sl)}
    def _importados(self, sl):
        out = []
        for r in self.b.q("SELECT versao,estado,pasta,contrato,criado FROM versoes WHERE slug=? ORDER BY criado DESC", (sl,)):
            c = json.loads(r["contrato"] or "{}")
            if c.get("origem") == "codigo_importado":
                out.append({"versao": r["versao"], "estado": r["estado"], "fonte": c.get("fonte"), "arquivos": c.get("arquivos_fonte"), "linhas": c.get("linhas_fonte"),
                            "modulos": c.get("modulos", [])[:8], "suite": c.get("suite_do_autor"), "funcao_principal": c.get("funcao_principal"),
                            "arquivo_original": c.get("arquivo_original"), "observacao": c.get("observacao_importacao", "")})
        return out
    # ------------------------------------------------------------- versões
    def _bump(self, sl, base, tipo="patch"):
        vs = [r["versao"] for r in self.b.q("SELECT versao FROM versoes WHERE slug=?", (sl,))]
        a, b_, c_ = [int(x) for x in re.findall(r"\d+", base)[:3]]
        while True:
            nv = f"{a}.{b_ + 1}.0" if tipo == "minor" else f"{a}.{b_}.{c_ + 1}"
            if nv not in vs: return nv
            if tipo == "minor": b_ += 1
            else: c_ += 1
    def nova_versao(self, sl, base, mudar, nota, tipo="patch"):
        _, pasta = self.versao_pasta(sl, base); nv = self._bump(sl, base, tipo)
        np_ = os.path.join(self._base(sl), sl, nv); shutil.copytree(pasta, np_)
        c = C.ler(np_); c["versao"] = nv; c["nota_versao"] = nota; mudar(c, np_); C.gravar(np_, c)
        self.registrar(sl, c, nv, np_, estado="candidata"); return nv
    def salvar_parametros(self, sl, valores):
        versao, _ = self.versao_pasta(sl)
        def m(c, _p):
            for p in c.get("parametros", []):
                if p["nome"] in valores: p["padrao"] = type(p["padrao"])(valores[p["nome"]]) if not isinstance(p["padrao"], bool) else bool(valores[p["nome"]])
        return {"versao": self.nova_versao(sl, versao, m, "parâmetros ajustados na Bancada")}
    def salvar_codigo(self, sl, codigo):
        versao, _ = self.versao_pasta(sl)
        def m(c, p): open(C.arquivo_motor(p) or os.path.join(p, "motor.py"), "w", encoding="utf-8").write(codigo)
        return {"versao": self.nova_versao(sl, versao, m, "código editado na Bancada")}
    def ativar(self, sl, versao):
        pr = self.b.q("SELECT aprovado FROM provas WHERE slug=? AND versao=? ORDER BY id DESC LIMIT 1", (sl, versao))
        if not pr or not pr[0]["aprovado"]: raise ValueError("bloqueado: esta versão não tem prova aprovada. Rode o Banco de Provas antes.")
        ant = self.b.q("SELECT versao_ativa FROM motores WHERE slug=?", (sl,))[0]["versao_ativa"]
        rid = self.b.x("INSERT INTO retorno(quando,descricao,estado) VALUES(?,?,?)", (time.time(), json.dumps({"tipo": "ativar", "slug": sl, "antes": ant}), "aberto"))
        self.b.x("UPDATE versoes SET estado='arquivada' WHERE slug=? AND estado='ativa'", (sl,))
        self.b.x("UPDATE versoes SET estado='ativa' WHERE slug=? AND versao=?", (sl, versao))
        self.b.x("UPDATE motores SET versao_ativa=?,atualizado=? WHERE slug=?", (versao, time.time(), sl)); self.b.log(sl, f"versão {versao} ativada (antes {ant})")
        return {"ok": True, "retorno": rid}
    def alternar(self, programa, sl, versao):
        ant = self.b.q("SELECT versao FROM consumo WHERE programa=? AND slug=?", (programa, sl))
        rid = self.b.x("INSERT INTO retorno(quando,descricao,estado) VALUES(?,?,?)", (time.time(), json.dumps({"tipo": "alternar", "programa": programa, "slug": sl, "antes": ant[0]["versao"] if ant else None}), "aberto"))
        self.b.x("INSERT OR REPLACE INTO consumo VALUES(?,?,?)", (programa, sl, versao)); self.b.log(sl, f"{programa} passou a usar {versao}")
        return {"ok": True, "retorno": rid}
    def voltar(self, rid):
        r = self.b.q("SELECT * FROM retorno WHERE id=?", (rid,))[0]; d = json.loads(r["descricao"])
        if d["tipo"] == "ativar" and d["antes"]:
            self.b.x("UPDATE versoes SET estado='arquivada' WHERE slug=? AND estado='ativa'", (d["slug"],))
            self.b.x("UPDATE versoes SET estado='ativa' WHERE slug=? AND versao=?", (d["slug"], d["antes"]))
            self.b.x("UPDATE motores SET versao_ativa=? WHERE slug=?", (d["antes"], d["slug"]))
        elif d["tipo"] == "alternar":
            if d["antes"]: self.b.x("INSERT OR REPLACE INTO consumo VALUES(?,?,?)", (d["programa"], d["slug"], d["antes"]))
            else: self.b.x("DELETE FROM consumo WHERE programa=? AND slug=?", (d["programa"], d["slug"]))
        self.b.x("UPDATE retorno SET estado='desfeito' WHERE id=?", (rid,)); self.b.log(d["slug"], "volta aplicada (ponto de retorno %s)" % rid)
        return {"ok": True}
    # ------------------------------------------------------------- trabalhos em segundo plano
    def _job(self, tipo, sl, fn):
        jid = uuid.uuid4().hex[:8]; self.trabalhos[jid] = {"id": jid, "tipo": tipo, "slug": sl, "estado": "rodando", "progresso": 0, "inicio": time.time(), "dados": {}}
        def run():
            with self._sem:
                try: self.trabalhos[jid]["resultado"] = fn(self.trabalhos[jid]); self.trabalhos[jid]["estado"] = "pronto"
                except Exception as e: self.trabalhos[jid]["estado"] = "erro"; self.trabalhos[jid]["erro"] = f"{type(e).__name__}: {e}"
                self.trabalhos[jid]["progresso"] = 1
        threading.Thread(target=run, daemon=True).start(); return {"trabalho": jid}
    def provar(self, sl, versao=None):
        versao, pasta = self.versao_pasta(sl, versao)
        def fn(j):
            falta = C.falta_para_rodar(pasta)
            if falta:  # falta um programa neste PC: a última prova continua valendo
                self.b.log(sl, f"provas da {versao} não rodaram: {falta}"); return {"nao_rodou": falta}
            r = P.rodar_provas(pasta); self.b.x("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,?)", (sl, versao, time.time(), json.dumps(r, ensure_ascii=False), int(r["aprovado"])))
            self.b.log(sl, f"provas da {versao}: {'aprovada' if r['aprovado'] else 'reprovada'}")
            mm = self.b.no("motor", C.ler(pasta)["nome"]); self.b.liga(mm, self.b.no("evento", "prova aprovada" if r["aprovado"] else "prova reprovada"), "teve", 1)
            return r
        return self._job("provas", sl, fn)
    def treinar(self, sl, epocas=30, semente=2026, lam=6):
        versao, pasta = self.versao_pasta(sl)
        def fn(j):
            def prog(ep, tot, curva): j["progresso"] = ep / tot; j["dados"]["curva"] = curva
            r = T.treinar(pasta, epocas=epocas, semente=semente, lam=lam, progresso=prog, parar=lambda: j.get("parar"))
            if not r.get("ok"): return r
            nv = None
            if r["ganho"] > 0:
                def m(c, p):
                    for pp in c["parametros"]:
                        if pp["nome"] in r["parametros"]: pp["padrao"] = r["parametros"][pp["nome"]]
                nv = self.nova_versao(sl, versao, m, f"treino: teste {r['teste_antes']*100:.1f}% → {r['teste_depois']*100:.1f}%")
            r["nova_versao"] = nv
            self.b.x("INSERT INTO treinos(slug,versao,quando,receita,curva,resultado) VALUES(?,?,?,?,?,?)", (sl, versao, time.time(), json.dumps(r["receita"]), json.dumps(r["curva"]), json.dumps({k: v for k, v in r.items() if k != "curva"}, ensure_ascii=False)))
            mm = self.b.no("motor", C.ler(pasta)["nome"], None, 0.5); self.b.liga(mm, self.b.no("evento", "treino com ganho" if r["ganho"] > 0 else "treino sem ganho"), "teve")
            self.b.log(sl, f"treino: {r['teste_antes']*100:.1f}% → {r['teste_depois']*100:.1f}% no teste" + (f" · candidata {nv}" if nv else " · sem ganho, nada criado"))
            return r
        return self._job("treino", sl, fn)
    def melhorar(self, sl):
        versao, pasta = self.versao_pasta(sl)
        def fn(j):
            props = []; estr = [("Ajuste fino (ATLAS)", dict(epocas=15, lam=4, semente=1)), ("Busca larga (GÊNESIS)", dict(epocas=25, lam=10, semente=7)), ("Outra semente", dict(epocas=20, lam=6, semente=99))]
            for i, (nome, kw) in enumerate(estr):
                j["progresso"] = i / len(estr); r = T.treinar(pasta, **kw)
                if not r.get("ok"): return {"ok": False, "motivo": r["motivo"]}
                props.append({"proposta": nome, "parametros": r["parametros"], "antes": r["teste_antes"], "depois": r["teste_depois"], "ganho": r["ganho"], "alerta": r["alerta"]})
            self.b.log(sl, f"melhoria: {sum(p['ganho'] > 0 for p in props)} de {len(props)} propostas ganharam no teste"); return {"ok": True, "propostas": props, "versao_base": versao}
        return self._job("melhoria", sl, fn)
    def aplicar_proposta(self, sl, parametros, nota):
        versao, _ = self.versao_pasta(sl)
        def m(c, p):
            for pp in c["parametros"]:
                if pp["nome"] in parametros: pp["padrao"] = parametros[pp["nome"]]
        return {"versao": self.nova_versao(sl, versao, m, nota, "minor")}
    # ------------------------------------------------------------- criar, clonar, fundir
    def planejar(self, descricao, fluxograma):
        p = A.planejar(descricao, fluxograma, self.b); p["icone"] = D.icone_svg(p["conceito"], p["paleta"]); p["regras_design"] = D.REGRAS
        p["codigo"] = A.gerar_codigo(p); return p
    def construir(self, descricao, fluxograma, nome=None):
        sl, v, pasta, c, plano, svg = A.construir(self.dir_motores, descricao, fluxograma, nome, self.b)
        self.registrar(sl, c, v, pasta, svg=svg); self.provar(sl); return {"slug": sl, "versao": v, "contrato": c}
    def clonar(self, sl, novo_nome, foco="", levar_dados=False):
        versao, pasta = self.versao_pasta(sl); ns = C.slug(novo_nome); dest = os.path.join(self._base(sl), ns, "0.1.0")
        if os.path.exists(dest): raise ValueError("já existe motor com esse nome")
        shutil.copytree(pasta, dest, ignore=None if levar_dados else shutil.ignore_patterns("dados_treino.json"))
        c = C.ler(dest); orig = c["nome"]; c.update(nome=novo_nome.upper(), versao="0.1.0", origem="clone", pais=[f"{orig} {versao}"],
                                                    descricao=f"Clone de {orig} {versao}. Foco: {foco or 'a definir'}. " + c.get("descricao", ""))
        c["paleta"] = D.paleta(c.get("categoria", "geral"), self._matizes(), self.b); C.gravar(dest, c)
        svg = D.icone_svg(c.get("categoria", "geral"), c["paleta"]); open(os.path.join(dest, "icone.svg"), "w", encoding="utf-8").write(svg)
        self.registrar(ns, c, "0.1.0", dest, svg=svg)
        self.b.liga(self.b.no("motor", c["nome"]), self.b.no("motor", orig), "clonado_de", 1); return {"slug": ns}
    def casar(self, a, b):
        _, pa = self.versao_pasta(a); _, pb = self.versao_pasta(b); ca, cb = C.ler(pa), C.ler(pb); linhas = []
        ea = {e["nome"]: e for e in ca.get("entradas", [])}; eb = {e["nome"]: e for e in cb.get("entradas", [])}
        for k in sorted(set(ea) | set(eb)):
            if k in ea and k in eb: linhas.append({"campo": k, "vem": "A + B", "situacao": "unificado" if ea[k].get("tipo") == eb[k].get("tipo") else "conflito de tipo", "ok": ea[k].get("tipo") == eb[k].get("tipo")})
            else: linhas.append({"campo": k, "vem": "A" if k in ea else "B", "situacao": "herdado", "ok": True})
        pa_ = {p["nome"] for p in ca.get("parametros", [])}; pb_ = {p["nome"] for p in cb.get("parametros", [])}
        for k in pa_ & pb_: linhas.append({"campo": "parâmetro " + k, "vem": "A + B", "situacao": "conflito: renomeado a_/b_", "ok": False})
        exe = os.path.exists(os.path.join(pa, "motor.py")) and os.path.exists(os.path.join(pb, "motor.py"))
        comp = sum(l["ok"] for l in linhas) / max(1, len(linhas))
        return {"linhas": linhas, "compatibilidade": comp, "executaveis": exe, "a": ca["nome"], "b": cb["nome"]}
    def fundir(self, a, b, nome):
        va, pa = self.versao_pasta(a); vb, pb = self.versao_pasta(b); ca, cb = C.ler(pa), C.ler(pb)
        if not (os.path.exists(os.path.join(pa, "motor.py")) and os.path.exists(os.path.join(pb, "motor.py"))): raise ValueError("os dois motores precisam ser executáveis para fundir")
        ns = C.slug(nome); dest = os.path.join(self.dir_locais if self.dir_locais in (self._base(a), self._base(b)) else self.dir_motores, ns, "0.1.0")
        if os.path.exists(dest): raise ValueError("já existe motor com esse nome")
        os.makedirs(dest); shutil.copy(os.path.join(pa, "motor.py"), os.path.join(dest, "pai_a.py")); shutil.copy(os.path.join(pb, "motor.py"), os.path.join(dest, "pai_b.py"))
        pas = [dict(p, nome="a_" + p["nome"]) for p in ca.get("parametros", [])] + [dict(p, nome="b_" + p["nome"]) for p in cb.get("parametros", [])]
        open(os.path.join(dest, "motor.py"), "w", encoding="utf-8").write(f'''"""Motor fundido pelo MOTRIZ: {ca["nome"]} ⊕ {cb["nome"]}. Roda os dois pais sobre a mesma entrada e junta as saídas em 'a' e 'b'."""
import os, sys, importlib.util
_d = os.path.dirname(os.path.abspath(__file__))
def _carrega(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(_d, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A, B = _carrega("pai_a"), _carrega("pai_b")
def executar(entrada, parametros=None):
    p = parametros or {{}}
    pa = {{k[2:]: v for k, v in p.items() if k.startswith("a_")}}; pb = {{k[2:]: v for k, v in p.items() if k.startswith("b_")}}
    ra, rb = A.executar(entrada, pa), B.executar(entrada, pb)
    if isinstance(ra, dict) and "erro" in ra and isinstance(rb, dict) and "erro" in rb: return {{"erro": ra["erro"] + " | " + rb["erro"]}}
    return {{"a": ra, "b": rb}}
''')
        ents = {e["nome"]: e for e in ca.get("entradas", []) + cb.get("entradas", [])}
        exs = [{"entrada": e["entrada"], "esperado": {"a": e["esperado"]}} for e in ca.get("exemplos", [])] + [{"entrada": e["entrada"], "esperado": {"b": e["esperado"]}} for e in cb.get("exemplos", [])]
        cat = ca.get("categoria", "geral")
        c = {"nome": nome.upper(), "versao": "0.1.0", "categoria": cat, "origem": "fundido", "pais": [f'{ca["nome"]} {va}', f'{cb["nome"]} {vb}'],
             "descricao": f'Fusão de {ca["nome"]} ({ca.get("categoria")}) com {cb["nome"]} ({cb.get("categoria")}): roda os dois sobre a mesma entrada e entrega as duas leituras juntas.',
             "entradas": list(ents.values()), "saidas": [{"nome": "a", "tipo": "objeto"}, {"nome": "b", "tipo": "objeto"}], "parametros": pas,
             "capacidades": ca.get("capacidades", []) + cb.get("capacidades", []), "exemplos": exs, "limites": {"ms_por_chamada": 1000, "memoria_mb": 512, "rede": False}}
        c["paleta"] = D.paleta(cat, self._matizes(), self.b); C.gravar(dest, c)
        svg = D.icone_svg(cat, c["paleta"]); open(os.path.join(dest, "icone.svg"), "w", encoding="utf-8").write(svg); self.registrar(ns, c, "0.1.0", dest, svg=svg)
        n = self.b.no("motor", c["nome"]); self.b.liga(n, self.b.no("motor", ca["nome"]), "fundido_de"); self.b.liga(n, self.b.no("motor", cb["nome"]), "fundido_de")
        self.provar(ns); return {"slug": ns}
    # ------------------------------------------------------------- extrator
    # várias pastas de programas: cfg["raizes"] (a primeira também fica em raiz_programas, por compatibilidade)
    def raizes_publicas(self):
        rs = self.cfg.get("raizes_publicas")
        return [os.path.normpath(r) for r in (rs if rs is not None else self.raizes()[:1]) if r]
    def publica(self, caminho):
        """Pasta pública = os motores tirados dela podem ir para o repositório (GitHub). Padrão: só a primeira pasta (Documents\\GitHub)."""
        cp = os.path.normcase(os.path.abspath(caminho))
        return any(cp == os.path.normcase(os.path.abspath(r)) or cp.startswith(os.path.normcase(os.path.abspath(r)) + os.sep) for r in self.raizes_publicas())
    def _base(self, sl):
        r = self.b.q("SELECT pasta FROM versoes WHERE slug=? AND pasta LIKE 'motores_locais/%' LIMIT 1", (sl,))
        return self.dir_locais if r else self.dir_motores
    def privados(self):
        """Motores guardados em motores_locais (vieram de pastas privadas)."""
        return sorted({r["slug"] for r in self.b.q("SELECT slug FROM versoes WHERE pasta LIKE 'motores_locais/%'")})
    def separar_privados(self):
        """Move para motores_locais os motores extraídos de pastas privadas que ainda estão em motores/ (de rodadas antigas)."""
        movidos = []
        caminhos = {r["nome"]: r["caminho"] for r in self.b.q("SELECT nome, caminho FROM programas")}
        for v in self.b.q("SELECT slug, versao, pasta, contrato FROM versoes WHERE pasta LIKE 'motores/%'"):
            c = json.loads(v["contrato"] or "{}")
            if c.get("origem") != "extraido": continue
            cam = caminhos.get(c.get("programa") or "")
            if not cam or self.publica(cam): continue
            orig = os.path.join(self.raiz, v["pasta"]); dest = os.path.join(self.dir_locais, os.path.relpath(orig, self.dir_motores))
            if os.path.isdir(orig) and not os.path.exists(dest):
                os.makedirs(os.path.dirname(dest), exist_ok=True); shutil.move(orig, dest)
                pai = os.path.dirname(orig)
                if os.path.isdir(pai) and not os.listdir(pai): os.rmdir(pai)
            if os.path.isdir(dest):
                self.b.x("UPDATE versoes SET pasta=? WHERE slug=? AND versao=?", (os.path.relpath(dest, self.raiz).replace("\\", "/"), v["slug"], v["versao"])); movidos.append(v["slug"])
        return {"movidos": sorted(set(movidos)), "total_privados": len(self.privados())}
    def raizes(self):
        rs = self.cfg.get("raizes") or [self.cfg["raiz_programas"]]
        return [r for r in dict.fromkeys(os.path.normpath(x) for x in rs if x and str(x).strip())]
    def _mapa_programas(self):
        """nome exibido → caminho. Nome repetido em pastas diferentes ganha o nome da pasta-raiz entre colchetes."""
        achados = []
        for raiz in self.raizes():
            if not os.path.isdir(raiz): continue
            try: nomes = sorted(os.listdir(raiz))
            except OSError: continue
            for d in nomes:
                cp = os.path.join(raiz, d)
                if d.startswith((".", "_", "$")) or d in SISTEMA or d.lower() in X.PULAR_MIDIA: continue
                if os.path.islink(cp) or os.path.normcase(os.path.realpath(cp)) != os.path.normcase(os.path.join(os.path.realpath(raiz), d)): continue  # atalhos/junções do Windows (ex.: "Meus Documentos")
                if os.path.normcase(os.path.abspath(cp)) == os.path.normcase(os.path.abspath(self.raiz)): continue
                if os.path.isdir(cp): achados.append((d, raiz, cp))
        cont = {}
        for d, _, _ in achados: cont[d] = cont.get(d, 0) + 1
        return {(d if cont[d] == 1 else f"{d} [{os.path.basename(raiz.rstrip(os.sep)) or raiz}]"): cp for d, raiz, cp in achados}
    def _caminho(self, programa):
        m = self._mapa_programas()
        if programa in m: return m[programa]
        r = self.b.q("SELECT caminho FROM programas WHERE nome=?", (programa,))
        if r and r[0]["caminho"] and os.path.isdir(r[0]["caminho"]): return r[0]["caminho"]
        return os.path.join(self.raizes()[0], programa)
    def programas(self):
        vistos = {r["nome"]: r for r in self.b.q("SELECT * FROM programas")}; out = []; m = self._mapa_programas()
        for n, cp in m.items():
            v = vistos.get(n); out.append({"nome": n, "caminho": cp, "escaneado": v["escaneado"] if v else None, "resumo": json.loads(v["resumo"]) if v and v["resumo"] else None})
        for n, v in vistos.items():
            if n not in m: out.append({"nome": n, "caminho": v["caminho"], "fora": True, "escaneado": v["escaneado"], "resumo": json.loads(v["resumo"] or "null")})
        return {"raiz": self.cfg["raiz_programas"], "raizes": self.raizes(), "programas": out}
    def _varredura(self, programa):
        raiz = self._caminho(programa)
        v = X.varrer_programa(raiz, limite_s=int(self.cfg.get("limite_s", 90)), max_arquivos=int(self.cfg.get("max_arquivos", 4000)), ignorar=[self.raiz])
        base = int(self.cfg.get("max_por_programa", 8))  # programa grande rende mais motores: cresce com a raiz do nº de módulos, até 40
        cand = X.candidatos(v, max(base, min(40, int(round(v["total"] ** 0.5 / 2)))))
        res = {"total": v["total"], "segundos": v["segundos"], "linhas": sum(m["linhas"] for m in v["modulos"]), "cortado": v.get("cortado"),
               "candidatos": [{k: m[k] for k in ("arquivo", "lingua", "linhas", "nota", "ui", "doc")} | {"funcoes": [f["nome"] for f in m["funcoes"]][:12], "classes": [c["nome"] for c in m["classes"]][:8]} for m in cand]}
        self.b.x("INSERT OR REPLACE INTO programas VALUES(?,?,?,?)", (programa, raiz, json.dumps(res, ensure_ascii=False), time.time()))
        pn = self.b.no("programa", programa, {"modulos": v["total"], "caminho": raiz})
        for lg in {m["lingua"] for m in v["modulos"]}: self.b.liga(pn, self.b.no("linguagem", lg, None, 0.05), "escrito_em", 0.1)
        return raiz, v, cand, res
    def varrer(self, programa):
        return self._job("varredura", programa, lambda j: self._varredura(programa)[3])
    def varrer_sync(self, programa):
        return self._varredura(programa)[3]
    def _extrair_de(self, programa, raiz, mods):
        feitos = []; copias = []
        for m in mods:
            destino = self.dir_motores if self.publica(raiz) else self.dir_locais
            sl, c = X.extrair(programa, raiz, m, destino, self.b)
            if c and c.get("copia_de"):
                self.b.x("INSERT OR IGNORE INTO consumo VALUES(?,?,?)", (programa, sl, "0.1.0")); copias.append(sl)
            elif c:
                self.registrar(sl, c, "0.1.0", os.path.join(destino, sl, "0.1.0"), programa=programa)
                self.b.x("INSERT OR REPLACE INTO consumo VALUES(?,?,?)", (programa, sl, "0.1.0")); feitos.append(sl)
        return feitos, copias
    def extrair(self, programa, arquivos=None):
        raiz, v, cand, _ = self._varredura(programa)
        mods = cand if arquivos is None else [m for m in v["modulos"] if m["arquivo"] in arquivos]
        feitos, copias = self._extrair_de(programa, raiz, mods)
        return {"extraidos": feitos, "copias": copias}
    def extrair_todos(self):
        def fn(j):
            ps = [p for p in self.programas()["programas"] if not p.get("fora")]; tot = []
            for i, p in enumerate(ps):
                if j.get("parar"): break
                j["progresso"] = i / max(1, len(ps)); j["dados"]["atual"] = p["nome"]; t0 = time.time()
                try:
                    raiz, v, cand, res = self._varredura(p["nome"]); feitos, copias = self._extrair_de(p["nome"], raiz, cand)
                    tot.append({"programa": p["nome"], "modulos": v["total"], "candidatos": len(cand), "extraidos": feitos, "copias": len(copias), "cortado": v.get("cortado"), "segundos": round(time.time() - t0, 1)})
                except Exception as e: tot.append({"programa": p["nome"], "erro": f"{type(e).__name__}: {e}"})
                j["dados"]["feitos"] = sum(len(t.get("extraidos", [])) for t in tot)
            r = {"programas": tot, "motores_extraidos": sum(len(t.get("extraidos", [])) for t in tot), "copias_reconhecidas": sum(t.get("copias", 0) for t in tot),
                 "cortados": [t["programa"] for t in tot if t.get("cortado")], "erros": [t for t in tot if t.get("erro")], "raizes": self.raizes(), "quando": time.strftime("%Y-%m-%d %H:%M")}
            json.dump(r, open(os.path.join(self.dir_dados, "ultima_extracao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return r
        return self._job("extrair_todos", "*", fn)
    def salvar_config(self, d):
        if "raizes" in d:
            rs = d["raizes"].splitlines() if isinstance(d["raizes"], str) else list(d["raizes"])
            rs = [r.strip().strip('"') for r in rs if r.strip()]
            if rs: self.cfg["raizes"] = rs; self.cfg["raiz_programas"] = rs[0]
        elif d.get("raiz_programas"):
            self.cfg["raiz_programas"] = d["raiz_programas"]; self.cfg["raizes"] = [d["raiz_programas"]] + [r for r in self.cfg.get("raizes", []) if r != d["raiz_programas"]]
        if "raizes_publicas" in d:
            rp = d["raizes_publicas"].splitlines() if isinstance(d["raizes_publicas"], str) else list(d["raizes_publicas"])
            self.cfg["raizes_publicas"] = [r.strip().strip('"') for r in rp if r.strip()]
        for k, lo, hi in (("max_por_programa", 1, 50), ("limite_s", 10, 900), ("max_arquivos", 100, 50000)):
            if d.get(k) not in (None, ""): self.cfg[k] = max(lo, min(hi, int(d[k])))
        self._salvar_cfg(); return self.cfg | {"raizes": self.raizes(), "raizes_publicas": self.raizes_publicas(), "faltando": [r for r in self.raizes() if not os.path.isdir(r)]}
    # ------------------------------------------------------------- documento técnico (Word)
    def documentar(self, sl, versao=None):
        from . import documento as DOC
        r = DOC.gerar(self, sl, versao)
        r["relativo"] = os.path.relpath(r["arquivo"], os.path.join(self.dir_dados, "exportados")).replace("\\", "/"); return r
    def documentar_todos(self, so_com_codigo=False):
        def fn(j):
            from . import documento as DOC
            ms = self.b.q("SELECT slug, origem FROM motores ORDER BY nome"); feitos = []; erros = []
            if so_com_codigo: ms = [m for m in ms if m["origem"] != "registrado"]
            for i, m in enumerate(ms):
                if j.get("parar"): break
                j["progresso"] = i / max(1, len(ms)); j["dados"]["atual"] = m["slug"]
                try: feitos.append(os.path.basename(DOC.gerar(self, m["slug"], executar_exemplo=True)["arquivo"]))
                except Exception as e: erros.append({"slug": m["slug"], "erro": f"{type(e).__name__}: {e}"})
            return {"documentos": len(feitos), "erros": erros, "pasta": os.path.join(self.dir_dados, "exportados", "documentos")}
        return self._job("documentar_todos", "*", fn)
    # ------------------------------------------------------------- ativação em lote (Python puro)
    def ativar_lote(self, ativar=True):
        def fn(j):
            from . import lote as L
            ms = [r["slug"] for r in self.b.q("SELECT slug FROM motores WHERE origem='extraido' ORDER BY nome")]; out = []
            for i, sl in enumerate(ms):
                if j.get("parar"): break
                j["progresso"] = i / max(1, len(ms)); j["dados"]["atual"] = sl
                try: out.append(L.ativar_um(self, sl, ativar))
                except Exception as e: out.append({"slug": sl, "etapa": "erro", "motivo": f"{type(e).__name__}: {e}"})
                j["dados"]["ativados"] = sum(1 for x in out if x["etapa"] == "ativado")
            cont = {}
            for x in out: cont[x["etapa"]] = cont.get(x["etapa"], 0) + 1
            motivos = {}
            for x in out:
                if x["etapa"] in ("impuro", "carga", "sem_saida"): k = re.sub(r"\(linha \d+\)", "", x.get("motivo", ""))[:40]; motivos[k] = motivos.get(k, 0) + 1
            r = {"total": len(out), "por_etapa": cont, "principais_motivos": sorted(motivos.items(), key=lambda kv: -kv[1])[:12], "itens": out, "quando": time.strftime("%Y-%m-%d %H:%M")}
            json.dump(r, open(os.path.join(self.dir_dados, "ultima_ativacao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return r
        return self._job("ativar_lote", "*", fn)
    def ultima_extracao(self):
        f = os.path.join(self.dir_dados, "ultima_extracao.json")
        return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
    def adaptar(self, sl, versao=None):
        versao, pasta = self.versao_pasta(sl, versao); ok, msg = X.gerar_adaptador(pasta)
        if ok: self.b.log(sl, msg)
        return {"ok": ok, "mensagem": msg}
    # ------------------------------------------------------------- código real de motor registrado
    COPIAR = {"py", "js", "mjs", "json", "md", "html", "css", "txt", "toml", "cfg", "ini", "yml", "yaml", "svg", "csv", "iss", "ps1", "bat"}
    def importar_codigo(self, sl, raiz_fonte, fonte, versao=None, nome=None, categoria=None, descricao=None, rodar_suite=True, observacao=""):
        """Traz o código REAL de um motor (pasta exportada de um repositório/branch) como nova versão CANDIDATA.
        Se o motor ainda não existe, cria. Nada é ativado sem passar nas provas da fábrica."""
        if not os.path.isdir(raiz_fonte): raise FileNotFoundError(raiz_fonte)
        sl = C.slug(sl); ex = self.b.q("SELECT * FROM motores WHERE slug=?", (sl,))
        base = json.loads(self.b.q("SELECT contrato FROM versoes WHERE slug=? ORDER BY criado LIMIT 1", (sl,))[0]["contrato"]) if ex else {}
        versao = versao or self._bump(sl, (ex[0]["versao_ativa"] if ex and ex[0]["versao_ativa"] else "0.1.0"), "minor")
        r0 = self.b.q("SELECT contrato FROM versoes WHERE slug=? AND versao=?", (sl, versao))
        if r0 and json.loads(r0[0]["contrato"] or "{}").get("origem") == "codigo_importado" and json.loads(r0[0]["contrato"]).get("fonte") == fonte:
            return {"slug": sl, "versao": versao, "ja_existia": True}
        if r0: versao = versao + "-codigo"
        pasta = os.path.join(self.dir_motores, sl, versao); dest = os.path.join(pasta, "fonte"); n_arq = 0; linhas = 0
        for r, ds, fs in os.walk(raiz_fonte):
            ds[:] = [d for d in ds if d not in ("__pycache__", ".git", "node_modules", "venv", ".venv", "dist", "build", ".pytest_cache") and not d.startswith("bak")]
            for f in fs:
                ext = f.rsplit(".", 1)[-1].lower() if "." in f else ""
                o = os.path.join(r, f)
                if ext not in self.COPIAR or os.path.getsize(o) > 1_500_000: continue
                d = os.path.join(dest, os.path.relpath(o, raiz_fonte)); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(o, d); n_arq += 1
                if ext in ("py", "js", "mjs"): linhas += open(o, encoding="utf-8", errors="ignore").read().count("\n") + 1
        v = X.varrer_programa(dest, limite_s=60); mods = [m for m in v["modulos"] if not re.search(r"(^|/)(tests?|testes)/|(^|/)test_", m["arquivo"].replace("\\", "/"))]
        py = [m for m in mods if m["lingua"] == "Python" and m["funcoes"] and not m["ui"]]; alvo = py[0] if py else None; fp = X._funcao_principal(alvo) if alvo else None
        suite = self._rodar_suite(raiz_fonte) if rodar_suite else None
        cat = categoria or base.get("categoria") or "geral"
        c = {"nome": nome or (ex[0]["nome"] if ex else sl.upper()), "versao": versao, "categoria": cat, "origem": "codigo_importado", "fonte": fonte,
             "descricao": (descricao or (ex[0]["descricao"] if ex else "") or f"Código real importado de {fonte}.")[:400],
             "linguagem": "Python" if py else (mods[0]["lingua"] if mods else "?"), "arquivos_fonte": n_arq, "linhas_fonte": linhas,
             "modulos": [{"arquivo": m["arquivo"], "nota": m["nota"], "linhas": m["linhas"], "funcoes": [f["nome"] for f in m["funcoes"]][:10], "classes": [k["nome"] for k in m["classes"]][:6]} for m in mods[:15]],
             "arquivo_original": alvo["arquivo"] if alvo else None, "funcao_principal": fp["nome"] if fp else None,
             "entradas": [{"nome": a, "tipo": "qualquer", "obrigatorio": a not in fp.get("opcionais", [])} for a in (fp["args"] if fp else [])], "saidas": [{"nome": "resultado", "tipo": "qualquer"}],
             "parametros": [], "capacidades": sorted({f["nome"] for m in mods[:8] for f in m["funcoes"][:6]})[:30],
             "dependencias": sorted({i for m in mods for i in m["imports"]})[:30], "consumidores": base.get("consumidores", []),
             "limites": {"ms_por_chamada": 5000, "memoria_mb": 1024, "rede": False}, "suite_do_autor": suite,
             "observacao_importacao": observacao, "nota_versao": f"código real importado de {fonte}", "licenca": "própria do autor", "exemplos": []}
        C.gravar(pasta, c)
        svg = ex[0]["icone_svg"] if ex else None
        self.registrar(sl, c, versao, pasta, estado="candidata", svg=svg)
        mm = self.b.no("motor", c["nome"], {"slug": sl}); fn = self.b.no("fonte", fonte, None, 0.3); self.b.liga(mm, fn, "tem_codigo_em")
        self.b.liga(mm, self.b.no("conceito", cat, None, 0.2), "é_do_conceito")
        for k in c["capacidades"][:15]: self.b.liga(mm, self.b.no("capacidade", k, None, 0.05), "oferece", 0.2)
        if suite: self.b.liga(mm, self.b.no("evento", f"suíte do autor {suite.get('resumo', '')}"[:80], None, 0.1), "testado_por")
        self.b.log(sl, f"código real importado ({n_arq} arquivos, {linhas} linhas) de {fonte} como candidata {versao}" + (f"; suíte do autor: {suite.get('resumo')}" if suite else ""))
        return {"slug": sl, "versao": versao, "arquivos": n_arq, "linhas": linhas, "suite": suite, "funcao_principal": c["funcao_principal"], "arquivo_original": c["arquivo_original"]}
    def _rodar_suite(self, raiz):
        """Roda a suíte de testes do próprio autor (pytest), numa pasta temporária, e guarda o placar. Nunca roda na pasta do motor."""
        import subprocess, sys, tempfile
        if getattr(sys, "frozen", False): return {"resumo": "suíte do autor não roda no MOTRIZ instalado (use a versão em Python)"}
        if not any(os.path.isdir(os.path.join(r, d)) for r, ds, fs in os.walk(raiz) for d in ds if d in ("tests", "testes", "test")): return {"resumo": "sem suíte de testes", "aprovados": 0, "falhas": 0}
        with tempfile.TemporaryDirectory() as tmp:
            cp = os.path.join(tmp, "m"); shutil.copytree(raiz, cp, ignore=shutil.ignore_patterns("__pycache__", ".git", "node_modules"))
            try:
                r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=cp, capture_output=True, text=True, timeout=240, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                fim = [l for l in (r.stdout + r.stderr).strip().splitlines() if l.strip()][-1:] or [""]
            except FileNotFoundError: return {"resumo": "pytest ausente"}
            except subprocess.TimeoutExpired: return {"resumo": "tempo esgotado (240 s)"}
        txt = fim[0]; num = lambda k: int((re.search(r"(\d+) " + k, txt) or [0, 0])[1])
        if "No module named pytest" in txt: return {"resumo": "pytest não instalado"}
        return {"resumo": txt.strip("= ")[:160], "aprovados": num("passed"), "falhas": num("failed") + num("error"), "pulados": num("skipped"), "quando": time.strftime("%Y-%m-%d %H:%M")}
    # ------------------------------------------------------------- grafo e conexões
    def grafo(self, limite=160):
        nos = self.b.q("SELECT id,tipo,nome,peso FROM nos WHERE tipo<>'arquivo' ORDER BY peso DESC LIMIT ?", (limite,)); ids = {n["id"] for n in nos}
        ar = [a for a in self.b.q("SELECT origem,destino,tipo,peso FROM arestas") if a["origem"] in ids and a["destino"] in ids]
        est = self.b.q("SELECT tipo, COUNT(*) n, ROUND(SUM(peso),1) peso FROM nos GROUP BY tipo ORDER BY n DESC")
        return {"nos": nos, "arestas": ar, "estatisticas": est, "total_nos": self.b.q("SELECT COUNT(*) n FROM nos")[0]["n"], "total_arestas": self.b.q("SELECT COUNT(*) n FROM arestas")[0]["n"]}
    def conexoes(self):
        cons = self.b.q("SELECT c.programa, c.slug, c.versao, m.nome FROM consumo c JOIN motores m ON m.slug=c.slug ORDER BY c.programa")
        prog = {}
        for c in cons: prog.setdefault(c["programa"], []).append({"slug": c["slug"], "nome": c["nome"], "versao": c["versao"]})
        uso = self.b.q("SELECT m.nome, m.slug, COUNT(*) n FROM consumo c JOIN motores m ON m.slug=c.slug GROUP BY c.slug ORDER BY n DESC LIMIT 10")
        return {"programas": prog, "mais_usados": uso}
    def exportar(self, sl):
        versao, pasta = self.versao_pasta(sl); os.makedirs(os.path.join(self.dir_dados, "exportados"), exist_ok=True)
        z = os.path.join(self.dir_dados, "exportados", f"{sl}-{versao}.motor")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            for r, ds, fs in os.walk(pasta):
                for x in fs: f.write(os.path.join(r, x), os.path.relpath(os.path.join(r, x), pasta))
        return {"arquivo": z}
    def exportar_base(self, arq, so_publico=True):
        """Exporta o que a fábrica aprendeu (motores, versões, grafo, programas) em JSON para levar a base no repositório.
        so_publico: deixa de fora os motores de pastas privadas, os programas privados (nome e caminho) e os nós/ligações deles."""
        dados = {t: self.b.q(f"SELECT * FROM {t}") for t in ("motores", "versoes", "nos", "arestas", "programas", "consumo", "provas", "treinos")}
        omit = {}
        if so_publico:
            self.separar_privados(); priv = set(self.privados())
            prog_priv = {p["nome"] for p in dados["programas"] if p["caminho"] and not self.publica(p["caminho"])}
            nomes_priv = {m["nome"] for m in dados["motores"] if m["slug"] in priv}
            fora = set()
            for n in dados["nos"]:
                dd = {}
                try: dd = json.loads(n["dados"] or "{}")
                except Exception: pass
                if (n["tipo"] == "motor" and (n["nome"] in nomes_priv or dd.get("slug") in priv)) or (n["tipo"] == "programa" and (n["nome"] in prog_priv or (dd.get("caminho") and not self.publica(dd["caminho"])))) \
                   or (n["tipo"] == "arquivo" and (dd.get("slug") in priv or dd.get("programa") in prog_priv)):
                    fora.add(n["id"])
            omit = {"motores": len(priv), "programas": len(prog_priv), "nos": len(fora)}
            dados["motores"] = [m for m in dados["motores"] if m["slug"] not in priv]
            for t in ("versoes", "provas", "treinos"): dados[t] = [r for r in dados[t] if r["slug"] not in priv]
            dados["consumo"] = [r for r in dados["consumo"] if r["slug"] not in priv and r["programa"] not in prog_priv]
            dados["programas"] = [p for p in dados["programas"] if p["nome"] not in prog_priv]
            dados["nos"] = [n for n in dados["nos"] if n["id"] not in fora]
            dados["arestas"] = [a for a in dados["arestas"] if a["origem"] not in fora and a["destino"] not in fora]
            for m in dados["motores"]:  # o "programa" de um motor público nunca aponta para pasta privada
                if m.get("programa") in prog_priv: m["programa"] = None
        json.dump(dados, open(arq, "w", encoding="utf-8"), ensure_ascii=False)
        return {"arquivo": arq, "motores": len(dados["motores"]), "nos": len(dados["nos"]), "arestas": len(dados["arestas"]), "programas": len(dados["programas"]), "deixados_de_fora": omit}
    def importar_base(self, arq):
        with open(arq, encoding="utf-8") as fonte:
            dados = json.load(fonte)
        from .banco import _trava
        # A single transaction: no partially imported catalogue and no fsync per row.
        with _trava, self.b.con:
            for t in ("nos", "arestas", "motores", "versoes", "programas", "consumo", "provas", "treinos"):
                colunas = {r[1] for r in self.b.con.execute(f"PRAGMA table_info({t})")}
                for r in dados.get(t, []):
                    ks = list(r)
                    if not ks or not set(ks) <= colunas:
                        raise ValueError(f"campos invalidos em {t}")
                    self.b.con.execute(f"INSERT OR REPLACE INTO {t}({','.join(ks)}) VALUES({','.join('?'*len(ks))})", [r[k] for k in ks])
        return True
