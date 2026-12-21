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
        open(os.path.join(cls.tmp, "progs", "P1", "motor_calculo.py"), "w").write('"""Motor de cálculo."""\ndef somar_lista(valores):\n    return sum(valores)\ndef media(valores):\n    return sum(valores)/len(valores)\ndef maximo(valores):\n    return max(valores)\n' + "\n" * 40)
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
if __name__ == "__main__": unittest.main()
