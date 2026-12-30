"""Wiener calibrado seletivo BGR linear; MOTRIZ recebe RGB e exige evidencia/opt-in.
Diagnóstico independente precede PSF medido; nenhuma recuperação óptica inferida.
"""
import math
import numpy as np,cv2
from wiener_calibrado import wiener_calibrado
from diagnostico_estrutural import diagnosticar_regiao

def _validar(a,proteger,alpha,sigma,K,intensidade):
 if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<24 or a.shape[0]*a.shape[1]>20_000_000:raise ValueError('RGB8 24x24 a 20 MP')
 if proteger is not None and (not isinstance(proteger,np.ndarray) or proteger.shape!=a.shape[:2] or proteger.dtype.kind!='b'):raise ValueError('mascara booleana da mesma dimensao')
 if alpha is not None and (not isinstance(alpha,np.ndarray) or alpha.shape!=a.shape[:2] or alpha.dtype!=np.uint8):raise ValueError('alpha uint8 da mesma dimensao')
 if any(type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi for v,lo,hi in ((sigma,.2,4),(K,.01,.25),(intensidade,0,1))):raise ValueError('sigma .2..4; K .01..25; intensidade 0..1')

def avaliar_rgb(a,sigma,K,evidencia,intensidade=.8,proteger=None,alpha=None,escala_nominal=None):
 _validar(a,proteger,alpha,sigma,K,intensidade);bgr=cv2.cvtColor(a,cv2.COLOR_RGB2BGR)
 # Real measured PSF is not authorized by an unauthenticated supplied diagnosis. Compute locally.
 diag=diagnosticar_regiao(bgr,escala_nominal)
 # Additional application policy: do not deblur ambiguous smooth shapes with an unverified measured PSF.
 if isinstance(evidencia,dict) and evidencia.get('tipo')=='psf_medido' and diag['decisao']['classe']=='desfoque_indeterminado' and intensidade>0:
  info={'motor':'wiener_calibrado','status':'abstido','motivo':'diagnostico_indeterminado_sem_estrutura_sustentada','classe_diagnostico':diag['decisao']['classe'],'pixels_alterados':0,'recuperacao_optica_comprovada':False}
  return a.copy(),info,diag,np.zeros(a.shape[:2],bool)
 out,info=wiener_calibrado(bgr,sigma,K,evidencia,intensidade,proteger,alpha,diag);q=cv2.cvtColor(out,cv2.COLOR_BGR2RGB);changed=np.any(a!=q,2)
 return q,info,diag,changed

def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados objeto obrigatorio')
  d=entrada['dados'];g=d.get('grade');acao=d.get('acao','diagnosticar');sigma=d.get('sigma');K=d.get('K');v=d.get('intensidade',.8);ev=d.get('evidencia')
  if acao not in ('diagnosticar','corrigir'):raise ValueError('acao diagnosticar ou corrigir')
  if acao=='corrigir' and d.get('aceita_wiener_calibrado') is not True:raise ValueError('correcao exige aceite explicito; evidencia PSF/ruido separada e obrigatoria')
  if not isinstance(g,list) or not 24<=len(g)<=256 or not isinstance(g[0],list) or not 24<=len(g[0])<=256:raise ValueError('grade RGB 24..256 por eixo')
  h,w=len(g),len(g[0]);
  if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError('grade RGB retangular 0..255')
  a=np.array(g,dtype=np.uint8);prot=d.get('proteger');alpha=d.get('alpha')
  if prot is not None:
   if not isinstance(prot,list) or len(prot)!=h or any(not isinstance(row,list) or len(row)!=w or any(type(q)!=bool for q in row) for row in prot):raise ValueError('proteger deve ser grade booleana equivalente')
   prot=np.array(prot,dtype=bool)
  if alpha is not None:
   if not isinstance(alpha,list) or len(alpha)!=h or any(not isinstance(row,list) or len(row)!=w or any(type(q)!=int or not 0<=q<=255 for q in row) for row in alpha):raise ValueError('alpha grade uint8 equivalente')
   alpha=np.array(alpha,dtype=np.uint8)
  cv2.setNumThreads(1);out,info,diag,mask=avaliar_rgb(a,sigma,K,ev,v,prot,alpha,d.get('escala_nominal'));r={'acao':acao,'largura':w,'altura':h,'diagnostico_independente':diag,'info':info,'pixels_alterados':0 if acao=='diagnosticar' else info['pixels_alterados'],'mapa_candidato':mask.tolist(),'autenticidade_calibracao_verificada':False,'recuperacao_optica_comprovada':False}
  if acao=='corrigir':r.update(grade=out.tolist(),mapa_aplicado=mask.tolist())
  return {'resultado':r,'etapas':['diagnostico_independente','evidencia_psf_ruido','medicao_ruido','wiener_linear_seletivo','auditoria_gamut_bordas','abstencao_ou_candidato']}
 except (ValueError,TypeError,OverflowError,RuntimeError,cv2.error,np.linalg.LinAlgError) as e:return {'erro':str(e)}
