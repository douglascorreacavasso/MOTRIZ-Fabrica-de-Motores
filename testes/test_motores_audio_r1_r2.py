"""Regression tests for published MOTRIZ audio engines: synthetic signals only."""
import base64,json,pathlib,sys,unittest,hashlib
import numpy as np
R=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from motriz import contrato,provas
SLUGS=('comparador-audio','separador-faixas','clone-fala','preparar-referencia-vocal','comparar-temporizacao-fala')
def encode(x,sr=8000):
 x=np.asarray(x);q=np.rint(np.clip(x,-.99,.99)*32767).astype('<i2')
 return {'pcm16_b64':base64.b64encode(q.tobytes()).decode(),'sr':sr,'channels':x.shape[1] if x.ndim==2 else 1}
def decode_float(d):return np.frombuffer(base64.b64decode(d['data_b64']),dtype='<f4')
def call(slug,entry):
 d=R/'motores'/slug/'0.1.0';r=contrato.rodar(str(d),[{'entrada':entry,'parametros':{}}])
 assert len(r['resultados'])==1 and r['resultados'][0]['ok'],r
 return r['resultados'][0]['saida']
class AudioTests(unittest.TestCase):
 def test_all_contracts_reproduced(self):
  for slug in SLUGS:
   with self.subTest(slug=slug):
    d=R/'motores'/slug/'0.1.0';r=provas.rodar_provas(str(d))
    self.assertTrue(r['aprovado'],r)
 def test_ground_truth_separation(self):
  t=np.arange(8000)/8000;a=.2*np.sin(2*np.pi*400*t);b=.12*np.sin(2*np.pi*1700*t)
  for mode,z in [('canais',np.stack([a,b],1)),('mid_side',np.stack([a,b],1)),('bandas',a+b)]:
   with self.subTest(mode=mode):
    e=encode(z);r=call('separador-faixas',{'audio':e,'modo':mode,'corte_hz':1000,'autorizado':True})
    u,v=(decode_float(x) for x in r['pistas'].values());q=np.frombuffer(base64.b64decode(e['pcm16_b64']),dtype='<i2').astype(float).reshape(-1,e['channels'])/32768
    result=np.stack([u,v],1) if mode=='canais' else np.stack([u+v,u-v],1) if mode=='mid_side' else (u+v)[:,None]
    self.assertLess(np.max(np.abs(result-q)),1e-7)
    self.assertFalse(r['separacao_semantica'])
 def test_independent_comparison_negative(self):
  t=np.arange(8000)/8000;a=encode(.2*np.sin(2*np.pi*142*t));b=encode(.2*np.sin(2*np.pi*315*t))
  for other,asr,txt in [(b,True,'controle'),(a,False,'controle'),(encode(np.zeros(len(t))),True,''),(a,True,'divergente')]:
   # identical PCM may be returned as identical without certifying identity.
   r=call('comparador-audio',{'referencia':a,'candidato':other,'texto_esperado':'controle','texto_asr':txt,'asr_independente_declarado':asr,'autorizado':True})
   self.assertFalse(r['identidade_certificada']);self.assertFalse(r['fidelidade_certificada'])
   if other!=a:self.assertEqual(r['status'],'reprovado_ou_insuficiente')
   if not asr:self.assertIn('asr_independente_ausente',r['motivos'])
 def test_clone_cannot_claim_inference(self):
  for m in ('xtts','qwen3_tts','voxcpm2'):
   r=call('clone-fala',{'operacao':'preparar','autorizado':True,'fala_original':True,'dados':{'motor':m,'referencias_sha256':['a'*64],'frases':['Frase de teste.'],'personagem':'Bimo'}})
   self.assertEqual(r['status'],'preparado_nao_executado');self.assertFalse(r['executado']);self.assertFalse(r['identity_certificada'] if 'identity_certificada' in r else r['identidade_certificada'])
if __name__=='__main__':unittest.main()
