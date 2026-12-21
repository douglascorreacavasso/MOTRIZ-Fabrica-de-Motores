import tempfile,unittest,json
from pathlib import Path
from cerberus.core import *
class TestCore(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)/'project'; self.root.mkdir(); (self.root/'data.json').write_text('{"ok":true}')
    def tearDown(self): self.tmp.cleanup()
    def test_snapshot(self): self.assertEqual(snapshot(self.root)['files']['data.json']['sha256'],sha(b'{"ok":true}'))
    def test_invalid_json(self):
        (self.root/'bad.json').write_text('{"x":NaN}'); self.assertEqual(audit(self.root)['status'],'REPROVADO')
    def test_duplicate(self): self.assertRaises(ValueError,strict_json,'{"x":1,"x":2}')
    def test_bad_python(self):
        (self.root/'bad.py').write_text('def x(:'); self.assertEqual(audit(self.root)['status'],'REPROVADO')
    def test_compare(self):
        a=snapshot(self.root); (self.root/'data.json').unlink(); (self.root/'new.txt').write_text('new'); d=compare(a,snapshot(self.root)); self.assertEqual(d['removed'],['data.json']); self.assertEqual(d['added'],['new.txt']); self.assertEqual(audit(self.root,baseline=a)['status'],'REPROVADO')
    def test_changed(self):
        a=snapshot(self.root); (self.root/'data.json').write_text('{}'); self.assertEqual(compare(a,snapshot(self.root))['changed'],['data.json'])
    def test_no_false_pass(self): self.assertEqual(audit(self.root)['status'],'INCONCLUSIVO')
    def test_gate(self):
        self.assertEqual(gate([]),'INCONCLUSIVO'); self.assertEqual(gate([result('x','a','PASS','ok')]),'APROVADO'); self.assertEqual(gate([result('x','a','ERROR','x')]),'INCONCLUSIVO')
    def test_required_file(self): self.assertEqual(audit(self.root,{'required_files':['not.txt']})['status'],'REPROVADO')
    def test_history(self):
        s=Store(Path(self.tmp.name)/'store'); r=audit(self.root); p=s.save(r); self.assertTrue(p.with_suffix('.html').exists()); self.assertEqual(len(s.history()),1); self.assertEqual(load(p)['id'],r['id'])
    def test_defect(self):
        s=Store(Path(self.tmp.name)/'store'); s.defect('Falha','Passos'); self.assertEqual(s.defects()[0][1],'Falha'); self.assertRaises(ValueError,s.defect,'','')
    def test_stress(self): self.assertEqual(stress(100,7)['status'],'PASS'); self.assertRaises(ValueError,stress,0)
    def test_symlink(self):
        try: (self.root/'link').symlink_to(self.root/'data.json')
        except OSError: self.skipTest('symlink indisponível')
        s=snapshot(self.root); self.assertFalse(s['complete']); self.assertNotIn('link',s['files'])
    def test_exclusion(self):
        d=self.root/'.git'; d.mkdir(); (d/'secret').write_text('x'); self.assertNotIn('.git/secret',snapshot(self.root)['files'])
    def test_no_execution(self):
        (self.root/'untrusted.py').write_text('raise RuntimeError("must not execute")'); self.assertEqual(audit(self.root)['status'],'INCONCLUSIVO')
if __name__=='__main__': unittest.main()
