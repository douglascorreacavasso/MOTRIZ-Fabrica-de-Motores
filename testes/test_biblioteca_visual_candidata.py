import hashlib
import json
import pathlib
import shutil
import tempfile
import unittest
from motriz.servico import Fabrica

ROOT = pathlib.Path(__file__).resolve().parents[1]

class VisualCandidates(unittest.TestCase):
    def test_contract_hashes_and_candidate_registration(self):
        manifest = json.loads((ROOT / 'qa/catalogo-candidatos-visuais-20261229.json').read_text(encoding='utf-8'))
        records = manifest['candidatos']
        self.assertEqual(len(records), 15)
        self.assertEqual(len({r['slug'] for r in records}), 14)
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / 'dados').mkdir()
            (root / 'dados/motores_conhecidos.json').write_text('[]', encoding='utf-8')
            for r in records:
                rel = pathlib.Path('motores') / r['slug'] / r['versao']
                for filename, digest in r['arquivos'].items():
                    self.assertEqual(hashlib.sha256((ROOT / rel / filename).read_bytes()).hexdigest(), digest)
                shutil.copytree(ROOT / rel, root / rel)
            fabrica = Fabrica(str(root))
            slugs = {r['slug'] for r in records}
            versions = [r for r in fabrica.b.q('SELECT slug,versao,estado FROM versoes') if r['slug'] in slugs]
            self.assertEqual(len(versions), 15)
            self.assertTrue(all(r['estado'] == 'candidata' for r in versions))
            self.assertTrue(all(r['versao_ativa'] is None for r in fabrica.b.q('SELECT slug,versao_ativa FROM motores') if r['slug'] in slugs))
            self.assertEqual(len([r for r in fabrica.motores() if r['slug'] in slugs]), 14)
            self.assertEqual(fabrica.versao_pasta('diretor-visual')[0], '0.2.0')
            self.assertEqual(len(fabrica.registrar_embarcados()), 0)
            self.assertEqual(len(fabrica.b.q('SELECT aprovado FROM provas WHERE aprovado=1')), 15)
            try:
                fabrica.b.con.close()
            except AttributeError:
                pass

if __name__ == '__main__':
    unittest.main()
