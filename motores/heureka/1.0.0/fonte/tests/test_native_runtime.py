import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from heureka import native_runtime as nr

class RuntimeProtocol(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); (self.root/'worker').mkdir()
        self.exe=self.root/('python.exe' if os.name=='nt' else 'python')
        self.exe.touch()
        self.entry=self.root/'worker'/'entry.py'
        manifest={'protocol':1,'versions':{n:'fixture' for n in nr.ENGINES}}
        (self.root/'runtime.json').write_text(json.dumps(manifest))
        self.env=patch.dict(os.environ,{'HEUREKA_SCIENCE_RUNTIME':str(self.root),'HEUREKA_NATIVE_CACHE':str(self.root/'cache')})
        self.env.start();self.addCleanup(self.env.stop)
        self.entry.write_text('import sys, json\nr=json.load(open(sys.argv[1]))\njson.dump({"protocol":1,"result":{"kind":"protocol fixture"}},open(sys.argv[2],"w"))\n')
        # Test real transport using the current interpreter. The fixture is not a scientific engine.
        self.parts=patch('heureka.native_runtime._runtime_parts',return_value=(self.root,Path(sys.executable),self.entry,manifest))
    def test_probe_transport(self):
        with self.parts:self.assertEqual(nr.probe()['kind'],'protocol fixture')
    def test_manifest_missing(self):
        (self.root/'runtime.json').unlink()
        self.assertIsNone(nr.bundled_info())
    def test_error_not_fallback(self):
        self.entry.write_text('import sys, json\njson.dump({"protocol":1,"error":"invalid hypothesis"},open(sys.argv[2],"w"))')
        with self.parts,self.assertRaisesRegex(ValueError,'invalid hypothesis'):nr.probe()
    def test_invalid_protocol(self):
        self.entry.write_text('import sys\nopen(sys.argv[2],"w").write("{}")')
        with self.parts,self.assertRaises(nr.RuntimeUnavailable):nr.probe()
    def test_timeout(self):
        self.entry.write_text('import time\ntime.sleep(30)')
        with self.parts,self.assertRaisesRegex(nr.RuntimeUnavailable,'Tempo limite'):nr.invoke({'action':'probe'},.3)
    def test_missing_result(self):
        self.entry.write_text('raise SystemExit(3)')
        with self.parts,self.assertRaises(nr.RuntimeUnavailable):nr.probe()

if __name__=='__main__':unittest.main()
