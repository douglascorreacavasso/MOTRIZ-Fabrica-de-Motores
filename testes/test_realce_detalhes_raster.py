import hashlib,json,unittest,pathlib
import cv2,numpy as np
from motriz import contrato as C,provas as P
ROOT=pathlib.Path(__file__).resolve().parents[1]
class RealceRaster(unittest.TestCase):
    def test_catalogo_e_provas(self):
        m=json.loads((ROOT/'qa/catalogo-realce-raster-20261230.json').read_text(encoding='utf8'))['candidatos'][0]
        folder=ROOT/'motores'/m['slug']/m['versao']
        for name,sha in m['arquivos'].items():self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),sha)
        self.assertEqual(m['estado'],'candidata-dependencia')
        proof=P.rodar_provas(str(folder));self.assertTrue(proof['aprovado'],proof);self.assertEqual(len(proof['provas']),6)
    def test_holdout_executor(self):
        folder=ROOT/'motores/realce-detalhes-raster/0.1.0';y,x=np.mgrid[:90,:128]
        clean=(45+70*(x>48)+100*np.exp(-((y-.2*x-25)/2.8)**2)).clip(0,255).astype(np.uint8);sharp=np.repeat(clean[...,None],3,2)
        original=cv2.GaussianBlur(sharp,(0,0),1.2);protected=np.zeros(original.shape[:2],bool);protected[:,10:20]=True
        data={'grade':original.tolist(),'intensidade':1.0,'proteger':protected.tolist()}
        lot=[{'entrada':{'dados':d},'parametros':{}} for d in (data,{**data,'intensidade':0},{**data,'proteger':[[True]]},{**data,'intensidade':2})]
        r=C.rodar(str(folder),lot);items=r['resultados'];self.assertTrue(all(q['ok'] for q in items),r)
        a,b,c,d=[q['saida'] for q in items];v=np.array(a['resultado']['grade'],np.uint8)
        self.assertEqual(v.shape,original.shape);self.assertTrue(np.array_equal(v[protected],original[protected]));self.assertGreater(cv2.PSNR(sharp,v),cv2.PSNR(sharp,original));self.assertFalse(a['resultado']['detalhe_optico_recuperado']);self.assertEqual(b['resultado']['grade'],data['grade']);self.assertIn('erro',c);self.assertIn('erro',d)
if __name__=='__main__':unittest.main()
