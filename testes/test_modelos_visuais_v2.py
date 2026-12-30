import unittest,pathlib,json,hashlib
from motriz import contrato as C
ROOT=pathlib.Path(__file__).resolve().parents[1]
class ModelosV2(unittest.TestCase):
 def test_catalogo_e_gates_sem_pesos(self):
  j=json.loads((ROOT/'qa/catalogo-modelos-visuais-v2-20261230.json').read_text(encoding='utf8'));self.assertEqual(len(j['candidatos']),4);self.assertEqual(len(j['pendentes']),3);grade=[[[80,80,80] for x in range(16)] for y in range(16)]
  for rec in j['candidatos']:
   p=ROOT/'motores'/rec['slug']/rec['versao'];self.assertIn('nao-ativar',rec['estado']);self.assertFalse(any(q.suffix in ('.pth','.pt','.safetensors','.npy') for q in p.iterdir()));
   for name,sha in rec['arquivos'].items():self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),sha)
   rep=json.loads((p/'prova-executor-cpu.json').read_text());self.assertTrue(rep['native_executor_positive']);self.assertTrue(rep['negative_gates_passed']);flags={'depth-anything-v2-small-relativo':'aceita_estimativa_relativa','scunet-real-psnr-experimental':'aceita_fidelidade_nao_homologada','nafnet-gopro-width32-experimental':'aceita_fidelidade_nao_homologada','ultrasharp-x4-privado-experimental':'aceita_estimativa_gan'};flag=flags[rec['slug']];lot=[{'entrada':{'dados':{'grade':grade,flag:False}},'parametros':{}},{'entrada':{'dados':{'grade':grade,flag:True,'device':'cuda'}},'parametros':{}},{'entrada':{'dados':{'grade':[[[0,0,0]]],flag:True}},'parametros':{}}];
   if rec['slug'].startswith('ultrasharp'):lot.append({'entrada':{'dados':{'grade':grade,flag:True,'aceita_uso_privado_nao_comercial_cc_by_nc_sa':False}},'parametros':{}})
   rr=C.rodar(str(p),lot);self.assertEqual(len(rr['resultados']),len(lot));self.assertTrue(all(q['ok'] and 'erro' in q['saida'] for q in rr['resultados']))
if __name__=='__main__':unittest.main()
