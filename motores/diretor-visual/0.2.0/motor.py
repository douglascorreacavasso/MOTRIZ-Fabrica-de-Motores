"""Director Visual R2, CAIN-verified portfolio search + independent style scoring.
Preserves R1 and compares existing three routes against three new ones.
The scorer's style metrics are hypotheses, not aesthetic truth.
"""
from __future__ import annotations
import json,math,hashlib,importlib.util,pathlib
import core_r1 as core
ROOT=pathlib.Path(__file__).resolve().parent
MODES={'harmonia-analoga':'analogo','harmonia-complementar':'complementar','harmonia-triadica':'triadico','harmonia-monocromatica':'monocromatico','harmonia-complementar_dividido':'complementar_dividido','harmonia-tetradica':'tetradico'}
PROFILES={'neon_futuro':'escuro','luxo_real':'escuro','natureza':'auto','pastel':'claro','retro':'auto','glitch':'escuro','livre':'auto'}
def clone(x):return json.loads(json.dumps(x,allow_nan=False))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def plugin(slug):
 pins=json.loads((ROOT/'EXTENSOES.json').read_text('utf8'));entry=pins[slug];p=(ROOT/'especialistas'/slug/'motor.py').resolve()
 if not p.is_relative_to(ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('integridade do especialista '+slug)
 sp=importlib.util.spec_from_file_location('visual_ext_'+slug,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def result(r):
 if not isinstance(r,dict) or 'erro' in r or not isinstance(r.get('resultado'),dict):raise ValueError(str(r.get('erro','resultado inválido') if isinstance(r,dict) else 'resultado inválido')[:200])
 return r['resultado']
def build_candidates(brief,d,indices,repair=None):
 out={}
 for v in indices:
  plan,path=core._load_plan(brief,v); mode=next((MODES[x] for x in path if x in MODES),None)
  if not mode:raise ValueError('CAIN rota sem harmonia')
  x=clone(d['dados_por_motor']['harmonia']);x['modo']=mode
  if repair=='reparo-automatico':x.pop('texto',None)
  if repair=='reparo-texto-escuro':x['texto']='#000000'
  if repair=='reparo-texto-claro':x['texto']='#FFFFFF'
  h=result(core._motor('harmonia').executar({'dados':x},{}))
  a=next((k for k in h.get('variantes',[]) if k.get('modo')==mode),None)
  if not a:raise ValueError('especialista não produziu a harmonia solicitada')
  p=a['papeis'];cid=('r-'+repair+'-' if repair else '')+'v'+str(v);out[cid]={'id':cid,'cores':a['cores'],'fundo':p['fundo'],'texto':p['texto'],'variante':v,'modo':mode,'reparo':repair}
 return out
def score(style,candidates,need,threshold):
 d={'estilo':style,'candidatos':[{k:c[k] for k in ('id','cores','fundo','texto')} for c in candidates.values()],'exigir_texto':need,'min_contraste':threshold}
 return result(plugin('direcao-estilo-criativo').executar({'dados':d},{}))
def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados deve ser objeto')
  d=clone(entrada['dados']);brief=d.get('brief','interface');style=d.get('estilo','livre')
  if brief not in core.REQ or style not in PROFILES:raise ValueError('brief ou estilo inválido')
  ops=d.get('dados_por_motor')
  if not isinstance(ops,dict) or not isinstance(ops.get('harmonia'),dict):raise ValueError('forneça dados_por_motor.harmonia')
  if len(json.dumps(d))>900000:raise ValueError('limite de dados')
  h=ops['harmonia'];h.setdefault('estilo',PROFILES[style])
  need=d.get('exigir_texto',brief=='interface');threshold=d.get('min_contraste',4.5);goal=d.get('meta_score',0.90);explore=d.get('explorar','comparar_todas')
  if type(need) is not bool or type(threshold) not in (float,int) or not 1<=threshold<=21 or type(goal) not in (float,int) or not 0<=goal<=1 or explore not in ('comparar_todas','se_insuficiente'):raise ValueError('condições de exploração inválidas')
  base=build_candidates(brief,d,range(3));normal=score(style,base,need,threshold)
  expanded=explore=='comparar_todas' or normal.get('score_escolhido') is None or normal['score_escolhido']<goal
  allc=dict(base)
  if expanded:allc.update(build_candidates(brief,d,range(3,6)))
  best=score(style,allc,need,threshold)
  baseline=normal.get('score_escolhido');bestscore=best.get('score_escolhido')
  gain=round(bestscore-baseline,6) if baseline is not None and bestscore is not None else None
  repair_attempted=False
  permission=d.get('permitir_reparo_texto',False); locked=d.get('texto_bloqueado',False)
  if type(permission) is not bool or type(locked) is not bool:raise ValueError('permissões de reparo inválidas')
  identity=d.get('extensoes',{}).get('identidade',{}) if isinstance(d.get('extensoes',{}),dict) else {}
  identity_profile=identity.get('profile',{}) if isinstance(identity,dict) else {}
  locks=identity_profile.get('locked_tokens',[]) if isinstance(identity_profile,dict) else []
  if any(isinstance(k,str) and k.lower() in ('palette.ink','palette.text','palette.texto','palette.foreground') for k in locks):locked=True
  if best.get('id_escolhido') is None and need and permission and not locked:
   modes=json.loads((ROOT/'REPARO-CAIN.json').read_text('utf8'))['modes']
   repaired={}
   for m in modes:repaired.update(build_candidates(brief,d,range(6),m))
   best=score(style,repaired,need,threshold);allc.update(repaired);repair_attempted=True;bestscore=best.get('score_escolhido')
  # Do not promote novelty without measured improvement; preserve the earlier route on a tie.
  winning=best.get('id_escolhido')
  if baseline is not None and bestscore is not None and gain<=.005:winning=normal.get('id_escolhido')
  rows={x['id']:x for x in best.get('ranking',[])}
  if winning is None:
   return {'resultado':{'schema':'motriz-diretor-visual-r2/v1','estado':'abstencao','estilo':style,'baseline':normal,'exploracao':best,'reparo_tentado':repair_attempted,'texto_bloqueado':locked,'novo_motor_ativo':False,'arte_final_certificada':False,'dispatch_real':False},'etapas':['planejar','avaliar','abster']}
  # A real downstream failure restricts export. Try other approved style candidates, up to three.
  order=[winning]+[x['id'] for x in best.get('ranking',[]) if x['id']!=winning]
  attempts=[];chosen=None;pipeline=None
  for cid in order[:3]:
   inp=clone(d);inp['variante']=allc[cid]['variante'];inp['forcar_variante_gerada']=True
   inp.pop('extensoes',None)
   rep=allc[cid].get('reparo');h2=inp['dados_por_motor']['harmonia']
   if rep=='reparo-automatico':h2.pop('texto',None)
   if rep=='reparo-texto-escuro':h2['texto']='#000000'
   if rep=='reparo-texto-claro':h2['texto']='#FFFFFF'
   r=core.executar({'dados':inp},{});z=r.get('resultado',{})
   state=z.get('estado','erro')
   got=z.get('paleta_selecionada')
   ok=state in ('executado','executado_com_pendencias') and got==allc[cid]['cores']
   attempts.append({'id':cid,'variante':inp['variante'],'estado':state,'paleta_coerente':got==allc[cid]['cores'],'score':rows.get(cid,{}).get('score')})
   if ok:chosen=cid;pipeline=z;break
  ext={};ext_pending=[]
  extras=d.get('extensoes',{})
  if not isinstance(extras,dict) or any(k not in ('perspectiva','desenho','identidade') or not isinstance(v,dict) for k,v in extras.items()):raise ValueError('extensoes inválidas')
  # These are independent optional specialist outputs. Never imply identity was
  # checked against the winning artefact unless a comparison explicitly supplied.
  for role,slug in [('perspectiva','perspectiva-artistica'),('desenho','desenho-estruturado'),('identidade','identidade-visual')]:
   if role not in extras and not (role=='desenho' and d.get('usar_guias_perspectiva') is True and 'perspectiva' in ext):continue
   try:
    params=clone(extras.get(role,{}))
    if role=='desenho' and d.get('usar_guias_perspectiva') is True and 'perspectiva' in ext:
     w=params.setdefault('largura',640);h=params.setdefault('altura',400)
     if type(w) is not int or type(h) is not int or not 32<=w<=2048 or not 32<=h<=2048:raise ValueError('dimensões de guia inválidas')
     lines=params.setdefault('tracos',[])
     if not isinstance(lines,list) or len(lines)>100:raise ValueError('traços inválidos')
     for j,g in enumerate(ext['perspectiva'].get('guias',[])[:24]):
      q=g.get('segmento')
      if isinstance(q,list) and len(q)==2:lines.append({'id':'guia-projetiva-'+str(j),'tipo':'linha','pontos':[[round(1+p[0]*(w-2),5),round(1+p[1]*(h-2),5)] for p in q],'cor':'#6688AA','espessura':1,'opacidade':.55})
    ext[role]=result(plugin(slug).executar({'dados':params},{}))
   except (ValueError,KeyError,OSError) as e:ext_pending.append({'role':role,'motivo':str(e)[:160]})
  state='abstencao' if chosen is None else pipeline['estado']
  identity_block=bool(ext.get('identidade',{}).get('abstain') is True)
  if identity_block and pipeline is not None:
   state='abstencao_identidade';pipeline['resultados']['exportacao']={'status':'bloqueado_por_identidade','dispatch_real':False};pipeline['status_receptores']={}
  if ext_pending and state=='executado':state='executado_com_pendencias'
  return {'resultado':{'schema':'motriz-diretor-visual-r2/v1','estado':state,'brief':brief,'estilo':style,'baseline':normal,'exploracao':best,'familias_avaliadas':6 if expanded else 3,'novas_familias_avaliadas':3 if expanded else 0,'candidatos_avaliados_total':len(allc),'reparo_tentado':repair_attempted,'reparo_selecionado':allc[chosen].get('reparo') if chosen else None,'texto_bloqueado':locked,'ganho_objetivo_melhor_candidato':gain,'selecionado':chosen,'familia_selecionada':allc[chosen]['modo'] if chosen else None,'score_selecionado':rows.get(chosen,{}).get('score') if chosen else None,'tentativas':attempts,'pipeline':pipeline,'extensoes':ext,'extensoes_pendentes':ext_pending,'exportacao_bloqueada_por_identidade':identity_block,'human_feedback_required_for_aesthetic':True,'novo_motor_ativo':False,'arte_final_certificada':False,'dispatch_real':False},'etapas':['ler_brief','avaliar_tres_rotas_R1','explorar_rotas_CAIN_R2' if expanded else 'preservar_fluxo_existente','rankear_por_perfil','validar_pipeline','especialidades_opcionais']}
 except (ValueError,TypeError,KeyError,OverflowError,AttributeError,OSError) as e:return {'erro':str(e)[:250]}

