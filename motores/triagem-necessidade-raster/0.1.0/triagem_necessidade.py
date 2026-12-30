"""Motor de triagem de necessidade; sem edicao, GPU ou inferencia semantica.
Indicadores de confianca heuristica, nunca probabilidades calibradas.
Contrato: BGR uint8, uma mesma ROI nativa; ensaios A/B referentes a mesma ROI.
"""
from pathlib import Path
import importlib.util
import hashlib
import math
import cv2
import numpy as np

_BASE=Path(__file__).resolve().parents[2]/'diagnostico-raster-estrutural-4k'/'0.1.0'
def _load(name,path):
 spec=importlib.util.spec_from_file_location(name,path)
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 return mod
_EST=_load('diag_est',_BASE/'diagnostico_estrutural.py')
_RED=_load('diag_4k',_BASE/'diagnostico_4k.py')

def _luz(bgr):
 g=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
 # Contrast with local neighborhood; white shape or glow is observation, not object identity.
 if g.max()<100:return {'regioes_luminosas':0,'compactas':0,'alongadas':0,'saturacao_rel':0.,'fracao_area':0.}
 t=max(100,int(np.percentile(g,96)),int(g.mean()+2*g.std()))
 m=(g>=t).astype(np.uint8)
 n,labels,stats,cent=cv2.connectedComponentsWithStats(m,8)
 compact=long=other=total=0;areas=0
 for i in range(1,n):
  x,y,w,h,a=stats[i]
  if a<max(3,g.size*.00008) or a>.3*g.size:continue
  total+=1;areas+=int(a)
  ratio=max(w,h)/max(1,min(w,h))
  if ratio>=3 and max(w,h)>=g.shape[0]*.09:long+=1
  elif ratio<=1.7:compact+=1
  else:other+=1
 return {'regioes_luminosas':total,'compactas':compact,'alongadas':long,'indefinidas':other,'fracao_area':round(areas/g.size,5),'saturacao_rel':round(float(np.mean(np.max(bgr,axis=2)>=250)),5),'identidade_objeto':None}

def _ensaios(ensaios,sha):
 if not isinstance(ensaios,(list,tuple)):raise ValueError('ensaios lista')
 saida=[]
 for r in ensaios:
  # Unknown ROI or trial without explicit visual assessment is evidence only, not gate.
  if not isinstance(r,dict) or not isinstance(r.get('motor'),str):raise ValueError('motor obrigatorio')
  gate=r.get('composicao_preservada');v=r.get('melhoria_visual')
  verified=(r.get('roi_sha256')==sha and type(gate) is bool and (type(v) is bool or gate is False))
  saida.append({'motor':r['motor'],'mesma_roi_e_resultado_avaliado':verified,'composicao_preservada':gate if verified else None,'melhoria_visual':v if verified else None,'familia':r.get('familia','conservador'),'prova':r.get('prova'),'motivo':str(r.get('motivo',''))[:300]})
 return saida

