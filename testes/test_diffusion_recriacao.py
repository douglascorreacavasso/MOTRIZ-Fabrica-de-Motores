import pathlib,json,hashlib,unittest
from motriz import contrato as C
ROOT=pathlib.Path(__file__).resolve().parents[1]
class DiffusionRecriacao(unittest.TestCase):
 def test_catalogo_gates_sem_pesos(self):
  j=json.loads((ROOT/'qa/catalogo-diffusion-recriacao-20261230.json').read_text(encoding='utf8'));grade=[[[80,80,80] for x in range(32)] for y in range(32)]
  for rec in j['candidatos']:
   p=ROOT/'motores'/rec['slug']/rec['versao'];self.assertIn('nao-ativar',rec['estado']);self.assertIn('REPROVADO',rec['quality_gate']);self.assertFalse(any(f.suffix in ('.pth','.pt','.safetensors','.npy','.png','.jpg','.zip') for f in p.iterdir()))
   for name,sha in rec['arquivos'].items():self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),sha)
   if rec['slug']=='diffir-real-sr-x1-recriacao':
    q=json.loads((p/'prova-executor-cpu.json').read_text());self.assertEqual(len(q['executor_cpu_positive']),2);self.assertEqual(q['negative_gates_passed'],5)
    lot=[{'entrada':{'dados':{'grade':grade,'aceita_recriacao':False}},'parametros':{}},{'entrada':{'dados':{'grade':grade,'aceita_recriacao':True,'dispositivo':'cuda'}},'parametros':{}},{'entrada':{'dados':{'grade':[[[0,0,0]]],'aceita_recriacao':True}},'parametros':{}},{'entrada':{'dados':{'grade':grade,'aceita_recriacao':True,'seed':-1}},'parametros':{}}];rr=C.rodar(str(p),lot);self.assertEqual(len(rr['resultados']),4);self.assertTrue(all(x['ok'] and 'erro' in x['saida'] for x in rr['resultados']))
if __name__=='__main__':unittest.main()
