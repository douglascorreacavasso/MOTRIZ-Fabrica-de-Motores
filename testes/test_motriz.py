"""Testes do núcleo do MOTRIZ (python -m unittest discover testes). Usa uma cópia temporária, sem tocar na base real."""
import os, sys, shutil, tempfile, time, unittest, json
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, RAIZ)
from motriz.servico import Fabrica
from motriz import contrato as C, design as D
def espera(f, j):
    while f.trabalhos[j]["estado"] == "rodando": time.sleep(.2)
    return f.trabalhos[j]
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(cls.tmp, "dados")); os.makedirs(os.path.join(cls.tmp, "progs", "P1"))
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(cls.tmp, "dados"))
        open(os.path.join(cls.tmp, "progs", "P1", "motor_calculo.py"), "w", encoding="utf-8").write('"""Motor de cálculo."""\ndef somar_lista(valores):\n    return sum(valores)\ndef media(valores):\n    return sum(valores)/len(valores)\ndef maximo(valores):\n    return max(valores)\n' + "\n" * 40)
        cls.f = Fabrica(cls.tmp, os.path.join(cls.tmp, "progs"))
    def test_1_semente(self):
        nomes = {m["nome"] for m in self.f.motores()}
        for n in ("ECO", "LIMIAR", "PRISMA", "PULSO", "ÍRIS", "CERBERUS"): self.assertIn(n, nomes)
    def test_2_provas(self):
        r = espera(self.f, self.f.provar("eco")["trabalho"])["resultado"]; self.assertTrue(r["aprovado"], r)
    def test_3_treino_acha_limiar(self):
        r = espera(self.f, self.f.treinar("limiar", 30)["trabalho"])["resultado"]
        self.assertTrue(r["ok"]); self.assertGreater(r["teste_depois"], r["teste_antes"]); self.assertAlmostEqual(r["parametros"]["limiar"], 0.40, delta=0.05)
    def test_4_automatico(self):
        r = self.f.construir("prever a tendência de uma série depois de suavizar com média móvel", None, "TESTE-AUTO")
        c = r["contrato"]; self.assertEqual(C.validar(c), []); self.assertIn("tendencia", c["capacidades"])
        r = espera(self.f, list(self.f.trabalhos)[-1])["resultado"]; self.assertTrue(r["aprovado"], r)
    def test_5_extrair(self):
        self.f.varrer_sync("P1"); e = self.f.extrair("P1")["extraidos"]; self.assertEqual(len(e), 1)
        ok, msg = self.f.adaptar(e[0])["ok"], ""; self.assertTrue(ok)
    def test_6_clone_fusao_versoes(self):
        self.f.clonar("eco", "ECO-T", "teste"); r = self.f.fundir("eco", "prisma", "FUS-T"); r = espera(self.f, list(self.f.trabalhos)[-1])["resultado"]; self.assertTrue(r["aprovado"], r)
        with self.assertRaises(ValueError): self.f.ativar("eco-t", "0.9.9")
    def test_7_design(self):
        p = D.paleta("padroes", [186, 190]); self.assertGreaterEqual(p["contraste_traco"], 4.5); self.assertGreaterEqual(min(abs(p["matiz"] - 186), 360 - abs(p["matiz"] - 186)), 25)
    def test_8_grafo_cresce(self):
        n0 = self.f.grafo()["total_arestas"]; self.f.construir("classificar sentimento de comentários de clientes", None, "CRESCE"); self.assertGreater(self.f.grafo()["total_arestas"], n0)