def diagnosticar(bgr,nominal_px=None,ensaios=(),intencao='desconhecida',objeto_confirmado=None):
 if not isinstance(bgr,np.ndarray) or bgr.dtype!=np.uint8 or bgr.ndim!=3 or bgr.shape[2]!=3 or min(bgr.shape[:2])<24 or bgr.shape[0]*bgr.shape[1]>500000:raise ValueError('ROI BGR8 de 24 px a 500 mil pixels; dividir imagens sem redimensionar')
 if intencao not in ('desconhecida','preservar_desfoque','nitidez_estrutura'):raise ValueError('intencao invalida')
 if objeto_confirmado is not None and (not isinstance(objeto_confirmado,str) or not objeto_confirmado.strip()):raise ValueError('objeto_confirmado deve ser identificacao explicita do usuario')
 sha=hashlib.sha256(np.ascontiguousarray(bgr).tobytes()).hexdigest()
 n=nominal_px or max(bgr.shape[:2])
 s=_EST.diagnosticar_regiao(bgr,n);m=s['metricas'];d=s['decisao'];r=_RED.diagnosticar(bgr);l=_luz(bgr);f=_ensaios(ensaios,sha)
 width=m['largura_borda_px'];strong=m['linhas_longas']>=3 and (m['comprimento_linha_rel']>=.55 or m['cobertura_linhas_rel_borda']>=.23) and m['bordas_validas']>=8
 blur=width is not None and width>=3.2 and m['bordas_validas']>=8
 redundant=r['redundancia'] and n>=3840
 phase=max(x['min_ambos_eixos'] for x in m['periodicidade_interpolacao'])
 good={x['motor'] for x in f if x['mesma_roi_e_resultado_avaliado'] and x['composicao_preservada'] and x['melhoria_visual']}
 failed={x['motor'] for x in f if x['mesma_roi_e_resultado_avaliado'] and not (x['composicao_preservada'] and x['melhoria_visual']) and x['familia']=='conservador'}
 ev=[{'fonte':'estrutura','classe':d['classe'],'linhas':m['linhas_longas'],'comprimento_linha_rel':m['comprimento_linha_rel'],'cobertura_linhas_rel_borda':m['cobertura_linhas_rel_borda'],'bordas_validas':m['bordas_validas'],'largura_px':width,'cadencia_bilateral':phase}, {'fonte':'redundancia','nominal_4k':n>=3840,'fracao_equivalente_ensaio':r['fracao_ensaio'],'alerta':'tambem pode ser desfoque intencional'}, {'fonte':'luz','observacoes':l},{'fonte':'AB','aprovados':sorted(good),'reprovados_conservadores':sorted(failed),'reprovados_generativos':sorted({x['motor'] for x in f if x['mesma_roi_e_resultado_avaliado'] and x['familia']=='generativo' and not (x['composicao_preservada'] and x['melhoria_visual'])})}]
 # No global inference from visual brightness or filter failure alone.
 decision='abster';hyp='evidencia insuficiente de defeito';score=.45
 soft=(d['classe'] in ('preservar_desfoque_possivel','proteger_area_lisa'))
 if intencao=='preservar_desfoque' or soft:
  hyp='desfoque ou area lisa a preservar';score=.9 if intencao=='preservar_desfoque' else .75
 elif good:
  decision='restaurar';hyp='ha tratamento conservador aprovado visualmente para esta ROI';score=.85
 elif strong and blur:
  if redundant and (len(failed)>=2) and intencao=='nitidez_estrutura':
   decision='reconstrucao_semantica_candidata';hyp='geometria larga e redundante, ensaios conservadores insuficientes; consultar referencia e usuario';score=.75
  elif redundant and len(failed)>=2:
   hyp='geometria larga, redundante e ensaios insuficientes; intencao ainda desconhecida';score=.65
  else:
   decision='restaurar';hyp='testar deblur/geometria conservadora A/B, nao aplicar automaticamente';score=.68
 elif l['regioes_luminosas'] and (not strong or not blur):
  hyp='formas luminosas observadas; estrela, tubo, neon, reflexo ou desfoque nao identificados';score=.7
 elif d['classe']=='detalhe_existente_preservar':
  hyp='detalhe existente sem indicio forte de defeito';score=.8
 elif redundant:
  hyp='redundancia nominal sem indicio suficiente de estrutura perdida';score=.6
 return {'motor':'triagem_necessidade_v1','decisao':decision,'hipotese':hyp,'confianca_heuristica':score,'atribuicao_semantica':objeto_confirmado,'atribuicao_fonte':'usuario' if objeto_confirmado else None,'intencao_informada':intencao,'roi_sha256':sha,'evidencias':ev,'ensaios':f,'exige_confirmacao_usuario':decision=='reconstrucao_semantica_candidata','aplicar_automaticamente':False,'limites':'Sem modelo semantico ou referencia: nao recupera detalhes ocultos, nao identifica emissor, nao prova origem de upscale. Confianca nao calibrada.'}



