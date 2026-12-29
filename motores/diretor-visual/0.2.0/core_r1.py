"""DIRETOR VISUAL R1 — coordinator for independently validated visual specialists.
Pure inputs and outputs. CAIN R24 routes are independently replayed outside this sandbox.
No model training, artwork replication, filesystem dispatch, or external actions.
"""
from __future__ import annotations
import json, hashlib, pathlib, importlib.util, math
ROOT=pathlib.Path(__file__).resolve().parent
NAMES={'harmonia':'harmonia-cromatica','composicao':'composicao-visual','luz':'luz-material-visual','textura':'texturas-procedurais','critica':'critica-visual','exportacao':'interoperabilidade-visual','ilustracao':'ilustracao-procedural'}
REQ={'interface':{'harmonia','composicao','critica','exportacao'},'ilustracao':{'harmonia','composicao','luz','ilustracao','critica','exportacao'},'textura':{'harmonia','luz','textura','critica','exportacao'},'fotografia':{'harmonia','luz','critica','exportacao'},'jogo':set(NAMES)}
def _read(name):
 p=ROOT/name
 return json.loads(p.read_text('utf8'))
def _digest(obj):
 return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def _role(name):
 return name.split('-',1)[0]
def _is_hex(s):
 return isinstance(s,str) and len(s)==7 and s[0]=='#' and all(c in '0123456789abcdefABCDEF' for c in s[1:])
def _palette_list(obj):
 if not isinstance(obj,dict):return []
 for k in ('cores','paleta','palette'):
  v=obj.get(k)
  if isinstance(v,list):
   p=[x if _is_hex(x) else (x.get('color') or x.get('cor')) if isinstance(x,dict) else None for x in v]
   p=[x for x in p if _is_hex(x)]
   if p:return list(dict.fromkeys(p))
 return []
