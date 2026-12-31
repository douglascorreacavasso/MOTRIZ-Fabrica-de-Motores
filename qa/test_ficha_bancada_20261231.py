import pathlib,importlib.util,json,copy,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location("ficha",ROOT/"motores/ficha-de-bancada/0.1.0/motor.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
EX=json.loads((ROOT/"motores/ficha-de-bancada/0.1.0/motor.json").read_text())["exemplos"][0]
def par():return copy.deepcopy(EX["entrada"]["pares"][0])
def run(p):return m.executar({"pares":[p]})["pares"][0]
class T(unittest.TestCase):
    def test_contract(self):
        r=m.executar(EX["entrada"])
        for k,v in EX["esperado"].items():self.assertEqual(r[k],v)
    def test_faixa_total(self):
        p=par();p["modulo"]["faixa_v"]=[5.0,5.1]
        self.assertEqual(run(p)["estado"],"incompativel_no_declarado")
    def test_limite_faixa(self):
        p=par();p["modulo"]["faixa_v"]=p["fonte"]["faixa_v"]
        self.assertTrue(run(p)["criterios"]["faixa_tensao_contida"])
    def test_corrente(self):
        p=par();p["modulo"]["corrente_max_ma"]=700
        self.assertFalse(run(p)["criterios"]["corrente_declarada_suficiente"])
    def test_interface_nome(self):
        p=par();p["modulo"]["interface"]["nome"]="I2C"
        self.assertFalse(run(p)["criterios"]["nome_interface_igual"])
    def test_interface_versao(self):
        p=par();p["modulo"]["interface"]["versao"]="B"
        self.assertFalse(run(p)["criterios"]["versao_interface_igual"])
    def test_interface_conector(self):
        p=par();p["modulo"]["interface"]["conector"]="rótulo Y"
        self.assertFalse(run(p)["criterios"]["rotulo_conector_igual"])
    def test_source_missing(self):
        p=par();p["modulo"]["fonte_documental"]="desconhecido"
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_unknown_connector(self):
        p=par();p["modulo"]["interface"]["conector"]="?"
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_interface_unknown(self):
        p=par();p["modulo"]["interface"]["nome"]="outro"
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_missing_current(self):
        p=par();p["modulo"].pop("corrente_max_ma")
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_nan(self):
        p=par();p["modulo"]["corrente_max_ma"]=float("nan")
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_bool(self):
        p=par();p["modulo"]["corrente_max_ma"]=True
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_voltage_outscope(self):
        p=par();p["fonte"]["faixa_v"]=[24,25]
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_current_outscope(self):
        p=par();p["modulo"]["corrente_max_ma"]=2100
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_unknown_class(self):
        p=par();p["modulo"]["classe"]="industrial"
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_duplicate_id(self):
        p=par();p["modulo"]["id"]=p["fonte"]["id"]
        self.assertEqual(run(p)["estado"],"indeterminado")
    def test_never_authorizes(self):
        r=m.executar({"pares":[par()]});self.assertFalse(r["autoriza_ligacao_fisica"]);self.assertFalse(r["seguranca_eletrica_comprovada"])
    def test_baseline_nominal_only(self):
        p=par();p["modulo"]["faixa_v"]=[5.0,5.0]
        self.assertEqual(sum(p["fonte"]["faixa_v"])/2,5.0)
        self.assertFalse(run(p)["criterios"]["faixa_tensao_contida"])
    def test_invalid_wrapper(self):self.assertIn("erro",m.executar(None))
if __name__=="__main__":unittest.main()