class TJanela(unittest.TestCase):
    """Janela própria: no Windows o ícone é .ico (com .png o .NET derruba o programa) e nunca se abre navegador."""
    def test_windows_sem_navegador(self):
        from motriz import janela as J
        from unittest import mock
        with mock.patch.object(J, "WIN", True), mock.patch.object(J, "_nativa", side_effect=RuntimeError("sem WebView2")), mock.patch.object(J, "avisar") as av, mock.patch.object(J.subprocess, "Popen") as pop:
            self.assertTrue(J.icone().endswith(".ico") and os.path.isfile(J.icone()))
            self.assertIsNone(J.abrir("http://127.0.0.1:1/")); pop.assert_not_called(); self.assertIn("sem WebView2", av.call_args[0][0])
    def test_registro_sem_console(self):
        from motriz import janela as J
        tmp = tempfile.mkdtemp(); o, e = sys.stdout, sys.stderr
        try:
            sys.stdout = sys.stderr = None; arq = J.preparar_registro(tmp); print("olá"); f = sys.stdout
        finally: sys.stdout, sys.stderr = o, e
        f.close(); self.assertIn("olá", open(arq, encoding="utf-8").read())
    def test_segunda_abertura_mostra_a_mesma_janela(self):
        from motriz import janela as J, servidor as S
        from unittest import mock
        with mock.patch.object(S, "ja_no_ar", return_value=True), mock.patch.object(S, "_mostrar_aberta", return_value=True), mock.patch.object(J, "abrir") as ab:
            S.iniciar(tempfile.mkdtemp(), 1); ab.assert_not_called()
class TEmbarcados(unittest.TestCase):
    """Motores que vêm dentro do programa: aparecem em instalação nova e em atualização, sem apagar o que já existe."""
    NOVOS = {"veredito", "kairos", "esfinge", "logos", "ariadne", "garimpo", "aprendiz", "metis", "proteu", "quimera", "metron", "janus", "vinco", "fiscal", "folha", "charneira", "fluido", "rastro", "cadencia", "dobras"}
    def _pasta(self):
        tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(RAIZ, "motores"), os.path.join(tmp, "motores")); os.makedirs(os.path.join(tmp, "dados"))
        shutil.copy(os.path.join(RAIZ, "dados", "base_aprendida.json"), os.path.join(tmp, "dados")); return tmp
    def test_nova_e_atualizacao(self):
        tmp = self._pasta(); f = Fabrica(tmp, tmp); ms = {m["slug"]: m for m in f.motores()}; n = len(ms)
        self.assertLessEqual(self.NOVOS, set(ms)); self.assertEqual({ms[s]["saude"] for s in self.NOVOS}, {"saudável"}); self.assertEqual({ms[s]["versao_ativa"] for s in self.NOVOS}, {"0.1.0"})
        self.assertEqual(f.registrar_embarcados(), [])  # abrir de novo não duplica
        # banco de quem já usava a versão antiga: tem os motores antigos, com escolhas próprias, e não tem os novos
        for t in ("motores", "versoes", "provas"): f.b.x(f"DELETE FROM {t} WHERE slug IN ({','.join('?' * len(self.NOVOS))})", tuple(self.NOVOS))
        f.b.x("UPDATE motores SET descricao='mexi aqui' WHERE slug='eco'"); f2 = Fabrica(tmp, tmp); ms2 = {m["slug"]: m for m in f2.motores()}
        self.assertEqual(len(ms2), n); self.assertLessEqual(self.NOVOS, set(ms2)); self.assertEqual(ms2["eco"]["descricao"], "mexi aqui")
        d = f2.detalhe("dobras"); self.assertTrue(d["executavel"]); self.assertIn("export function executar", d["codigo"])
