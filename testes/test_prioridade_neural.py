import unittest
from motriz.prioridade_neural import avaliar
from motriz.mlp_reference import DynamicMLPReference
class TestR02(unittest.TestCase):
 def test_abstencao(self):
  s=avaliar([(g,{"idade":.4,"versoes":.3},1) for g in ("a","b","c")])
  self.assertEqual(s["atualizacoes"],0)
  self.assertFalse(s["promovido"])
 def test_candidato_mlp_e_baseline(self):
  rows=[(str(g),{"idade":a,"versoes":b},int(a>b)) for g in range(12) for _ in range(5) for a in (.1,.9) for b in (.2,.8)]
  s=avaliar(rows)
  self.assertGreater(s["atualizacoes"],0)
  self.assertFalse(s["promovido"])
  self.assertLessEqual(s["largura"],32)
  print("SINTETICO",s)
 def test_pesos_reais(self):
  m=DynamicMLPReference()
  x={"idade":.3,"versoes":.6}
  before=m.probability(x)
  for _ in range(24):m.learn(x,1)
  self.assertGreater(m.probability(x),before)
  self.assertTrue(m.W["idade"])
  before=m.probability(x);self.assertTrue(m.expand())
  self.assertAlmostEqual(m.probability(x),before)
if __name__=="__main__":unittest.main()
