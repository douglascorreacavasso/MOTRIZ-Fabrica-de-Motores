import importlib.util, pathlib, json, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
F="faixa-documental";D="caderno-evidencias";C="contraprova-tabelar"
def run(id,e):
    s=importlib.util.spec_from_file_location(id,ROOT/"motores"/id/"0.1.0"/"motor.py")
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar(e)
def linha(v=10,u=0.2,id="a"):
    return {"id":id,"nominal_mm":10,"tolerancia_mm":1,"medido_mm":v,"incerteza_mm":u,"fonte":"ficha"}
def req(id="a"):return {"id":id,"descricao":"manual"}
def ev(r="a",h="a"*64,id="e"):return {"id":id,"requisito":r,"sha256":h,"origem":"manual"}
def caso(v=10,id="a",**kw):return dict(id=id,esperado=10,observado=v,**kw)
class Tests(unittest.TestCase):
    def test_contract_examples(self):
        for id in (F,D,C):
            j=json.loads((ROOT/"motores"/id/"0.1.0"/"motor.json").read_text())["exemplos"][0]
            a=run(id,j["entrada"])
            for k,v in j["esperado"].items():self.assertEqual(a[k],v)
    def test_faixa_dentro(self):self.assertTrue(run(F,{"medidas":[linha(10.8)]})["todos_dentro"])
    def test_faixa_fora(self):self.assertEqual(run(F,{"medidas":[linha(12)]})["resumo"]["fora"],1)
    def test_faixa_inconclusiva(self):self.assertEqual(run(F,{"medidas":[linha(10.9)]})["resumo"]["indeterminado"],1)
    def test_faixa_incerteza_negativa(self):self.assertFalse(run(F,{"medidas":[linha(u=-1)]})["valido"])
    def test_faixa_duplicada(self):self.assertFalse(run(F,{"medidas":[linha(),linha()]})["valido"])
    def test_faixa_nao_finita(self):self.assertFalse(run(F,{"medidas":[linha(float("nan"))]})["valido"])
    def test_doc_faltante(self):self.assertEqual(run(D,{"requisitos":[req(),req("b")],"evidencias":[ev()]})["cobertura"],0.5)
    def test_doc_orfao(self):self.assertFalse(run(D,{"requisitos":[req()],"evidencias":[ev("b")]})["completo"])
    def test_doc_hash(self):self.assertFalse(run(D,{"requisitos":[req()],"evidencias":[ev(h="a")]})["completo"])
    def test_doc_id(self):self.assertFalse(run(D,{"requisitos":[req()],"evidencias":[ev(),ev()]})["completo"])
    def test_doc_hash_lowercase(self):self.assertEqual(run(D,{"requisitos":[req()],"evidencias":[ev(h="A"*64)]})["requisitos"][0]["evidencias"][0]["sha256"],"a"*64)
    def test_doc_req_repetido(self):self.assertFalse(run(D,{"requisitos":[req(),req()],"evidencias":[ev()]})["completo"])
    def test_contraprov_abs(self):self.assertTrue(run(C,{"casos":[caso(11,tol_abs=1)]})["passou"])
    def test_contraprov_rel(self):self.assertTrue(run(C,{"casos":[caso(11,tol_rel=.1)]})["passou"])
    def test_contraprov_divergencia(self):self.assertEqual(run(C,{"casos":[caso(12,tol_rel=.1)]})["divergencias"],["a"])
    def test_contraprov_duplicado(self):self.assertFalse(run(C,{"casos":[caso(),caso()]})["passou"])
    def test_contraprov_nan(self):self.assertFalse(run(C,{"casos":[caso(float("nan"))]})["passou"])
    def test_contraprov_bool(self):self.assertFalse(run(C,{"casos":[caso(True)]})["passou"])
    def test_contraprov_invalid_tol(self):self.assertFalse(run(C,{"casos":[caso(tol_abs=-1)]})["passou"])
    def test_baseline_missing_uncertainty(self):
        medida=linha(10.9)
        self.assertTrue(abs(medida["medido_mm"]-medida["nominal_mm"])<=medida["tolerancia_mm"])
        self.assertFalse(run(F,{"medidas":[medida]})["todos_dentro"])
    def test_wrapper(self):
        for id in (F,D,C):self.assertIn("erro",run(id,None))
if __name__=="__main__":unittest.main()