def _motor(role):
 manifest=_read('SPECIALISTS.json')
 z=manifest[role]
 p=(ROOT/'especialistas'/NAMES[role]/'motor.py').resolve()
 if not p.is_relative_to(ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=z['sha256']:raise ValueError('integridade do especialista: '+role)
 spec=importlib.util.spec_from_file_location('visual_'+role,p)
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 return mod
def _clone(x):return json.loads(json.dumps(x,allow_nan=False))
def _load_plan(brief,index):
 plans=_read('PLANOS.json')
 choices=plans[brief]
 if type(index) is not int or not 0<=index<len(choices):raise ValueError('variante inválida')
 d=choices[index];path=d['path'];roles=[_role(x) for x in path]
 if len(roles)!=len(set(roles)) or set(roles)!=REQ[brief]:raise ValueError('rota incompatível com objetivo')
 if roles[-2:]!=['critica','exportacao']:raise ValueError('crítica e exportação devem fechar a rota')
 if 'textura' in roles and roles.index('harmonia')>roles.index('textura'):raise ValueError('textura sem harmonia')
 return d, path
def _candidate_from_harmony(h,c):
 colors=_palette_list(h)
 if not colors:return []
 # Construct generic, objectively checkable candidates using generated color variants
 # and author-supplied layout, not raster reconstruction.
 roles=h.get('papeis',{}) if isinstance(h,dict) else {}
 colorsets=[{'cores':colors,'papeis':roles}]
 for v in h.get('variantes',[]) if isinstance(h,dict) else []:
  cv=_palette_list(v)
  if cv and all(cv!=_palette_list(z) for z in colorsets):colorsets.append(v)
 raw=(c or {}).get('regioes',[])
 out=[]
 for ix,variant in enumerate(colorsets[:6]):
  colors=_palette_list(variant); rp=variant.get('papeis',{})
  bg=rp.get('fundo') if isinstance(rp,dict) else None
  if not _is_hex(bg):bg=colors[0]
  elems=[]
  for j,r in enumerate(raw[:80] if isinstance(raw,list) else []):
   if not isinstance(r,dict) or any(k not in r for k in ('x','y','w','h')):continue
   kind={'texto':'text','titulo':'heading','botao':'button_text','imagem':'image','decoracao':'decoration','fundo':'background','legenda':'caption'}.get(r.get('papel','decoracao'),r.get('papel','decoracao'))
   col=rp.get('texto') if kind in ('text','heading','label','button_text','caption') else colors[(j+1)%len(colors)]
   if not _is_hex(col):col=colors[(j+1)%len(colors)]
   elems.append({'id':str(r.get('id','r'+str(j)))[:64],'box':[r[k] for k in ('x','y','w','h')],'role':kind,'foreground':col,'background':bg,'allow_overlap':False})
  # No layout is provided for photo/texture: supply only a color candidate, not fictional boxes.
  out.append({'id':'harmonia-'+str(ix+1),'palette':colors,'background':bg,'elements':elems})
 return out
def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados deve ser objeto')
  d=_clone(entrada['dados']);brief=d.get('brief','interface')
  if brief not in REQ:raise ValueError('brief inválido')
  plan,path=_load_plan(brief,d.get('variante',0));ops=d.get('dados_por_motor',{})
  if not isinstance(ops,dict) or any(k not in NAMES or not isinstance(v,dict) for k,v in ops.items()):raise ValueError('dados_por_motor inválido')
  if len(json.dumps(d))>900000:raise ValueError('entrada excede limite')
  results={};statuses=[];warnings=[];receipts={};selected_palette=None;critique_input=None
  for action in path:
   role=_role(action);x=_clone(ops.get(role,{}));derived=[]
   if role=='harmonia':
    # The actual alternative chosen by CAIN drives the family (not a fixed random button).
    modes={'harmonia-analoga':'analogo','harmonia-complementar':'complementar','harmonia-triadica':'triadico','harmonia-monocromatica':'monocromatico','harmonia-complementar_dividido':'complementar_dividido','harmonia-tetradica':'tetradico'}
    if action in modes:x['modo']=modes[action]
   elif role=='textura' and 'harmonia' in results:
    h=results['harmonia']; vv=h.get('variantes',[]);palette=_palette_list(vv[0]) if vv else _palette_list(h)
    if palette and 'paleta' not in x:x['paleta']=palette;derived.append('harmonia.cores')
    if 'modo' not in x:x['modo']='pedra' if action.endswith('organica') else 'tecido'
   elif role=='ilustracao' and 'harmonia' in results:
    h=results['harmonia']; vv=h.get('variantes',[]); palette=_palette_list(vv[0]) if vv else _palette_list(h)
    if palette and 'paleta' not in x:x['paleta']=palette;derived.append('harmonia.variantes')
    if 'modo' not in x:x['modo']={'ilustracao-geometrica':'editorial','ilustracao-paisagem':'paisagem','ilustracao-luminosa':'noturna'}.get(action,'editorial')
   elif role=='critica':
    if 'candidates' not in x and 'harmonia' in results:
     h=results['harmonia']; artwork=results.get('ilustracao') or results.get('textura')
     if d.get('forcar_variante_gerada') and h.get('variantes') and not artwork:h=h['variantes'][0]
     if artwork and _palette_list(artwork):
      h={'cores':_palette_list(artwork),'papeis':{'fundo':_palette_list(artwork)[0]}}
     v=_candidate_from_harmony(h,ops.get('composicao',{}))
     if v:x['candidates']=v;derived.append('harmonia.variantes + composicao.regioes')
    critique_input=x.get('candidates',[])
    # Only non-text briefs may explicitly use non-text metric gates; no fictional text.
    if brief in ('textura','fotografia','ilustracao','jogo') and not any(e.get('role') in ('text','heading','label','button_text','caption') for z in critique_input if isinstance(z,dict) for e in z.get('elements',[]) if isinstance(e,dict)):
     ctx=x.setdefault('context',{});ctx.setdefault('contrast_required',False);ctx.setdefault('required_roles',[])
   elif role=='exportacao':
    fromcrit=results.get('critica',{})
    if 'critica' not in results or fromcrit.get('abstain') is True:
     statuses.append({'motor':role,'acao':action,'estado':'bloqueado','motivo':'crítica não concluída ou absteve'});break
    # Export only if an explicitly supplied source provenance exists or caller supplies it.
    if 'sourceSha256' not in x and _is_source(d.get('sourceSha256')):x['sourceSha256']=d['sourceSha256']
    if selected_palette and 'palette' not in x and 'perception' not in x and 'rgba' not in x:
     x['palette']=[{'color':c,'weight':1/len(selected_palette)} for c in selected_palette];derived.append('critica.selected.palette')
    elif selected_palette and 'palette' in x and [p.get('color') for p in x['palette']]!=selected_palette:
     statuses.append({'motor':role,'acao':action,'estado':'bloqueado','motivo':'paleta explícita diverge da alternativa selecionada'});break
   if not x:
    statuses.append({'motor':role,'acao':action,'estado':'entrada_pendente'});break
   out=_motor(role).executar({'dados':x},{})
   if not isinstance(out,dict) or out.get('erro') or not isinstance(out.get('resultado'),dict):
    statuses.append({'motor':role,'acao':action,'estado':'entrada_pendente_ou_invalida','motivo':str(out.get('erro','resultado inválido') if isinstance(out,dict) else 'resultado inválido')[:250]});break
   rr=out['resultado'];results[role]=rr
   if role=='critica' and isinstance(critique_input,list):
    selected=next((z for z in critique_input if isinstance(z,dict) and z.get('id')==rr.get('selected')),None)
    if selected:selected_palette=_palette_list(selected)
   if role=='textura' and 'luz' in results and isinstance(rr.get('grade'),list):
    post=_motor('luz').executar({'dados':{'grade':rr['grade']}},{})
    if isinstance(post,dict) and isinstance(post.get('resultado'),dict):rr['auditoria_luz_textura']=post['resultado'];derived.append('luz reavaliou grade procedural')
   receipts[role]={'input_sha256':_digest(x),'output_sha256':_digest(rr),'derived':derived}
   statuses.append({'motor':role,'acao':action,'estado':'executado','derivado':derived})
  done=set(results)==REQ[brief]
  export_result=results.get('exportacao',{})
  export_states={k:v.get('status') for k,v in export_result.get('recipes',{}).items()} if isinstance(export_result.get('recipes',{}),dict) else {}
  export_pending=any(s in ('faltam_dados','intermediario_nao_nativo') for s in export_states.values())
  if not done:warnings.append('Fluxo incompleto; nenhum resultado ausente foi inventado.')
  elif results.get('critica',{}).get('abstencao') is True:warnings.append('A crítica não autorizou conclusão estética.')
  warnings.append('Métricas e receitas objetivas não certificam excelência estética nem treinamento neural.')
  return {'resultado':{'schema':'motriz-diretor-visual/v1','brief':brief,'variante':d.get('variante',0),'plano':path,'planejamento':'CAIN R24: rota validada e pré-registrada','estado':('executado_com_pendencias' if export_pending else 'executado') if done else 'incompleto','resultados':results,'recibos':receipts,'faltantes':sorted(REQ[brief]-set(results)),'avisos':warnings,'status_receptores':export_states,'paleta_selecionada':selected_palette,'arte_final_certificada':False,'dispatch_real':False},'etapas':statuses}
 except (ValueError,TypeError,KeyError,OverflowError,AttributeError) as e:return {'erro':str(e)[:250]}
def _is_source(s):return isinstance(s,str) and len(s)==64 and all(c in '0123456789abcdef' for c in s)

