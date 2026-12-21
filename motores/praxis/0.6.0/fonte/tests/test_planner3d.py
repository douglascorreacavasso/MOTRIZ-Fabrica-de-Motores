import unittest,tempfile
from pathlib import Path
from dataclasses import replace
from praxis.physics3d import SCENES3, simulate, dist,R
from praxis.planner3d import search
from praxis.skills3d import Skills3D

class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.s=replace(SCENES3['Obstáculo elevado'],height=.15)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.m=Skills3D(Path(self.tmp.name)/'routes.sqlite3')
    def test_detour(self):
        r=search(self.s);self.assertFalse(r['attempts'][0]['success']);self.assertTrue(r['success']);self.assertNotEqual(r['best']['strategy'],'Direta');self.assertTrue(all(dist(f['object'],self.s.obstacle[:3])>=R+self.s.obstacle[3] for f in r['episode']['frames']))
    def test_direct(self):self.assertEqual(search(SCENES3['Transporte'])['best']['strategy'],'Direta')
    def test_heavy(self):self.assertFalse(search(SCENES3['Carga pesada'])['success'])
    def test_unreachable(self):self.assertFalse(search(SCENES3['Inalcançável 3D'])['success'])
    def test_budget(self):self.assertEqual(len(search(self.s,budget=2)['attempts']),2)
    def test_invalid_budget(self):
        with self.assertRaises(ValueError):search(self.s,budget=9)
    def test_waypoint_bounds(self):
        with self.assertRaises(ValueError):simulate(self.s,((10000.,0.,.15),))
    def test_learn_recall(self):
        r=self.m.learn(self.s);self.assertTrue(r['success']);self.assertTrue(self.m.recall(self.s)['success']);self.assertEqual(self.m.recall(self.s)['best']['score'],r['best']['score'])
    def test_scene_isolation(self):
        self.m.learn(self.s)
        with self.assertRaises(ValueError):self.m.recall(replace(self.s,mass=.4))
    def test_demo(self):
        r=self.m.demonstrate(self.s,((.73,.10,.15),(.73,-.18,.15)));self.assertTrue(r['success']);self.assertTrue(self.m.recall(self.s)['success'])
    def test_rejected_demo(self):
        self.assertFalse(self.m.demonstrate(self.s,[])['success']);self.assertIsNone(self.m.route(self.s))
    def test_bad_demo(self):
        for p in ([['x',0,0]],[[0,0,float('nan')]],[[True,0,0]],None):
            with self.assertRaises(ValueError):self.m.demonstrate(self.s,p)
    def test_retain_best(self):
        r=self.m.learn(self.s);self.m.demonstrate(self.s,((.84,.10,.15),(.84,-.18,.15)));self.assertEqual(self.m.recall(self.s)['best']['score'],r['best']['score'])
    def test_initial_collision(self):
        with self.assertRaises(ValueError):simulate(replace(SCENES3['Transporte'],obstacle=(.4,.38,.3,.03)))
