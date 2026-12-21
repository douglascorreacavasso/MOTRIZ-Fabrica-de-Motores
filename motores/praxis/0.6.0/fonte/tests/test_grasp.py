import unittest
from dataclasses import replace
from praxis.grasp import Grip, assess, simulate_grip
from praxis.physics3d import SCENES3

class GraspTests(unittest.TestCase):
    def setUp(self): self.g=Grip(); self.s=SCENES3['Transporte']
    def test_nominal(self): self.assertTrue(assess(.25,self.g)['accepted'])
    def test_pressure(self): self.assertFalse(assess(.25,replace(self.g,pressure_limit_pa=1000))['accepted'])
    def test_small_opening(self): self.assertFalse(assess(.25,replace(self.g,opening_m=.08))['accepted'])
    def test_no_contact(self): self.assertFalse(assess(.25,replace(self.g,min_opening_m=.1))['accepted'])
    def test_asymmetric(self):
        c=assess(.25,replace(self.g,friction_left=.2,friction_right=.8));self.assertAlmostEqual(c['capacity_n'],8);self.assertAlmostEqual(c['pads'][0]['tangential_limit_n'],1.6)
    def test_heavy(self): self.assertFalse(assess(3,self.g)['accepted'])
    def test_zero_force(self): self.assertFalse(assess(.25,replace(self.g,max_normal_n=0))['accepted'])
    def test_nan(self):
        with self.assertRaises(ValueError): assess(float('nan'),self.g)
    def test_negative_area(self):
        with self.assertRaises(ValueError): assess(.25,replace(self.g,area_left_m2=-1))
    def test_compression_limit(self): self.assertAlmostEqual(assess(.25,replace(self.g,stiffness_n_m=100))['pads'][0]['normal_n'],.75)
    def test_success_episode(self): self.assertTrue(simulate_grip(self.s,self.g)['success'])
    def test_rejected_episode(self): self.assertIsNone(simulate_grip(self.s,replace(self.g,friction_left=0,friction_right=0))['episode'])
    def test_force_bound(self):
        r=simulate_grip(self.s,self.g);self.assertLessEqual(r['episode']['metrics']['peak_force_n'],r['contact']['capacity_n']+1e-8)
if __name__=='__main__': unittest.main()
