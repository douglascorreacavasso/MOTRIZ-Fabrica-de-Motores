import unittest, math, random, json
from pathlib import Path
from dedalo import advanced as a, kinematics as k, topology as t

class AdvancedTests(unittest.TestCase):
    def test_ik_reachable(self):
        robot=a.preset('braco');rng=random.Random(46)
        for _ in range(30):
            q={'superior':rng.uniform(.2,.9),'inferior':rng.uniform(.2,.9)}
            r=a.ik(robot,'ponta',a.endpoint(robot,'ponta',q));self.assertTrue(r['converged'],r);self.assertLessEqual(r['error_m'],1e-5)
            k.forward(robot,r['joints'])
    def test_ik_limit(self):
        robot=a.preset('braco');r=a.ik(robot,'ponta',(3,0,0));self.assertFalse(r['converged']);k.forward(robot,r['joints'])
    def test_ik_prismatic(self):
        robot=t.default().add(t.Link('slide','base',(.1,.1,.1),1,(1,0,0),'prismatic',(1,0,0),-.3,.3));r=a.ik(robot,'slide',(1.2,0,0));self.assertTrue(r['converged']);self.assertAlmostEqual(r['joints']['slide'],.2,places=4)
    def test_ik_offchain(self):
        robot=a.preset('mao');r=a.ik(robot,'dedo2_ponta',a.endpoint(robot,'dedo2_ponta',{'dedo2':.5,'dedo2_ponta':.4}),{'dedo1':.2});self.assertTrue(r['converged']);self.assertEqual(r['joints']['dedo1'],.2)
    def test_segments(self):
        self.assertAlmostEqual(a.segment_distance((-1,0,0),(1,0,0),(0,-1,1),(0,1,1)),1)
        self.assertAlmostEqual(a.segment_distance((0,0,0),(0,0,0),(1,0,0),(2,0,0)),1)
        self.assertAlmostEqual(a.segment_distance((0,0,0),(1,0,0),(0,2,0),(1,2,0)),2)
    def test_tunneling(self):
        A=((0,0,0),(0,0,1),.001); B=((-1.013,0,.5),(-1.013,0,.5),.001);C=((.987,0,.5),(.987,0,.5),.001)
        self.assertTrue(all(a.clearance(A,((x,0,.5),(x,0,.5),.001))>0 for x in [-1.013+2*i/40 for i in range(41)]))
        r=a.linear_ccd(A,A,B,C);self.assertEqual(r['status'],'hit');self.assertLessEqual(r['earliest_possible_fraction'],.5055);self.assertGreaterEqual(r['witness_fraction'],.5055);self.assertLess(r['witness_fraction'],.5075)
    def test_clear_and_possible(self):
        A=((0,0,0),(0,0,1),.01);B=((-1,1,0),(-1,1,1),.01);C=((1,1,0),(1,1,1),.01)
        self.assertEqual(a.linear_ccd(A,A,B,C)['status'],'clear');self.assertEqual(a.linear_ccd(A,A,B,C,max_nodes=1)['status'],'clear')
        self.assertEqual(a.interval_ccd(lambda s:.01,100,max_nodes=1)['status'],'possible')
    def test_articulated_tunnel(self):
        r=t.Topology((t.Link('base',None,(.02,.02,.02),1),t.Link('slider','base',(.006,.006,.006),1,(-1.013,0,1),'prismatic',(1,0,0),-2,3),t.Link('obstacle','base',(.006,.006,.006),1,(0,0,1))))
        self.assertEqual(k.sweep(r,{}, {'slider':2},41)['colliding_samples'],0);self.assertEqual(a.articulated_ccd(r,{}, {'slider':2},'slider','obstacle')['status'],'hit')
    def test_presets(self):
        for n in ('braco','perna','mao','garra'):
            v=a.preset(n,1.2,.8,1.1);self.assertEqual(t.load(t.dump(v)),v);self.assertEqual(t.load(Path('modelos',n+'.json').read_text()),a.preset(n))
    def test_evolution(self):
        r=a.preset('braco');goals=[(.3,0,.6),(.1,0,.55)];result=a.coevolve(r,'ponta',goals,population=12,generations=15);self.assertEqual(result['evaluations'],180);self.assertGreater(result['best_fitness'],result['history'][0]['best']);self.assertEqual(result,a.coevolve(r,'ponta',goals,population=12,generations=15));best=t.load(json.dumps(result['best']['topology']));self.assertNotEqual(best,r)
        for q,goal,e in zip(result['best']['controller'],goals,result['best']['errors_m']):self.assertAlmostEqual(math.dist(a.endpoint(best,'ponta',q),goal),e)
    def test_ik_spatial(self):
        r=t.Topology((t.Link('base',None,(.1,.1,.1),1),t.Link('yaw','base',(.1,.1,.2),1,(0,0,.2),'revolute',(0,0,1),-2,2),t.Link('pitch','yaw',(.05,.05,.3),1,(0,0,.25),'revolute',(0,1,0),-2,2,pivot=(0,0,-.15)),t.Link('tip','pitch',(.05,.05,.05),1,(0,0,.175))))
        target=a.endpoint(r,'tip',{'yaw':.6,'pitch':.7});result=a.ik(r,'tip',target);self.assertTrue(result['converged'],result)
    def test_rotating_capsule(self):
        r=t.Topology((t.Link('base',None,(.02,.02,.02),1),t.Link('arm','base',(.01,.01,1),1,(0,0,.5),'revolute',(0,1,0),-2,2,pivot=(0,0,-.5)),t.Link('obstacle','base',(.02,.02,.02),1,(0,0,.8))))
        res=a.articulated_ccd(r,{'arm':-1},{'arm':1},'arm','obstacle');self.assertEqual(res['status'],'hit')
    def test_mujoco_pose_check(self):
        try:import mujoco
        except ImportError:self.skipTest('MuJoCo ausente')
        from dedalo.mujoco_adapter import check_topology
        self.assertTrue(check_topology(a.preset('braco'),{'superior':.5,'inferior':-.2})['passed'])
