"""Independent analytic controls for a virtual tendon model. No physical fixtures."""
import copy,importlib.util,json,math,random,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"motores"/"tensao-cabos-tendoes"/"0.1.0"/"motor.py"
spec=importlib.util.spec_from_file_location("tendao",P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def cable(name="a",base=100,free=100,k=2,r=None,**kw):
 return dict(nome=name,comprimento_ref_mm=base,comprimento_livre_mm=free,rigidez_n_mm=k,acoplamentos=[10] if r is None else r,**kw)
def solve(q,cs,springs=None):
 d={"angulos_rad":q,"cabos":cs}
 if springs is not None:d["molas"]=springs
 return m.solve(d)

class TestTendao(unittest.TestCase):
 def test_constant_radius_analytic(self):
  r=solve([.5],[cable()])
  self.assertEqual(r["cabos"][0]["comprimento_mm"],105)
  self.assertEqual(r["cabos"][0]["tensao_n"],10)
  self.assertEqual(r["torque_total_nmm"],[-100]);self.assertEqual(r["energia_elastica_nmm"],25)
  self.assertEqual(r["rigidez_local_nmm_rad"],[[200]])
 def test_unilateral_and_transition(self):
  r=solve([0],[cable(free=110)])
  self.assertEqual(r["cabos"][0]["tensao_n"],0);self.assertEqual(r["cabos"][0]["folga_mm"],10)
  self.assertEqual(r["torque_total_nmm"],[0]);self.assertEqual(r["rigidez_local_nmm_rad"],[[0]])
  r=solve([0],[cable()])
  self.assertEqual(r["cabos"][0]["tensao_n"],0);self.assertIsNone(r["rigidez_local_nmm_rad"])
 def test_antagonist_and_spring(self):
  c=[cable("a",free=95),cable("b",free=95,r=[-10])]
  r=solve([.2],c,[{"referencia_rad":0,"rigidez_nmm_rad":30}])
  self.assertEqual([u["tensao_n"] for u in r["cabos"]],[14,6])
  self.assertAlmostEqual(r["torque_total_nmm"][0],-86);self.assertAlmostEqual(r["energia_elastica_nmm"],58.6)
  self.assertEqual(r["rigidez_local_nmm_rad"],[[430]])
  self.assertTrue(r["diagnostico_juntas"][0]["antagonismo_tensionado"])
  self.assertEqual(solve([0],c)["torque_total_nmm"],[0])
 def test_route_and_reel(self):
  c=cable(free=50,k=1,r=[0],recolhimento_mm=5);c.pop("comprimento_ref_mm")
  c["rota_ref"]={"segmentos_mm":[10,20],"arcos":[{"raio_mm":10,"angulo_rad":math.pi/2}]}
  r=solve([0], [c]);v=r["cabos"][0]
  self.assertAlmostEqual(v["comprimento_mm"],30+5*math.pi)
  self.assertAlmostEqual(v["tensao_n"],30+5*math.pi-45)
  self.assertEqual(v["comprimento_livre_efetivo_mm"],45)
 def test_spool_reel_work(self):
  c=cable(acionamento={"angulo_rad":.5,"raio_efetivo_mm":4})
  at=solve([0],[c])["cabos"][0]
  self.assertEqual(at["recolhimento_mm"],2)
  self.assertEqual(at["tensao_n"],4)
  self.assertEqual(at["torque_reacao_acionamento_nmm"],-16)
  h=1e-6;a=copy.deepcopy(c);b=copy.deepcopy(c)
  a["acionamento"]["angulo_rad"]-=h;b["acionamento"]["angulo_rad"]+=h
  derivative=(solve([0],[b])["energia_elastica_nmm"]-solve([0],[a])["energia_elastica_nmm"])/(2*h)
  self.assertAlmostEqual(derivative,-at["torque_reacao_acionamento_nmm"],places=6)
  c["recolhimento_mm"]=1;self.assertIn("erro",m.executar({"angulos_rad":[0],"cabos":[c]}))
 def test_variable_radius_signed_integral_and_knot(self):
  r=[{"pontos":[[-1,4],[0,6],[2,10]]}]
  a=solve([.5],[cable(free=95,r=r)])["cabos"][0]
  self.assertAlmostEqual(a["variacao_mm"],3.25);self.assertAlmostEqual(a["raios_efetivos_assinados_mm"][0],7)
  self.assertAlmostEqual(a["tensao_n"],16.5);self.assertAlmostEqual(a["torque_nmm"][0],-115.5)
  self.assertEqual(solve([.5],[cable(free=95,r=r)])["rigidez_local_nmm_rad"],[[131.]])
  self.assertAlmostEqual(solve([-.5],[cable(free=95,r=r)])["cabos"][0]["variacao_mm"],-2.75)
  knot=[{"pontos":[[-1,2],[0,6],[1,8]]}]
  self.assertIsNone(solve([0],[cable(free=95,r=knot)])["rigidez_local_nmm_rad"])
 def test_multijoint_cross_stiffness(self):
  r=solve([.2,.1],[cable(free=99,r=[3,-4])])
  for a,b in zip(r["torque_total_nmm"],[-7.2,9.6]):self.assertAlmostEqual(a,b)
  self.assertEqual(r["rigidez_local_nmm_rad"],[[18,-24],[-24,32]])
 def test_overload_is_diagnostic_not_clamp(self):
  r=solve([.5],[cable(limite_tensao_n=9)])
  self.assertIn({"tipo":"limite_declarado_excedido","cabo":"a"},r["alertas"])
  self.assertEqual(r["cabos"][0]["tensao_n"],10)
 def test_invalid_inputs(self):
  valid={"angulos_rad":[.2],"cabos":[cable()]}
  tests=[{},None,{"angulos_rad":[float("nan")],"cabos":[cable()]},{"angulos_rad":[True],"cabos":[cable()]},
         {"angulos_rad":[.2],"cabos":[cable(k=-1)]},{"angulos_rad":[.2],"cabos":[cable(recolhimento_mm=101)]},
         {"angulos_rad":[.2],"cabos":[cable(),cable()]},{"angulos_rad":[.2],"cabos":[cable(r=[])]},
         {"angulos_rad":[2],"cabos":[cable(r=[{"pontos":[[0,1],[1,2]]}])]},
         {"angulos_rad":[.2],"cabos":[cable(r=[{"pontos":[[0,1],[0,2]]}])]},
         {"angulos_rad":[.2],"cabos":[dict(cable(),rota_ref={})]},dict(valid,extra=1)]
  for x in tests:
   with self.subTest(x=x):self.assertIn("erro",m.executar(x))
 def test_virtual_work_gradient_randomized(self):
  rng=random.Random(20261230);h=1e-5;max_tau=0.;max_hess=0.
  for _ in range(100):
   q=[rng.uniform(-.6,.6),rng.uniform(-.6,.6)]
   cs=[cable("a",free=85,k=1.2,r=[{"pontos":[[-1,2],[0,3],[1,4]]},-4]),cable("b",free=89,k=.8,r=[-5,6])]
   springs=[{"referencia_rad":.05,"rigidez_nmm_rad":12},{"referencia_rad":-.12,"rigidez_nmm_rad":20}]
   r=solve(q,cs,springs);self.assertIsNotNone(r["rigidez_local_nmm_rad"])
   for i in range(2):
    lo=q.copy();hi=q.copy();lo[i]-=h;hi[i]+=h
    a=solve(lo,cs,springs);b=solve(hi,cs,springs)
    deriv=(b["energia_elastica_nmm"]-a["energia_elastica_nmm"])/(2*h)
    max_tau=max(max_tau,abs(deriv+r["torque_total_nmm"][i]))
    for j in range(2):
     hk=-(b["torque_total_nmm"][j]-a["torque_total_nmm"][j])/(2*h)
     max_hess=max(max_hess,abs(hk-r["rigidez_local_nmm_rad"][j][i]))
  self.assertLess(max_tau,1e-5);self.assertLess(max_hess,1e-5)
  print(json.dumps({"states":100,"virtual_work_max_error_nmm":max_tau,"stiffness_max_error":max_hess}))

if __name__=="__main__":unittest.main()
