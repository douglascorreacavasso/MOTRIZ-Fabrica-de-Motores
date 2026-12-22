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
