import unittest, tempfile, json
from pathlib import Path
from dataclasses import replace
from praxis.core import *
from praxis.memory import Memory

class CoreTests(unittest.TestCase):
    def test_kinematics(self):
        for q in [(0.,.6),(1.,-1.),(-2.,1.5)]:
            p=fk(q,(.58,.48))[-1]; self.assertTrue(any(dist(fk(x,(.58,.48))[-1],p)<1e-8 for x in ik(p,(.58,.48))))
    def test_nominal(self):
        for n in ('Básico','Precisão','Obstáculo'):
            with self.subTest(n=n): self.assertTrue(verify(plan_task(SCENES[n]),SCENES[n]))
    def test_unreachable(self):
        with self.assertRaises(PlanError): plan_task(SCENES['Inalcançável'])
    def test_obstacle_requires_detour(self):
        s=SCENES['Obstáculo']; p=plan_task(s)
        self.assertIsNone(edge(p.transfer[0],p.transfer[-1],s,True)); self.assertTrue(verify(p,s))
    def test_payload_collision(self):
        s=SCENES['Básico']; q=ik(s.source,s.lengths)[0]; x,y=fk(q,s.lengths)[-1]
        s=replace(s,obstacles=(Circle(x+.06,y,.01),),radius=.09)
        self.assertFalse(valid(q,s,True))
    def test_invalid_scene(self):
        with self.assertRaises(PlanError): plan_task(replace(SCENES['Básico'],radius=float('nan')))
    def test_corrupt_plan(self):
        s=SCENES['Básico']; p=plan_task(s); p.transfer[-1]=(0.,0.)
        self.assertFalse(verify(p,s))
    def test_memory(self):
        s=SCENES['Básico']; p=plan_task(s)
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'memory.db'; m=Memory(db); self.assertIsNone(m.best(s)); m.record(s,p)
            m=Memory(db); self.assertTrue(verify(m.best(s),s)); self.assertIsNone(m.best(SCENES['Precisão']))
            f=Path(d)/'export.json';m.export(f);self.assertEqual(len(json.loads(f.read_text())['episodes']),1)
    def test_reject_invalid_demo(self):
        s=SCENES['Básico']; p=plan_task(s);p.approach=[]
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): Memory(Path(d)/'m.db').record(s,p)
    def test_determinism(self):
        s=SCENES['Obstáculo']; self.assertEqual(plan_task(s,7),plan_task(s,7))
    def test_joint_limits(self):
        self.assertFalse(valid((4.,0.),SCENES['Básico']))
        self.assertFalse(valid((0.,3.),SCENES['Básico']))
if __name__=='__main__': unittest.main()
