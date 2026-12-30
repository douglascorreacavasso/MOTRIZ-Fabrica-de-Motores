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
            try:
                slugs = {r['slug'] for r in records}
                versions = [r for r in fabrica.b.q('SELECT slug,versao,estado FROM versoes') if r['slug'] in slugs]
                self.assertEqual(len(versions), 15)
                self.assertTrue(all(r['estado'] == 'candidata' for r in versions))
                self.assertTrue(all(r['versao_ativa'] is None for r in fabrica.b.q('SELECT slug,versao_ativa FROM motores') if r['slug'] in slugs))
                self.assertEqual(len([r for r in fabrica.motores() if r['slug'] in slugs]), 14)
                self.assertEqual(fabrica.versao_pasta('diretor-visual')[0], '0.2.0')
                self.assertEqual(len(fabrica.registrar_embarcados()), 0)
                self.assertEqual(len(fabrica.b.q('SELECT aprovado FROM provas WHERE aprovado=1')), 15)
            finally:
                fabrica.b.con.close()

    def test_documental_candidates(self):
        from motriz import contrato as C, provas as P
        manifest = json.loads((ROOT / 'qa/catalogo-evolucao-documental-20261229.json').read_text(encoding='utf-8'))
        frozen = ROOT / 'qa/holdout-documental-20261229.json'
        self.assertEqual(hashlib.sha256(frozen.read_bytes()).hexdigest(), manifest['holdout_sha256'])
        holdout = json.loads(frozen.read_text(encoding='utf-8-sig'))
        for record in manifest['candidatos']:
            slug = record['slug']
            folder = ROOT / 'motores' / slug / record['versao']
            for name, digest in record['arquivos'].items():
                self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
            rows = [r for r in holdout if r['motor'] == slug]
            result = C.rodar(str(folder), [{'entrada': r['input'], 'parametros': {}} for r in rows])
            outs = result.get('saidas', result.get('resultados'))
            self.assertEqual(len(outs), record['holdout']['total'])
            key = 'pode_publicar' if slug == 'ariadne' else 'transferiu'
            actual = sum(bool(x.get('saida', x).get(key)) == row['expected'] for row, x in zip(rows, outs))
            self.assertEqual(actual, record['holdout']['candidate'])
            proof = P.rodar_provas(str(folder))
            self.assertTrue(proof['aprovado'])
            self.assertEqual(len(proof['provas']), 6)

    def test_corel_planning_only(self):
        from motriz import provas as P
        manifest = json.loads((ROOT / 'qa/catalogo-coreldraw-20261229.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['candidatos']), 2)
        for r in manifest['candidatos']:
            folder = ROOT / 'motores' / r['slug'] / r['versao']
            for name, digest in r['arquivos'].items():
                self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
            proof = P.rodar_provas(str(folder))
            self.assertTrue(proof['aprovado'])
            self.assertEqual(len(proof['provas']), 6)

    def test_evolution_r3(self):
        from motriz import contrato as C, provas as P
        from oracle_folha_visual import oracle
        manifest = json.loads((ROOT / 'qa/catalogo-evolucao-r3-20261229.json').read_text(encoding='utf-8'))
        for r in manifest['candidatos']:
            slug = r['slug']
            folder = ROOT / 'motores' / slug / r['versao']
            for name, digest in r['arquivos'].items():
                self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
            proof = P.rodar_provas(str(folder))
            self.assertTrue(proof['aprovado'])
            self.assertEqual(len(proof['provas']), 6)
            if slug not in ('janus', 'folha'):
                continue
            frozen = ROOT / ('qa/holdout-' + slug + '-20261229.json')
            self.assertEqual(hashlib.sha256(frozen.read_bytes()).hexdigest(), manifest[slug + '_holdout_sha256'])
            hold = json.loads(frozen.read_text(encoding='utf-8-sig'))
            if slug == 'janus':
                batch = [{'entrada': row['input'], 'parametros': row['params']} for row in hold]
                result = C.rodar(str(folder), batch, limite_s=90)['resultados']
                self.assertEqual(len(result), 28)
                for r0, row in zip(result, hold):
                    self.assertTrue(r0['ok'])
                    self.assertEqual(sorted([x['peca'], x['erro']] for x in r0['saida']['diferencas']), row['expected'])
            else:
                for case in hold['cases']:
                    r0 = C.rodar(str(folder), [case])['resultados'][0]
                    self.assertTrue(r0['ok'])
                    self.assertTrue(oracle(r0['saida'], case)['pass'])
                for case in hold['bad']:
                    r0 = C.rodar(str(folder), [case])['resultados'][0]
                    self.assertTrue(r0['ok'])
                    self.assertIn('erro', r0['saida'])

    def test_startup_allowlist_blocks_unlisted_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / 'dados').mkdir()
            (root / 'dados/motores_conhecidos.json').write_text('[]', encoding='utf-8')
            # Fixture only: valid contract/proof for an explicitly unauthorized slug.
            template = ROOT / 'motores/harmonia-cromatica/0.1.0'
            for slug in ('harmonia-cromatica', 'nao-autorizado-teste'):
                shutil.copytree(template, root / 'motores' / slug / '0.1.0')
            fab = Fabrica(str(root))
            try:
                permitted = fab.b.q("SELECT estado FROM versoes WHERE slug='harmonia-cromatica'")
                self.assertEqual(permitted, [{'estado':'candidata'}])
                self.assertEqual(fab.b.q("SELECT slug FROM motores WHERE slug='nao-autorizado-teste'"), [])
                fab.cfg['motores_embarcados_autorizados'] = [{'slug':'../escape','versao':'0.1.0'}]
                self.assertEqual(fab.registrar_embarcados(), [])
                fab.cfg['motores_embarcados_autorizados'] = []
                self.assertEqual(fab.registrar_embarcados(), [])
                self.assertEqual(fab.b.q("SELECT versao_ativa FROM motores WHERE slug='harmonia-cromatica'"), [{'versao_ativa': None}])
            finally:
                fab.b.con.close()

if __name__ == '__main__':
    unittest.main()
