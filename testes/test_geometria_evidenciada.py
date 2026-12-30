import hashlib,json,pathlib,unittest,sys
import numpy as np,cv2
from motriz import provas as P,contrato as C
ROOT=pathlib.Path(__file__).resolve().parents[1]
class GeometriaCandidate(unittest.TestCase):
 def test_catalogo(self):
  q=json.loads((ROOT/'qa/catalogo-geometria-evidenciada-20261230.json').read_text(encoding='utf8'))['candidatos'][0];p=ROOT/'motores'/q['slug']/q['versao'];
  for name,sha in q['arquivos'].items():self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),sha)
  proof=P.rodar_provas(str(p));self.assertTrue(proof['aprovado'],proof);self.assertEqual(len(proof['provas']),6)
 def test_executor_geo(self):
  p=ROOT/'motores/geometria-evidenciada-raster/0.1.0';a=np.full((128,160,3),25,np.uint8);cv2.rectangle(a,(25,20),(135,100),(200,180,160),-1);b=cv2.GaussianBlur(a,(0,0),2.1);mask=np.zeros(b.shape[:2],bool);mask[:,20:29]=True;d={'grade':b.tolist(),'proteger':mask.tolist(),'max_linhas':80};lot=[{'entrada':{'dados':{**d,'acao':'diagnosticar'}},'parametros':{}},{'entrada':{'dados':{**d,'acao':'corrigir','aceita_correcao':True}},'parametros':{}},{'entrada':{'dados':{**d,'acao':'corrigir','aceita_correcao':True,'intensidade':0}},'parametros':{}}];r=C.rodar(str(p),lot);self.assertTrue(all(q['ok'] for q in r['resultados']),r);diag,corr,zero=[q['saida']['resultado'] for q in r['resultados']];self.assertEqual(diag['pixels_alterados'],0);self.assertGreater(diag['diagnostico']['linhas_com_necessidade'],0);out=np.array(corr['grade'],np.uint8);self.assertTrue(np.array_equal(out[mask],b[mask]));self.assertGreater(cv2.PSNR(a,out),cv2.PSNR(a,b));self.assertEqual(zero['grade'],d['grade']);self.assertFalse(np.array(zero['mapa_aplicado']).any())
 def test_analisadores_e_hat_l_manifestos(self):
  for manifest in ('catalogo-diagnostico-raster-20261230.json','catalogo-hat-l-psnr-20261230.json'):
   m=json.loads((ROOT/'qa'/manifest).read_text(encoding='utf8'))['candidatos'][0];p=ROOT/'motores'/m['slug']/m['versao']
   for name,sha in m['arquivos'].items():self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),sha)
   if m['slug']=='hat-l-psnr-sr-x4':self.assertIn('nao-ativar',m['estado']);continue
   prova=P.rodar_provas(str(p));self.assertTrue(prova['aprovado'],prova);self.assertEqual(len(prova['provas']),6)
if __name__=='__main__':unittest.main()