class TJavaScript(unittest.TestCase):
    """Motor JavaScript roda no Node com a guarda ligada."""
    def setUp(self):
        from motriz import contrato as C
        if C._comando_js(RAIZ)[0] is None: self.skipTest(C._comando_js(RAIZ)[1])
    def _roda(self, cod):
        from motriz import contrato as C
        d = tempfile.mkdtemp(); open(os.path.join(d, "motor.mjs"), "w", encoding="utf-8").write(cod); return C.rodar(d, [{"entrada": {"x": 4}}], 10), d
    def test_roda_e_bloqueia(self):
        self.assertEqual(self._roda("export const executar = e => ({ d: e.x * 2, t: 'ação' });")[0]["resultados"][0]["saida"], {"d": 8, "t": "ação"})
        r, d = self._roda("import fs from 'node:fs'; import u from 'node:url'; export const executar = () => { fs.writeFileSync(new URL('x.txt', import.meta.url), 'x'); return {}; };")
        self.assertFalse(r["resultados"][0]["ok"]); self.assertFalse(os.path.exists(os.path.join(d, "x.txt")))
        self.assertIn("bloqueado", self._roda("export const executar = async () => { await fetch('http://127.0.0.1:1'); return {}; };")[0]["resultados"][0]["erro"])
        for m in ("net", "node:https", "child_process", "worker_threads"): self.assertIn("bloqueado", self._roda(f"import * as m from '{m}'; export const executar = () => ({{}});")[0]["erro_carga"])
class TFaltaNode(unittest.TestCase):
    """Sem o Node, a prova do motor JavaScript não roda e não reprova: vale a última prova, e a tela diz o que falta."""
    def test_sem_node(self):
        from unittest import mock
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados")); shutil.copytree(os.path.join(RAIZ, "motores", "dobras"), os.path.join(tmp, "motores", "dobras"))
        shutil.copytree(os.path.join(RAIZ, "motores", "vinco"), os.path.join(tmp, "motores", "vinco")); shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados"))
        f = Fabrica(tmp, tmp); n = lambda: f.b.q("SELECT COUNT(*) n FROM provas WHERE slug='dobras'")[0]["n"]; antes = n()
        def provar(sl):
            j = f.provar(sl)["trabalho"]
            while f.trabalhos[j]["estado"] == "rodando": time.sleep(0.05)
            return f.trabalhos[j]["resultado"]
        with mock.patch("shutil.which", return_value=None):
            r = provar("dobras"); self.assertIn("Node.js não está instalado", r["nao_rodou"]); self.assertEqual(n(), antes)
            ms = {m["slug"]: m for m in f.motores()}; self.assertEqual(ms["dobras"]["saude"], "saudável"); self.assertIn("Node.js", ms["dobras"]["falta"]); self.assertIsNone(ms["vinco"]["falta"])
            self.assertIn("Node.js", f.detalhe("dobras")["falta"]); self.assertTrue(provar("vinco")["aprovado"])  # motor Python segue normal
        # defeito de verdade continua reprovando
        if C.falta_para_rodar(os.path.join(tmp, "motores", "dobras", "0.1.0")) is None:
            open(os.path.join(tmp, "motores", "dobras", "0.1.0", "motor.mjs"), "w").write("export const executar = () => ({});"); self.assertFalse(provar("dobras")["aprovado"])
            self.assertEqual({m["slug"]: m["saude"] for m in f.motores()}["dobras"], "falhando")
class TRegrasDaProva(unittest.TestCase):
    def test_nota_vazia_e_100(self):
        from motriz import provas as P
        self.assertEqual((P.nota({}, {}), P.nota({"a": 1}, {}), P.nota({"r": {}}, {"r": {}})), (1.0, 0.0, 1.0))
        d = tempfile.mkdtemp(); open(os.path.join(d, "motor.py"), "w").write("def executar(e, p=None):\n    if not isinstance(e.get('x'), int): return {'erro': 'x'}\n    return {'y': e['x']}\n")
        ex = [{"entrada": {"x": i}, "esperado": {"y": i}} for i in range(11)] + [{"entrada": {"x": 11}, "esperado": {"y": "errado"}}]
        json.dump({"nome": "T", "versao": "0.1.0", "categoria": "geral", "descricao": "d", "entradas": [{"nome": "x", "tipo": "inteiro"}], "saidas": [{"nome": "y"}], "exemplos": ex}, open(os.path.join(d, "motor.json"), "w"))
        self.assertFalse(P.rodar_provas(d)["aprovado"])  # 11 de 12 certos não basta para motor sem treino
        json.dump(ex[:1], open(os.path.join(d, "dados_treino.json"), "w")); self.assertTrue(P.rodar_provas(d)["aprovado"])
