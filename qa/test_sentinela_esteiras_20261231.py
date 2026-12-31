import unittest,pathlib,importlib.util,json,copy
ROOT=pathlib.Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location("sentinela",ROOT/"motores/sentinela-de-esteiras/0.1.0/motor.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
EX=json.loads((ROOT/"motores/sentinela-de-esteiras/0.1.0/motor.json").read_text())["exemplos"][0]
def plan():return copy.deepcopy(EX["entrada"]["dados"]["plano"])
def run(p,r=None):return m.executar({"dados":{"plano":p,"evidencias":r or []}})
def codes(q):return {x["codigo"] for x in q["erros_plano"]}
def receipts(p):
    h=run(p)["sha256_plano"]
    return [{"no":"a","sha256_plano":h,"entradas":{"i":"a"*64},"saidas":{"o":"b"*64}},{"no":"b","sha256_plano":h,"entradas":{"i":"a"*64},"saidas":{"o":"c"*64}},{"no":"j","sha256_plano":h,"entradas":{"a":"b"*64,"b":"c"*64},"saidas":{"o":"d"*64}}]
class Test(unittest.TestCase):
    def test_contract(self):
        got=m.executar(EX["entrada"])
        for k,v in EX["esperado"].items():self.assertEqual(got[k],v)
    def test_all_receipts(self):
        p=plan();r=run(p,receipts(p));self.assertTrue(r["recibos_consistentes_declarados"]);self.assertFalse(r["execucao_confirmada"])
    def test_missing_receipt(self):
        p=plan();r=run(p,receipts(p)[1:]);self.assertIn("j",r["recibos_pendentes"]);self.assertFalse(r["recibos_consistentes_declarados"])
    def test_hash_mismatch(self):
        p=plan();rs=receipts(p);rs[-1]["entradas"]["a"]="e"*64;r=run(p,rs)
        self.assertIn("hash_entrada_divergente",{x["codigo"] for x in r["problemas_recibos"]})
    def test_plan_change(self):
        p=plan();rs=receipts(p);p["nos"][0]["versao"]="1.0.1";self.assertFalse(run(p,rs)["recibos_consistentes_declarados"])
    def test_receipt_duplicate(self):
        p=plan();rs=receipts(p);self.assertFalse(run(p,rs+[rs[0]])["recibos_consistentes_declarados"])
    def test_receipt_invalid_hash(self):
        p=plan();rs=receipts(p);rs[0]["saidas"]["o"]="bad";self.assertFalse(run(p,rs)["recibos_consistentes_declarados"])
    def test_receipt_external_wrong(self):
        p=plan();rs=receipts(p);rs[0]["entradas"]["i"]="f"*64;self.assertFalse(run(p,rs)["recibos_consistentes_declarados"])
    def test_port_missing(self):
        p=plan();p["conexoes"].pop();self.assertIn("entradas_sem_vinculo",codes(run(p)))
    def test_port_duplicate(self):
        p=plan();p["conexoes"].append(p["conexoes"][0]);self.assertIn("porta_destino_ocupada",codes(run(p)))
    def test_port_wrong_type(self):
        p=plan();p["nos"][-1]["entradas"]["a"]="texto";self.assertIn("tipos_incompativeis",codes(run(p)))
    def test_type_direction(self):
        p=plan();p["nos"][0]["saidas"]["o"]="qualquer";self.assertIn("tipos_incompativeis",codes(run(p)))
    def test_cycle(self):
        p=plan();p["conexoes"][0]["origem"]="j";p["conexoes"][0]["saida"]="o";self.assertIn("ciclo",codes(run(p)))
    def test_join_missing(self):
        p=plan();p["nos"][-1]["juncao"]="nenhuma";self.assertIn("juncao_implicita",codes(run(p)))
    def test_fake_join(self):
        p=plan();p["nos"][0]["juncao"]="todos";self.assertIn("juncao_sem_multiplas_esteiras",codes(run(p)))
    def test_conflict(self):
        p=plan();p["nos"][0]["recursos_exclusivos"]=["cache"];p["nos"][1]["recursos_exclusivos"]=["cache"];self.assertIn("conflito_exclusivo_sem_ordem",codes(run(p)))
    def test_ordered_resource(self):
        p=plan();p["nos"][0]["recursos_exclusivos"]=["cache"];p["nos"][-1]["recursos_exclusivos"]=["cache"];self.assertTrue(run(p)["plano_valido"])
    def test_conflict_diff_depth(self):
        p=plan();n=copy.deepcopy(p["nos"][0]);n["id"]="k";n["entradas"]={"i":"inteiro"};n["recursos_exclusivos"]=["cache"];p["nos"].append(n);p["nos"][1]["recursos_exclusivos"]=["cache"];p["conexoes"].append({"origem":"a","saida":"o","destino":"k","entrada":"i"});self.assertIn("conflito_exclusivo_sem_ordem",codes(run(p)))
    def test_budgets(self):
        p=plan();p["limites"]={"ms":20,"memoria_mb":10};self.assertTrue({"limite_tempo_declarado_excedido","limite_memoria_conservador_excedido"}<=codes(run(p)))
    def test_invalid_node(self):
        p=plan();p["nos"].append(p["nos"][0]);self.assertIn("erro",run(p))
    def test_receipt_never_authorizes(self):
        p=plan();self.assertFalse(run(p,receipts(p))["autoriza_execucao"])
    def test_no_arbitrary_fields(self):
        p=plan();p["nos"][0]["comando"]="echo qualquer coisa";self.assertIn("erro",run(p))
    def test_empty(self):self.assertIn("erro",m.executar(None))
if __name__=="__main__":unittest.main()
