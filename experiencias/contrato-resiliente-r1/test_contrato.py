import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
RAIZ=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(RAIZ))
from motriz import contrato as C, provas as P
ECO=RAIZ/"motores"/"eco"/"0.1.0"
VALIDO=json.loads((ECO/"motor.json").read_text(encoding="utf-8"))
def casos():
    yield None
    yield []
    yield "x"
    for campo in ("entradas","saidas","parametros"):
        for valor in (None,7,{"nome":"x"}):
            yield {**VALIDO,campo:valor}
    for campo in ("entradas","saidas"):
        for valor in ([None],[{"nome":[]}],[{"nome":"x","tipo":[]}],[{"nome":"x"},{"nome":"x"}]):
            yield {**VALIDO,campo:valor}
    for valor in (None,{"nome":"n","padrao":0,"faixa":[0]},{"nome":"n","padrao":0,"faixa":["a","b"]},{"nome":"n","padrao":0,"faixa":[2,1]},{"nome":"","padrao":0}):
        yield {**VALIDO,"parametros":[valor]}
class TestContrato(unittest.TestCase):
    def test_catalogo(self):
        caminhos=list((RAIZ/"motores").glob("*/*/motor.json"))
        self.assertGreater(len(caminhos),400)
        for caminho in caminhos:
            with self.subTest(caminho=caminho):
                self.assertEqual(C.validar(json.loads(caminho.read_text(encoding="utf-8-sig"))),[])
    def test_malformados(self):
        with tempfile.TemporaryDirectory() as pasta:
            motor=Path(pasta)/"motor.py"
            motor.write_text("raise RuntimeError('motor invalido nao deve ser carregado')",encoding="utf-8")
            contrato=Path(pasta)/"motor.json"
            for idx,documento in enumerate(casos()):
                with self.subTest(idx=idx):
                    self.assertTrue(C.validar(documento))
                    contrato.write_text(json.dumps(documento),encoding="utf-8")
                    with patch.object(C,"rodar",side_effect=AssertionError("execucao indevida")) as executar:
                        r=P.rodar_provas(pasta)
                        executar.assert_not_called()
                    self.assertFalse(r["aprovado"])
                    self.assertFalse(r["portoes"]["contrato"])
                    self.assertEqual(len(r["provas"]),1)
    def test_json_ilegivel(self):
        with tempfile.TemporaryDirectory() as pasta:
            p=Path(pasta)/"motor.json"
            p.write_text("{",encoding="utf-8")
            for idx in range(2):
                if idx: p.unlink()
                with patch.object(C,"rodar",side_effect=AssertionError("execucao indevida")):
                    r=P.rodar_provas(pasta)
                    self.assertFalse(r["aprovado"])
                    self.assertFalse(r["portoes"]["contrato"])
    def test_eco_nativo(self):
        r=P.rodar_provas(str(ECO))
        self.assertTrue(r["aprovado"],r)
        self.assertEqual(len(r["provas"]),6)
if __name__=="__main__":
    unittest.main(verbosity=2)