class TExtratorFiltros(unittest.TestCase):
    def test_terceiros(self):
        from motriz import extrator as X
        for r in ("lib/numpy/core.py", "sklearn/tree.py", "js/bootstrap.min.js", "web/bootstrap.js", "chrome-extension/fundo.js", "argparse.py", "GERAR-ISS.py", "ferr/LANCADOR.py", "DETECTAR_tudo.py"): self.assertTrue(X.de_terceiro(r), r)
        for r in ("motor_numeros.py", "src/engine3d.js", "nucleo/analise.py", "core/three_way_merge.py", "extensao_regras.py", "src/d3form.py"): self.assertFalse(X.de_terceiro(r), r)
    def test_entradas_do_codigo(self):
        from motriz import lote as L
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "tests")); open(os.path.join(d, "a.py"), "w").write("from m import f\nf([9], 1)\nf(x, 2)\n")
        open(os.path.join(d, "tests", "test_m.py"), "w").write("assert m.f([1, 2], k=3) == 9\n")
        self.assertEqual(L.entradas_do_codigo(d, "f", ["v", "k"]), [{"v": [1, 2], "k": 3}, {"v": [9], "k": 1}])
if __name__ == "__main__": unittest.main()
class TImportarCodigo(unittest.TestCase):
    """Código real de um motor registrado entra como versão CANDIDATA, com a suíte do autor rodada numa cópia; a versão ativa não muda."""
    def test_importar_codigo_real(self):
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados"))
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados")); f = Fabrica(tmp, tmp)
        src = os.path.join(tmp, "fonte_iris"); os.makedirs(os.path.join(src, "iris")); os.makedirs(os.path.join(src, "tests"))
        open(os.path.join(src, "iris", "__init__.py"), "w", encoding="utf-8").write("")
        open(os.path.join(src, "iris", "core.py"), "w", encoding="utf-8").write('"""Núcleo de análise."""\nfrom . import util\ndef install(destino):\n    raise RuntimeError("não deveria ser chamado")\ndef analisar_brilho(valores, fator=1):\n    return util.media(valores) * fator\n' + "\n" * 40)
        open(os.path.join(src, "iris", "util.py"), "w", encoding="utf-8").write("def media(v):\n    return sum(v) / len(v)\n")
        open(os.path.join(src, "tests", "test_core.py"), "w", encoding="utf-8").write("from iris.core import analisar_brilho\ndef test_ok():\n    assert analisar_brilho([1, 3]) == 2\n")
        antes = f.b.q("SELECT versao_ativa FROM motores WHERE slug='iris'")[0]["versao_ativa"]
        r = f.importar_codigo("iris", src, "teste@local", "0.6.0", observacao="teste")
        self.assertEqual(r["versao"], "0.6.0"); self.assertEqual(r["funcao_principal"], "analisar_brilho")
        self.assertEqual(f.b.q("SELECT versao_ativa FROM motores WHERE slug='iris'")[0]["versao_ativa"], antes)
        if r["suite"].get("aprovados") is not None and "pytest" not in r["suite"]["resumo"]: self.assertEqual(r["suite"]["aprovados"], 1)
        self.assertTrue(f.adaptar("iris", "0.6.0")["ok"])
        _, pasta = f.versao_pasta("iris", "0.6.0")
        out = C.rodar(pasta, [{"entrada": {"valores": [2, 4]}, "parametros": {}}])
        self.assertEqual(out["resultados"][0]["saida"]["resultado"], 3.0)
        self.assertEqual(f.importar_codigo("iris", src, "teste@local", "0.6.0").get("ja_existia"), True)
        self.assertEqual(len(f.detalhe("iris")["codigo_importado"]), 1)
