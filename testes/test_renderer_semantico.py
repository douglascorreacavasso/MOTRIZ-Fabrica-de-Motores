import json,hashlib,pathlib,unittest,base64,sys,copy
import cv2,numpy as np
from motriz import contrato as C,provas as P
ROOT=pathlib.Path(__file__).resolve().parents[1]
R=ROOT/'motores/renderer-semantico-cena-v2/0.1.0';D=ROOT/'motores/diagnostico-emissao-discreta-raster/0.1.0'
sys.path.insert(0,str(R));from fixture_sintetica import fixture
def enc(a):return base64.b64encode(a.tobytes()).decode('ascii')
def run(p,ds,lim=60):
 r=C.rodar(str(p),[{'entrada':{'dados':z},'parametros':{}} for z in ds],limite_s=lim)
 assert all(v['ok'] for v in r['resultados']),r
 return [v['saida'] for v in r['resultados']]
class CenaSemantica(unittest.TestCase):
 def test_catalogo(self):
  j=json.loads((ROOT/'qa/catalogo-renderer-semantico-20261230.json').read_text(encoding='utf8'))
  for m in j['candidatos']:
   self.assertIn('nao-ativar',m['estado']);p=ROOT/'motores'/m['slug']/m['versao']
   for k,v in m['arquivos'].items():self.assertEqual(hashlib.sha256((p/k).read_bytes()).hexdigest(),v)
   self.assertTrue(P.rodar_provas(str(p))['aprovado'])
 def test_renderer(self):
  a,s=fixture();d=dict(acao='renderizar',cena=s,aceita_recriacao_semantica=True,rgb_base64=enc(a))
  res=run(R,[d])[0]['resultado'];q=np.frombuffer(base64.b64decode(res['rgb_base64']),np.uint8).reshape(a.shape);m=np.frombuffer(base64.b64decode(res['mascara_base64']),np.uint8).reshape(a.shape[:2]).astype(bool)
  self.assertEqual([len(x['peaks']) for x in res['info']['peak_evidence']],[2,2]);self.assertEqual(q.shape,a.shape);self.assertTrue(np.array_equal(q[~m],a[~m]));self.assertGreater(res['pixels_alterados'],0);self.assertFalse(res['fotorrealismo_certificado']);self.assertFalse(res['aplicar_automaticamente']);self.assertFalse(res['recuperacao_optica_comprovada'])
  bad=[{**d,'aceita_recriacao_semantica':False},{**d,'cena':{**s,'roi_sha256_rgb':'x'}},{**d,'rgb_base64':'bad'},{**d,'seed':True},{**d,'cena':{**s,'objects':s['objects'][:2]}},{**d,'cena':{**s,'source':{'semantic_materials':'inferido_modelo'}}},{**d,'cena':{**s,'schema_version':'x'}},{**d,'cena':{**s,'requires_explicit_opt_in':False}},{**d,'cena':{**s,'intersections':[]}},{**d,'cena':{**s,'wall':{'material':'invalido'}}},{**d,'acao':'aplicar'}]
  self.assertTrue(all('erro' in x for x in run(R,bad,90)))
 def test_emissao(self):
  a=np.full((160,160,3),15,np.uint8);b=a.copy();c=a.copy();e=a.copy()
  for x in (38,72,107,132):cv2.circle(b,(x,80),5,(20,130,250),-1)
  cv2.line(c,(15,80),(145,80),(20,130,250),5);cv2.circle(e,(70,80),5,(20,130,250),-1)
  def data(z):return {'acao':'analisar','altura':160,'largura':160,'a':[.08,.5],'b':[.92,.5],'radius':.035,'eixo_confirmado_usuario':True,'rgb_base64':enc(z),'roi_sha256_rgb':hashlib.sha256(z.tobytes()).hexdigest()}
  ra,rb,rc,re=run(D,[data(z) for z in (a,b,c,e)])
  self.assertEqual(ra['resultado']['status'],'abster');self.assertEqual(rb['resultado']['status'],'massas_emissivas_discretas_candidatas');self.assertEqual(len(rb['resultado']['picos']),4);self.assertEqual(rc['resultado']['status'],'emissao_continua_candidata');self.assertEqual(re['resultado']['status'],'massa_emissiva_isolada_candidata');self.assertEqual(len(re['resultado']['picos']),1)
  dc={**data(b),'acao':'comparar','mesma_roi_alinhada_confirmada':True,'recriado_base64':enc(b)}
  ok,n,sh,ax=run(D,[dc,{**dc,'mesma_roi_alinhada_confirmada':False},{**dc,'roi_sha256_rgb':'x'},{**dc,'eixo_confirmado_usuario':False}])
  self.assertTrue(ok['resultado']['gate']);self.assertEqual(ok['resultado']['pixels_alterados'],0);self.assertTrue(all('erro' in z for z in (n,sh,ax)))
if __name__=='__main__':unittest.main()

