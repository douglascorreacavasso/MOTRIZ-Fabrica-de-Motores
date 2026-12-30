import json,hashlib,pathlib,unittest
import cv2,numpy as np
from motriz import contrato as C,provas as P
ROOT=pathlib.Path(__file__).resolve().parents[1]
def motor(slug):return ROOT/'motores'/slug/'0.1.0'
def run(p,ds):
 r=C.rodar(str(p),[{'entrada':{'dados':z},'parametros':{}} for z in ds],limite_s=40)
 assert all(v['ok'] for v in r['resultados']),r
 return [v['saida'] for v in r['resultados']]
class Semantica(unittest.TestCase):
 def test_catalogo(self):
  j=json.loads((ROOT/'qa/catalogo-semantica-20261230.json').read_text(encoding='utf8'))
  for m in j['candidatos']:
   self.assertIn('nao-ativar',m['estado']);p=motor(m['slug'])
   for k,v in m['arquivos'].items():self.assertEqual(hashlib.sha256((p/k).read_bytes()).hexdigest(),v)
   self.assertTrue(P.rodar_provas(str(p))['aprovado'])
 def test_triagem(self):
  p=motor('triagem-necessidade-raster');a=np.full((192,192,3),20,np.uint8);b=a.copy()
  for x in range(12,170,40):cv2.rectangle(b,(x,18),(x+24,172),(160,150,130),-1)
  b=cv2.GaussianBlur(cv2.resize(cv2.resize(b,(48,48)),(192,192),interpolation=cv2.INTER_CUBIC),(0,0),2)
  c=a.copy();cv2.circle(c,(96,96),8,(255,255,255),-1);c=cv2.GaussianBlur(c,(0,0),3)
  sha=hashlib.sha256(np.ascontiguousarray(b[:,:,::-1]).tobytes()).hexdigest()
  trials=[dict(motor='fixture1',roi_sha256=sha,composicao_preservada=True,melhoria_visual=False),dict(motor='fixture2',roi_sha256=sha,composicao_preservada=False,melhoria_visual=False)]
  ds=[dict(grade=z.tolist(),nominal_px=3840,intencao='nitidez_estrutura',ensaios=trials) for z in (a,b,c)]
  rs=run(p,ds+[{**ds[1],'acao':'corrigir'},{**ds[1],'objeto_confirmado':'neon'}])
  for r in rs[:3]:self.assertEqual(r['resultado']['pixels_alterados'],0);self.assertFalse(r['resultado']['aplicar_automaticamente']);self.assertIsNone(r['resultado']['atribuicao_semantica']);self.assertNotIn('grade',r['resultado'])
  self.assertEqual(rs[0]['resultado']['decisao'],'abster');self.assertEqual(rs[2]['resultado']['decisao'],'abster')
  self.assertTrue(all(x['mesma_roi_e_resultado_avaliado'] for x in rs[1]['resultado']['ensaios']))
  self.assertFalse(any(x['mesma_roi_e_resultado_avaliado'] for x in rs[2]['resultado']['ensaios']))
  self.assertTrue(all('erro' in s for s in rs[3:]))
 def test_interpretacao(self):
  p=motor('interpretacao-semantica-raster');a=np.full((128,128,3),20,np.uint8);b=a.copy();cv2.circle(b,(64,64),4,(240,240,255),-1)
  c=a.copy();cv2.line(c,(18,24),(108,108),(70,170,250),6)
  ra,rb,rc=run(p,[{'grade':z.tolist()} for z in (a,b,c)])
  self.assertEqual(ra['resultado']['objetos_observados'],[])
  self.assertIsNone(rb['resultado']['objetos_observados'][0]['hipotese_preferida'])
  r=rc['resultado'];self.assertTrue(r['objetos_observados']);self.assertFalse(r['reconstrucao_autorizada'])
  self.assertTrue(all(x['classe_confirmada'] is None for x in r['objetos_observados']))
  conf=dict(id=r['objetos_observados'][0]['id'],roi_sha256=r['roi_sha256'],origem='usuario',descricao='fixture',classe='neon')
  d={'grade':c.tolist(),'acao':'confirmar','consentimento':True,'confirmacoes':[conf]}
  yes,no,wrong,model,render=run(p,[d,{**d,'consentimento':False},{**d,'confirmacoes':[{**conf,'roi_sha256':'x'}]},{**d,'confirmacoes':[{**conf,'origem':'modelo'}]},{**d,'acao':'renderizar'}])
  self.assertTrue(yes['resultado']['reconstrucao_autorizada']);self.assertEqual(yes['resultado']['renderizar_apenas_ids'],[conf['id']]);self.assertEqual(yes['resultado']['pixels_alterados'],0);self.assertNotIn('grade',yes['resultado'])
  self.assertTrue(all('erro' in s for s in (no,wrong,model,render)))
if __name__=='__main__':unittest.main()