class TVariasPastas(unittest.TestCase):
    """Várias pastas de programas, nome repetido, cópia do mesmo arquivo vira um motor só, corte por tempo/arquivos e a própria fábrica pulada."""
    def test_varias_pastas_e_copias(self):
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados"))
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados"))
        codigo = '"""Motor de previsão."""\ndef prever_serie(valores, passos):\n    return valores[-1]\ndef media(valores):\n    return sum(valores)/len(valores)\ndef maximo(v):\n    return max(v)\n' + "\n" * 40
        for raiz in ("A", "B"):
            os.makedirs(os.path.join(tmp, raiz, "APP")); open(os.path.join(tmp, raiz, "APP", "motor_previsao.py"), "w", encoding="utf-8").write(codigo)
        os.makedirs(os.path.join(tmp, "A", "Videos", "x")); open(os.path.join(tmp, "A", "Videos", "x", "motor_lixo.py"), "w", encoding="utf-8").write(codigo + "\n#2")
        f = Fabrica(tmp, os.path.join(tmp, "A"))
        cfg = f.salvar_config({"raizes": os.path.join(tmp, "A") + "\n" + os.path.join(tmp, "B") + "\n" + os.path.join(tmp, "NAO-EXISTE"), "max_por_programa": "3"})
        self.assertEqual(len(cfg["faltando"]), 1); self.assertEqual(f.cfg["max_por_programa"], 3)
        nomes = {p["nome"] for p in f.programas()["programas"]}
        self.assertIn("APP [A]", nomes); self.assertIn("APP [B]", nomes)
        r1 = f.extrair("APP [A]"); r2 = f.extrair("APP [B]")
        self.assertEqual(len(r1["extraidos"]), 1); self.assertEqual(r2["extraidos"], []); self.assertEqual(r2["copias"], r1["extraidos"])
        self.assertEqual(len(f.b.q("SELECT * FROM consumo WHERE slug=?", (r1["extraidos"][0],))), 2)
        from motriz import extrator as X
        v = X.varrer_programa(os.path.join(tmp, "A"), ignorar=[os.path.join(tmp, "A", "APP")])
        self.assertEqual(v["total"], 0)  # APP ignorada e Videos é pasta de mídia
        v = X.varrer_programa(os.path.join(tmp, "B"), max_arquivos=0); self.assertTrue(v["cortado"])
        j = f.extrair_todos()["trabalho"]
        while f.trabalhos[j]["estado"] == "rodando": time.sleep(.1)
        u = f.ultima_extracao(); self.assertIsNotNone(u); self.assertEqual(u["erros"], [])
class TDocumento(unittest.TestCase):
    """Documento técnico Word: arquivo .docx válido, com contrato, funções, exemplo executado de verdade e provas."""
    def test_documento_word(self):
        import zipfile, xml.dom.minidom
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados"))
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados")); f = Fabrica(tmp, tmp)
        espera(f, f.provar("eco")["trabalho"])
        r = f.documentar("eco"); self.assertTrue(r["arquivo"].endswith(".docx")); self.assertTrue(r["executou_exemplo"])
        z = zipfile.ZipFile(r["arquivo"])
        for n in z.namelist():
            if n.endswith(".xml") or n.endswith(".rels"): xml.dom.minidom.parseString(z.read(n))
        t = z.read("word/document.xml").decode("utf-8")
        for trecho in ("Identificação", "Interface (contrato)", "Referência técnica das funções", "Exemplo de caso de uso", "Saída real", "APROVADA", "def executar("): self.assertIn(trecho, t)
        self.assertTrue(f.documentar("iris")["arquivo"].endswith(".docx"))  # motor só com ficha também gera
