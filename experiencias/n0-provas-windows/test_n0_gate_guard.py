import json, pathlib, subprocess, sys, tempfile, unittest
from n0_gate import canonical_name, exact_collision, evaluate


class GateTests(unittest.TestCase):
    def fixture(self):
        a = [{"id": str(i), "sha_verified": True} for i in range(46)]
        s = [{"id": str(i)} for i in range(46)]
        m = [{"slug": str(i), "registered_candidate": True, "proof_complete": True,
              "approved": True, "active": False} for i in range(36)]
        return a, s, m

    def test_normalization(self):
        self.assertEqual(canonical_name("VIGÍLIA"), "vigilia")
        self.assertEqual(exact_collision(["Vigília", "BETA"], ["vigilia"]), ["Vigília"])

    def test_gate_no_auto_advance(self):
        result = evaluate(*self.fixture())
        self.assertTrue(result["gate_passed"])
        self.assertFalse(result["can_begin_level1"])
        self.assertFalse(result["automatic_promotion"])

    def test_gate_explicit_next(self):
        self.assertTrue(evaluate(*self.fixture(), approved_next_level=True)["can_begin_level1"])

    def test_archive_hash_failure(self):
        a, s, m = self.fixture()
        a[0]["sha_verified"] = False
        self.assertFalse(evaluate(a, s, m)["gate_passed"])

    def test_missing_scan(self):
        a, s, m = self.fixture()
        s.pop()
        self.assertFalse(evaluate(a, s, m)["gate_passed"])

    def test_rejected_local_motor(self):
        a, s, m = self.fixture()
        m[0]["approved"] = False
        self.assertEqual(evaluate(a, s, m, True)["rejected"], ["0"])
        self.assertFalse(evaluate(a, s, m, True)["can_begin_level1"])

    def test_activation_blocked(self):
        a, s, m = self.fixture()
        m[1]["active"] = True
        self.assertFalse(evaluate(a, s, m)["gate_passed"])


class GuardTests(unittest.TestCase):
    def test_disposable_child(self):
        # All paths in this test are authored inert fixtures in a local temporary root.
        code = """
import pathlib, sys, os, json
from guard_runtime import install
root, outside = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
install([root, sys.base_prefix])
results = {}
results['read_allowed'] = (root / 'ok.txt').read_text() == 'ok'
checks = {'write': lambda: (root / 'never.txt').write_text('x'),
          'outside_read': lambda: outside.read_text(),
          'process': lambda: os.system('exit'),
          'env': lambda: os.putenv('QA_GUARD_FIXTURE', '1')}
for key, fn in checks.items():
    try: fn(); results[key] = False
    except PermissionError: results[key] = True
print(json.dumps(results))
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)
            root = p / "approved"
            root.mkdir()
            (root / "ok.txt").write_text("ok")
            outside = p / "outside.txt"
            outside.write_text("inert")
            result = subprocess.run([sys.executable, "-B", "-c", code, str(root), str(outside)],
                                    capture_output=True, text=True, check=True)
            self.assertTrue(all(json.loads(result.stdout).values()))
            self.assertFalse((root / "never.txt").exists())


if __name__ == "__main__":
    unittest.main()
