import importlib.util,pathlib,json,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
U="unidade-declarada";V="catalogo-versionado";I="interface-documentada"
def run(id,e):
    s=importlib.util.spec_from_file_location(id,ROOT/"motores"/id/"0.1.0"/"motor.py")
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar(e)
def u(v=100,x="cm",d="comprimento",id="a"):return dict(id=id,dimensao=d,unidade=x,valor=v)
def c(v="1.0.0",d="A",id="a"):return dict(id=id,versao=v,descricao=d)
def i(t="texto",o=True,d="descr",e="ex",f="a"):return dict(interface="leitura",campo=f,tipo=t,obrigatorio=o,descricao=d,exemplo=e)
class T(unittest.TestCase):
    def test_contracts(self):
        for m in (U,V,I):
            j=json.loads((ROOT/"motores"/m/"0.1.0"/"motor.json").read_text())["exemplos"][0]
            got=run(m,j["entrada"])
            for k,v in j["esperado"].items():self.assertEqual(got[k],v)
    def test_u_cm(self):self.assertEqual(run(U,{"medidas":[u()]})["resultados"][0]["valor_canonico"],1)
    def test_u_f(self):self.assertEqual(run(U,{"medidas":[u(32,"F","temperatura")]})["resultados"][0]["valor_canonico"],273.15)
    def test_u_f_zero(self):self.assertEqual(run(U,{"medidas":[u(-459.67,"F","temperatura")]})["resultados"][0]["valor_canonico"],0)
    def test_u_invalid_dimension(self):self.assertFalse(run(U,{"medidas":[u(x="kg")]})["consistente"])
    def test_u_negative(self):self.assertFalse(run(U,{"medidas":[u(-1)]})["consistente"])
    def test_u_nan(self):self.assertFalse(run(U,{"medidas":[u(float("nan"))]})["consistente"])
    def test_u_duplicate(self):self.assertFalse(run(U,{"medidas":[u(),u()]})["consistente"])
    def test_u_unknown(self):self.assertFalse(run(U,{"medidas":[u(x="xyz")]})["consistente"])
    def test_c_semver(self):self.assertTrue(run(V,{"anterior":[c("1.9.0")],"atual":[c("1.10.0")]})["consistente"])
    def test_c_regress(self):self.assertEqual(run(V,{"anterior":[c("2.0.0")],"atual":[c()]})["alertas"][0]["estado"],"retrocesso")
    def test_c_nominal_change(self):self.assertFalse(run(V,{"anterior":[c()],"atual":[c(d="B")]})["consistente"])
    def test_c_removed(self):self.assertFalse(run(V,{"anterior":[c()],"atual":[]})["consistente"])
    def test_c_added(self):self.assertTrue(run(V,{"anterior":[],"atual":[c()]})["consistente"])
    def test_c_bad_version(self):self.assertFalse(run(V,{"anterior":[],"atual":[c("01.0.0")]})["consistente"])
    def test_c_duplicate(self):self.assertFalse(run(V,{"anterior":[],"atual":[c(),c()]})["consistente"])
    def test_i_missing(self):self.assertEqual(run(I,{"contrato":[i()],"documentacao":[]})["cobertura"],0)
    def test_i_type(self):self.assertFalse(run(I,{"contrato":[i()],"documentacao":[i("numero")]})["completo"])
    def test_i_required(self):self.assertFalse(run(I,{"contrato":[i()],"documentacao":[i(o=False)]})["completo"])
    def test_i_extra(self):self.assertFalse(run(I,{"contrato":[i()],"documentacao":[i(),i(f="b")]})["completo"])
    def test_i_missing_example(self):self.assertFalse(run(I,{"contrato":[i()],"documentacao":[i(e="")]})["completo"])
    def test_i_duplicate(self):self.assertFalse(run(I,{"contrato":[i()],"documentacao":[i(),i()]})["completo"])
    def test_baseline(self):self.assertFalse("1.10.0">"1.9.0");self.assertTrue(run(V,{"anterior":[c("1.9.0")],"atual":[c("1.10.0")]})["consistente"])
    def test_wrapper(self):
        for id in (U,V,I):self.assertIn("erro",run(id,None))
if __name__=="__main__":unittest.main()
