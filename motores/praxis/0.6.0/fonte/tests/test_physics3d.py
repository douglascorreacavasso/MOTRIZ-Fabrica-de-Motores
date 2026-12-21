import unittest
from dataclasses import replace
from praxis.physics3d import *

class PhysicsTests(unittest.TestCase):
    def test_ik(self):
        for p in [(.48,.24,.045),(.48,-.32,.32),(.4,.38,.3)]: self.assertLess(dist(fk(ik(p))[-1],p),1e-9)
    def test_transport(self):
        r=simulate(SCENES3['Transporte']);self.assertTrue(r['success']);self.assertLess(r['metrics']['error_m'],.025);self.assertGreater(r['metrics']['max_height_m'],.25)
    def test_obstacle(self):
        s=SCENES3['Obstáculo elevado'];r=simulate(s);self.assertTrue(r['success']);self.assertTrue(all(dist(f['object'],s.obstacle[:3])>=R+s.obstacle[3] for f in r['frames']))
    def test_force_limit(self):
        r=simulate(SCENES3['Transporte']);self.assertLessEqual(r['metrics']['peak_force_n'],r['metrics']['grasp_limit_n']+1e-9)
    def test_heavy(self): self.assertFalse(simulate(SCENES3['Carga pesada'])['success'])
    def test_slip(self): self.assertFalse(simulate(SCENES3['Baixa aderência'])['success'])
    def test_unreachable(self):
        with self.assertRaises(ValueError):simulate(SCENES3['Inalcançável 3D'])
    def test_low_route(self):
        with self.assertRaises(ValueError):simulate(replace(SCENES3['Obstáculo elevado'],height=.15))
    def test_nan(self):
        with self.assertRaises(ValueError):simulate(replace(SCENES3['Transporte'],mass=float('nan')))
    def test_floor(self): self.assertTrue(all(f['object'][2]>=R for f in simulate(SCENES3['Transporte'])['frames']))
    def test_release(self):
        r=simulate(SCENES3['Transporte']);self.assertTrue(all(not f['grasp'] for f in r['frames'] if f['phase'] in ('SOLTAR','RECUAR','ESTABILIZAR')))
    def test_repeat(self):self.assertEqual(simulate(SCENES3['Transporte']),simulate(SCENES3['Transporte']))
    def test_recovery(self):self.assertTrue(simulate(replace(SCENES3['Carga pesada'],normal=25))['success'])
if __name__=='__main__':unittest.main()
