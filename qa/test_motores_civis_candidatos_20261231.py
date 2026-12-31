import json, importlib.util, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
def run(slug,e):
    path=ROOT/"motores"/slug/"0.1.0"/"motor.py"
    spec=importlib.util.spec_from_file_location(slug,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.executar(e)
R="trama-passiva";S="registro-sensorial";P="pecas-rastreaveis"
def r(ref="R1",terminais=None,valor=10,unidade="ohm"):
    return dict(ref=ref,tipo="R",valor=valor,unidade=unidade,terminais=terminais or ["a","b"])
def s(ts=0,v=20,u="C",t="temperatura"):
    return dict(sensor="s",tipo=t,unidade=u,valor=v,timestamp_s=ts)
class QA(unittest.TestCase):
    def test_contract_examples(self):
        for motor in (R,S,P):
            with self.subTest(motor=motor):
                c=json.loads((ROOT/"motores"/motor/"0.1.0"/"motor.json").read_text())
                ex=c["exemplos"][0];got=run(motor,ex["entrada"])
                for k,v in ex["esperado"].items():self.assertEqual(got[k],v)
    def test_malha_duplicada(self):
        self.assertFalse(run(R,{"componentes":[r(),r()]})["consistente"])
    def test_malha_unidade(self):
        self.assertFalse(run(R,{"componentes":[r(unidade="V")]})["consistente"])
    def test_malha_valor(self):
        for v in (0,-2,True,float("nan"),float("inf")):
            self.assertFalse(run(R,{"componentes":[r(valor=v)]})["consistente"])
    def test_malha_rede(self):
        self.assertFalse(run(R,{"componentes":[r(terminais=["a","a"])]})["consistente"])
    def test_malha_ilhas(self):
        a=run(R,{"componentes":[r(),r("R2",["c","d"])]})
        self.assertEqual(a["ilhas"],[["a","b"],["c","d"]]);self.assertEqual(len(a["avisos"]),5)
    def test_sensor_gap(self):
        q=run(S,{"amostras":[s(),s(12)],"intervalo_max_s":10})
        self.assertEqual(q["series"][0]["lacunas"][0]["segundos"],12)
    def test_sensor_duplicado(self):
        self.assertFalse(run(S,{"amostras":[s(),s()],"intervalo_max_s":1})["consistente"])
    def test_sensor_desordem(self):
        self.assertFalse(run(S,{"amostras":[s(10),s(1)],"intervalo_max_s":1})["consistente"])
    def test_sensor_humidade(self):
        self.assertFalse(run(S,{"amostras":[s(0,101,"%","umidade")],"intervalo_max_s":1})["consistente"])
    def test_sensor_unidade(self):
        self.assertFalse(run(S,{"amostras":[s(0,20,"K")],"intervalo_max_s":1})["consistente"])
    def test_sensor_nan(self):
        self.assertFalse(run(S,{"amostras":[s(0,float("nan"))],"intervalo_max_s":1})["consistente"])
    def test_sensor_intervalo(self):
        self.assertIn("erro",run(S,{"amostras":[s()],"intervalo_max_s":0}))
    def test_pecas_faltam(self):
        q=run(P,{"ficha":[{"id":"a","quantidade":3,"descricao":"suporte","fonte":"doc"}],"inventario":[{"id":"a","quantidade":1}]})
        self.assertEqual(q["faltam_total"],2);self.assertFalse(q["consistente"])
    def test_pecas_sobram(self):
        q=run(P,{"ficha":[],"inventario":[{"id":"a","quantidade":1}]})
        self.assertEqual(q["sobram_total"],1);self.assertFalse(q["consistente"])
    def test_pecas_proveniencia(self):
        q=run(P,{"ficha":[{"id":"a","quantidade":1,"descricao":"suporte"}],"inventario":[{"id":"a","quantidade":1}]})
        self.assertFalse(q["consistente"]);self.assertEqual(q["erros"][0]["codigo"],"documentacao_incompleta")
    def test_pecas_duplicado(self):
        x={"id":"a","quantidade":1,"descricao":"suporte","fonte":"f"}
        self.assertFalse(run(P,{"ficha":[x,x],"inventario":[{"id":"a","quantidade":1}]})["consistente"])
    def test_pecas_soma_lotes(self):
        x={"id":"a","quantidade":3,"descricao":"suporte","fonte":"f"}
        self.assertTrue(run(P,{"ficha":[x],"inventario":[{"id":"a","quantidade":1},{"id":"a","quantidade":2}]})["consistente"])
    def test_invalid_wrapper(self):
        for m in (R,S,P):self.assertIn("erro",run(m,None))
    def test_baseline_presenca_vs_contrato(self):
        casos=[(R,{"componentes":[r(),r()]}),(S,{"amostras":[s(),s()],"intervalo_max_s":1}),(P,{"ficha":[{"id":"a","quantidade":2,"descricao":"x","fonte":"doc"}],"inventario":[{"id":"a","quantidade":1}]})]
        self.assertTrue(all(bool(e) for _,e in casos))
        self.assertTrue(all(not run(m,e)["consistente"] for m,e in casos))
if __name__=="__main__":unittest.main()
