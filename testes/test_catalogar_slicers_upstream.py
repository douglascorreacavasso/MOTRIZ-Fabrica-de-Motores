"""Regression controls for source-only external slicer catalogue."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
def load_module():
 spec=importlib.util.spec_from_file_location("catalogar_slicers",ROOT/"qa/catalogar_slicers_upstream.py")
 mod=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(mod)
 return mod
class CatalogoSlicers(unittest.TestCase):
 def setUp(self):
  self.m=load_module()
  self.j=json.loads((ROOT/"qa/catalogo-slicers-upstream-20261229.json").read_text(encoding="utf-8"))
 def test_native_registration_source_only(self):
  result=self.m.catalogar(self.j)
  self.assertEqual(result["registrados"],64)
  self.assertEqual(result["ativos"],0)
  self.assertEqual(result["provas_aprovadas"],0)
  self.assertTrue(all(p["contrato_valido"] and not p["prova"]["aprovado"] for p in result["contratos"]))
 def test_reject_six_classes_of_invalid_manifest(self):
  changes=[lambda j:j["familias"][0].update(slug="../../tmp/escape"),lambda j:j["familias"].append(j["familias"][0]),lambda j:j["familias"][0].update(executavel=True),lambda j:j["origins"]["prusa"].update(commit="bad"),lambda j:j["familias"][0]["origens"][0]["arquivos"][0].update(path="src/libslic3r/../../evil.cpp"),lambda j:j["familias"][0]["origens"][0]["arquivos"][0].update(git_blob="wrong")]
  for i,change in enumerate(changes):
   with self.subTest(i=i):
    j=copy.deepcopy(self.j)
    change(j)
    with self.assertRaises(ValueError): self.m.validate_manifest(j)

if __name__=="__main__": unittest.main()
