import unittest, tempfile, math, os
from pathlib import Path
from dataclasses import replace
from praxis.physics3d import SCENES3, dist
from praxis.hand import fk_finger, LENGTHS, simulate_hand
from praxis.parallel import batch
from praxis.warmstart import first_feasible
from praxis.skills3d import Skills3D
from praxis.planner3d import search

class V06(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pinch=simulate_hand('pinch');cls.power=simulate_hand('power')
    def test_bones(self):
        p=fk_finger([.4,.5,.6],1.3)
        for a,b,l in zip(p,p[1:],LENGTHS): self.assertAlmostEqual(dist(a,b),l)
    def test_contacts(self):
        self.assertEqual(self.pinch['contact_count'],2);self.assertEqual(self.power['contact_count'],5)
    def test_dynamics(self):
        self.assertEqual(len(self.power['frames']),41)
        self.assertTrue(all(0<=q<=1.5 for f in self.power['frames'] for d in f['fingers'] for q in d['q_rad']))
        self.assertGreater(self.power['max_actuator_torque_nm'],0)
    def test_wrench(self):
        if self.power['quality']['epsilon'] is None: self.skipTest('SciPy opcional indisponível')
        self.assertFalse(self.pinch['quality']['force_closure']);self.assertTrue(self.power['quality']['force_closure']);self.assertGreater(self.power['quality']['epsilon'],0)
    def test_no_friction(self):
        r=simulate_hand('power',friction=0);self.assertEqual(r['vertical_friction_bound_n'],0)
        if r['quality']['epsilon'] is not None:self.assertFalse(r['quality']['force_closure'])
    def test_pressure(self): self.assertFalse(simulate_hand('power',pressure_limit=100)['pressure_ok'])
    def test_bad_hand(self):
        for kw in [dict(radius=float('nan')),dict(mode='bad'),dict(mass=0)]:
            with self.assertRaises(ValueError):simulate_hand(**kw)
    def test_parallel(self):
        scenes=[SCENES3['Transporte'],SCENES3['Carga pesada']]*2
        a=batch(scenes,parallel=False);b=batch(scenes,2)
        self.assertEqual([{k:v for k,v in r.items() if k!='pid'} for r in a['rows']],[{k:v for k,v in r.items() if k!='pid'} for r in b['rows']]);self.assertTrue(all(p!=os.getpid() for p in b['pids']))
    def test_bounds(self):
        with self.assertRaises(ValueError):batch([],2)
        with self.assertRaises(ValueError):batch([SCENES3['Transporte']],5)
    def test_warm(self):
        with tempfile.TemporaryDirectory() as d:
            m=Skills3D(Path(d)/'m.db');s=replace(SCENES3['Obstáculo elevado'],height=.15)
            cold=first_feasible(s);m.learn(s);warm=first_feasible(s,m)
            self.assertTrue(cold['success'] and warm['success']);self.assertTrue(warm['warm_hit']);self.assertEqual(len(warm['attempts']),1)
            self.assertFalse(first_feasible(replace(s,mass=.3),m)['warm_hit'])
    def test_bad_cache_falls_back(self):
        class Bad:
            def route(self,s):return ((99.,0.,.2),)
        s=SCENES3['Transporte'];r=first_feasible(s,Bad());self.assertTrue(r['success']);self.assertFalse(r['warm_hit']);self.assertEqual(len(r['attempts']),2)
    def test_failure(self):self.assertFalse(first_feasible(SCENES3['Carga pesada'])['success'])
    def test_adapter_converter(self):
        from adapters.lerobot_routes import convert_rows
        self.assertEqual(convert_rows([{'xyz':[.1,.2,.3]}],'xyz',[0,1,2])['waypoints'],[[.1,.2,.3]])
        with self.assertRaises(ValueError):convert_rows([{'xyz':[float('nan'),.2,.3]}],'xyz',[0,1,2])
    def test_adapter_mjcf_structure(self):
        import xml.etree.ElementTree as ET
        from adapters.mujoco_hand import model_xml
        root=ET.fromstring(model_xml()); self.assertEqual(len(root.findall('.//worldbody//joint')),15);self.assertEqual(len(root.findall('./actuator/position')),15)