class TPrivacidade(unittest.TestCase):
    """Motores de pastas privadas ficam em motores_locais e não entram na base exportada (nem o nome/caminho do programa)."""
    def test_privado_fica_local(self):
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados"))
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados"))
        cod = lambda n: f'"""Motor de cálculo {n}."""\ndef calcular_{n}(valores, fator):\n    return sum(valores)*fator\ndef media(v):\n    return sum(v)/len(v)\ndef maximo(v):\n    return max(v)\n' + "\n" * 40
        for raiz, prog, n in (("PUB", "APP1", "a"), ("PRIV", "FAMILIA-SEGREDO", "b")):
            os.makedirs(os.path.join(tmp, raiz, prog)); open(os.path.join(tmp, raiz, prog, f"motor_{n}.py"), "w", encoding="utf-8").write(cod(n))
        f = Fabrica(tmp, os.path.join(tmp, "PUB")); f.salvar_config({"raizes": os.path.join(tmp, "PUB") + "\n" + os.path.join(tmp, "PRIV")})
        self.assertEqual(f.raizes_publicas(), [os.path.join(tmp, "PUB")])
        pub = f.extrair("APP1")["extraidos"]; priv = f.extrair("FAMILIA-SEGREDO")["extraidos"]
        self.assertTrue(os.path.isdir(os.path.join(tmp, "motores", pub[0]))); self.assertTrue(os.path.isdir(os.path.join(tmp, "motores_locais", priv[0])))
        self.assertFalse(os.path.exists(os.path.join(tmp, "motores", priv[0])))
        self.assertEqual({m["slug"]: m["local"] for m in f.motores() if m["slug"] in pub + priv}, {pub[0]: False, priv[0]: True})
        r = f.exportar_base(os.path.join(tmp, "base.json")); txt = open(os.path.join(tmp, "base.json"), encoding="utf-8").read()
        self.assertNotIn("FAMILIA-SEGREDO", txt); self.assertNotIn(priv[0], txt); self.assertIn(pub[0], txt); self.assertGreaterEqual(r["deixados_de_fora"]["motores"], 1)
        # motor antigo de pasta privada que ficou em motores/ é movido para motores_locais
        f.b.x("UPDATE versoes SET pasta=? WHERE slug=?", (f"motores/{priv[0]}/0.1.0", priv[0])); shutil.move(os.path.join(tmp, "motores_locais", priv[0]), os.path.join(tmp, "motores", priv[0]))
        self.assertIn(priv[0], f.separar_privados()["movidos"]); self.assertTrue(os.path.isdir(os.path.join(tmp, "motores_locais", priv[0], "0.1.0")))
        # clone de motor local continua local
        self.assertEqual(f._base(priv[0]), f.dir_locais)
