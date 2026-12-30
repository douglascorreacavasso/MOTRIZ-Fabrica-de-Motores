import hashlib,json,pathlib,unittest
from motriz import provas as P
ROOT=pathlib.Path(__file__).resolve().parents[1]
class CinemaFusionContracts(unittest.TestCase):
    def test_catalogues_and_native_executor(self):
        for manifest in ('catalogo-cinema-float32-20261230.json','catalogo-hat-experimental-20261230.json'):
            j=json.loads((ROOT/'qa'/manifest).read_text(encoding='utf8'))
            for q in j['candidatos']:
                p=ROOT/'motores'/q['slug']/q['versao']
                for name,sha in q['arquivos'].items():self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),sha)
                if q['slug']=='hat-real-sr-x4':
                    self.assertIn('REPROVADO',q['quality_gate']);self.assertEqual(q['estado'],'candidata-experimental-nao-ativar');continue
                prova=P.rodar_provas(str(p));self.assertTrue(prova['aprovado'],prova);self.assertEqual(len(prova['provas']),6)
if __name__=='__main__':unittest.main()