class TAtivacaoLote(unittest.TestCase):
    """Ativação em lote: módulo puro vira executável e é ativado; módulo com janela é barrado; a guarda bloqueia gravar arquivo."""
    def test_lote_e_guarda(self):
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados")); os.makedirs(os.path.join(tmp, "progs", "P"))
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados"))
        open(os.path.join(tmp, "progs", "P", "motor_estatistica.py"), "w", encoding="utf-8").write('"""Motor de estatística."""\nimport os\ndef calcular_media(valores):\n    return {"media": sum(valores) / len(valores)}\ndef maximo(valores):\n    return max(valores)\ndef minimo(valores):\n    return min(valores)\n' + "\n" * 40)
        open(os.path.join(tmp, "progs", "P", "motor_tela.py"), "w", encoding="utf-8").write('"""Motor com janela."""\nimport tkinter\ndef desenhar_grafico(valores):\n    return 1\ndef a(x):\n    return x\ndef b(x):\n    return x\n' + "\n" * 40)
        f = Fabrica(tmp, os.path.join(tmp, "progs")); ex = f.extrair("P", ["motor_estatistica.py", "motor_tela.py"])["extraidos"]; self.assertEqual(len(ex), 2)
        from motriz import lote as L
        rs = {sl: L.ativar_um(f, sl) for sl in ex}
        etapas = sorted(r["etapa"] for r in rs.values()); self.assertEqual(etapas, ["ativado", "impuro"])
        sl = [s for s, r in rs.items() if r["etapa"] == "ativado"][0]; v, pasta = f.versao_pasta(sl)
        self.assertEqual(v, "0.1.1"); c = C.ler(pasta); self.assertTrue(c["sandbox"]); self.assertEqual(c["entradas"][0]["tipo"], "lista_numeros")
        self.assertEqual(C.rodar(pasta, [{"entrada": {"valores": "???"}, "parametros": {}}])["resultados"][0]["saida"]["erro"], "entrada 'valores' precisa ser lista_numeros")
        # a guarda bloqueia gravação mesmo se o código tentar
        alvo = os.path.join(tmp, "nao_pode.txt")
        open(os.path.join(pasta, "fonte", "motor_estatistica.py"), "a", encoding="utf-8").write(f"\ndef calcular_media(valores):\n    open({alvo!r}, 'w').write('x'); return 1\n")
        out = C.rodar(pasta, [{"entrada": {"valores": [1, 2]}, "parametros": {}}])["resultados"][0]["saida"]
        self.assertIn("bloqueado pelo MOTRIZ", out["erro"]); self.assertFalse(os.path.exists(alvo))
class TLoteV2(unittest.TestCase):
    """Lote v2: entradas lidas do código (chaves de dicionário, lista de objetos), vizinho importado é trazido, código solto saneado se preciso."""
    def test_inferencia_vizinho_saneamento(self):
        from motriz import lote as L
        tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "dados")); prog = os.path.join(tmp, "progs", "LOJA"); os.makedirs(prog)
        shutil.copy(os.path.join(RAIZ, "dados", "motores_conhecidos.json"), os.path.join(tmp, "dados"))
        open(os.path.join(prog, "util_precos.py"), "w", encoding="utf-8").write("def arredonda(v):\n    return round(v, 2)\n")
        open(os.path.join(prog, "motor_pedidos.py"), "w", encoding="utf-8").write('"""Motor de pedidos."""\nfrom util_precos import arredonda\nTABELA = carregar_tabela()\ndef total_pedido(pedido, itens):\n    t = 0\n    for it in itens:\n        t += it["preco"] * it["qtd"]\n    return {"cliente": pedido["cliente"], "total": arredonda(t)}\ndef a(x):\n    return x\ndef b(x):\n    return x\n' + "\n" * 40)
        f = Fabrica(tmp, os.path.join(tmp, "progs")); sl = f.extrair("LOJA", ["motor_pedidos.py"])["extraidos"][0]
        _, p0 = f.versao_pasta(sl); info = L.inferir(os.path.join(p0, "fonte", "motor_pedidos.py"), "total_pedido")
        self.assertEqual(info["pedido"]["tipo"], "objeto"); self.assertEqual(info["pedido"]["chaves"], ["cliente"])
        self.assertEqual(info["itens"]["tipo"], "lista"); self.assertEqual(info["itens"]["elem_chaves"], ["preco", "qtd"])
        r = L.ativar_um(f, sl); self.assertEqual(r["etapa"], "ativado", r); self.assertTrue(r["saneado"]); self.assertEqual(r["vizinhos"], 1)
        _, pn = f.versao_pasta(sl); c = C.ler(pn)
        self.assertTrue(os.path.exists(os.path.join(pn, "fonte", "util_precos.py"))); self.assertTrue(os.path.exists(os.path.join(pn, "fonte", "motor_pedidos.original.py")))
        out = C.rodar(pn, [{"entrada": {"pedido": {"cliente": "Ana"}, "itens": [{"preco": 2.5, "qtd": 2}]}, "parametros": {}}])["resultados"][0]["saida"]
        self.assertEqual(out["resultado"], {"cliente": "Ana", "total": 5.0})
