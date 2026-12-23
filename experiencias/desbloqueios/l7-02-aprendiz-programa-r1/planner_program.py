"""Synthetic finite-state integration; no external actions, no supplied code, no production activation."""
import itertools,random,json,hashlib,sys,pathlib
import numpy as np
import p_ver,aprendiz_native,recipe_native_plan,recipe_native_verify,rules_pure,formula_pure,meta_pure

FACTS=('draft','blocked','reviewed','formatted','exported','pending','note')
ACTIONS=('review','format','export')
# Explicit oracle fixtures, distinct guard families. These are simulations only.
FAMILIES={
 'standard':{'review':({'draft'},{'blocked'},{'reviewed'},set()),'format':({'reviewed'},{'blocked'},{'formatted'},{'pending'}),'export':({'formatted'},{'blocked'},{'exported'},set())},
 'marked':{'review':({'draft','note'},{'blocked'},{'reviewed'},set()),'format':({'reviewed'},{'blocked'},{'formatted'},{'pending'}),'export':({'formatted','reviewed'},{'blocked'},{'exported'},set())},
 'pending':{'review':({'draft','pending'},{'blocked'},{'reviewed'},set()),'format':({'reviewed'},{'blocked'},{'formatted'},{'pending'}),'export':({'formatted'},{'blocked','pending'},{'exported'},set())},
}
SEEDS=(4701,4702,4703,4704,4705,4706)
def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(o):return hashlib.sha256(canonical(o)).hexdigest()
def boolstate(s):return {k:k in s for k in FACTS}
STATES=[frozenset(k for i,k in enumerate(FACTS) if mask>>i&1) for mask in range(2**len(FACTS))]
def oracle(f,a,s):
 req,neg,add,rem=FAMILIES[f][a]
 return (s-rem)|add if req<=s and not neg&s else None
def row(f,a,s,i):
 y=oracle(f,a,s);return {'id':i,'acao':a,'antes':boolstate(s),'sucesso':y is not None,'depois':boolstate(y if y is not None else s)}
def state(row,k='antes'):return frozenset(x for x,v in row[k].items() if v)
def fixture(f,seed,biased=False):
 tr=[];va=[];te=[];rng=random.Random(seed)
 for a in ACTIONS:
  yes=[s for s in STATES if oracle(f,a,s) is not None];no=[s for s in STATES if oracle(f,a,s) is None];rng.shuffle(yes);rng.shuffle(no)
  if biased and f=='standard' and a!='review':yes=[s for s in yes if 'note' in s]+[s for s in yes if 'note' not in s]
  n=min(12,len(yes)//2)
  chosen=set(yes[:n]+no[:30]);valid=set(yes[n:n+min(6,len(yes)-n-1)]+no[30:44]);hold=set(STATES)-chosen-valid
  assert not(chosen&valid or chosen&hold or valid&hold)
  for part,states in ((tr,chosen),(va,valid),(te,hold)):
   for s in sorted(states,key=lambda a:tuple(sorted(a))):part.append(row(f,a,s,f'{len(part)}-{a}-'+('t' if part is tr else 'v' if part is va else 'h')))
 return tr,va,te
def allowed(m,s):return set(m['requer'])<=s and not set(m['impede'])&s
def apply(m,s):return (s-set(m['remove']))|set(m['acrescenta'])
def train(tr,native):
 result={}
 for a in ACTIONS:
  base=native['modelos'].get(a); pos=[state(x) for x in tr if x['acao']==a and x['sucesso']];neg=[state(x) for x in tr if x['acao']==a and not x['sucesso']]
  if not base or not base['consistente'] or not pos or not neg:result[a]=[];continue
  # Native APRENDIZ gives candidate effects and common positive/negative literals.
  # Search only minimal conjunctions consistent with success AND failures; no holdout used.
  literals=[(f,True) for f in base['requer']]+[(f,False) for f in base['impede']]
  proposals=[]
  for k in range(min(4,len(literals))+1):
   for comb in itertools.combinations(literals,k):
    m={'nome':a,'requer':sorted(f for f,v in comb if v),'impede':sorted(f for f,v in comb if not v),'acrescenta':base['acrescenta'],'remove':base['remove']}
    if all(allowed(m,s) for s in pos) and all(not allowed(m,s) for s in neg):
     if all(apply(m,state(x))==state(x,'depois') for x in tr if x['acao']==a and x['sucesso']):proposals.append(m)
   if proposals:break
  result[a]=proposals
 return result
def score(rows,fn):
 c={'successes':0,'failures':0,'exact_success':0,'false_accept':0,'abstain_success':0,'abstain_failure':0}
 for r in rows:
  y=fn(r['acao'],state(r));ok=r['sucesso'];c['successes' if ok else 'failures']+=1
  if y is None:c['abstain_success' if ok else 'abstain_failure']+=1
  elif ok and y==state(r,'depois'):c['exact_success']+=1
  else:c['false_accept']+=1
 return c
def run_case(f,seed,biased):
 tr,va,te=fixture(f,seed,biased)
 # Native learner needs validation to produce receipt; independently re-evaluate the model.
 raw={'fatos':list(FACTS),'treino':tr,'validacao':va}
 native=p_ver.aprender_acoes(raw); independent=recipe_native_verify.aprender_acoes(raw)
 assert native['modelos']==independent['modelos'] and native['validacao']==independent['validacao']
 models=train(tr,native)
 frozen=digest({'train':tr,'models':models})
 def prior(a,s):
  m=native['modelos'].get(a)
  return apply(m,s) if m and m['consistente'] and allowed(m,s) else None
 def candidate(a,s):
  mm=models[a]
  if not mm or not all(allowed(m,s) for m in mm):return None
  yy=[apply(m,s) for m in mm]
  return yy[0] if all(y==yy[0] for y in yy) else None
 # Validation gate: no false accepts and >=1 exact success per action; ambiguity stops program generation.
 valid=score(va,candidate)
 passed=valid['false_accept']==0 and all(score([r for r in va if r['acao']==a],candidate)['exact_success']>=1 for a in ACTIONS) and all(len(models[a])==1 for a in ACTIONS)
 assert frozen==digest({'train':tr,'models':models})
 # Blind comparison after frozen proposal. We do not update the proposal based on test.
 b=score(te,prior);c=score(te,candidate)
 init=frozenset(['draft','note','pending'])
 goal={f:True for f in ('exported','reviewed','formatted')}
 plans={}
 for name,s in [('good',init),('blocked',init|{'blocked'})]:
  legacy=aprendiz_native.executar({'fatos':list(FACTS),'exemplos':[{'acao':r['acao'],'antes':list(state(r)),'deu_certo':r['sucesso'],'depois':list(state(r,'depois'))} for r in tr],'conferencia':[{'acao':r['acao'],'antes':list(state(r)),'deu_certo':r['sucesso'],'depois':list(state(r,'depois'))} for r in va],'atual':list(s),'objetivo':list(goal)})
  def replay(actions):
   t=s
   for a in actions:
    y=oracle(f,a,t)
    if y is None:return False
    t=y
   return all(k in t for k in goal)
  req={'fatos':list(FACTS),'atual':boolstate(s),'objetivo':goal,'acoes':[models[a][0] for a in ACTIONS] if passed else []}
  plan=recipe_native_plan.replanejar(req)
  p=plan.get('passos',[]);plans[name]={'legacy_state':legacy.get('estado'),'legacy_steps':legacy.get('passos',[]),'legacy_oracle_goal':replay(legacy.get('passos',[])),'candidate_state':plan['estado'],'candidate_steps':p,'candidate_oracle_goal':replay(p)}
 # Holdout result is a gate, not tuning.
 approve=passed and c['false_accept']==0 and c['exact_success']>0 and plans['good']['candidate_oracle_goal'] and not plans['blocked']['candidate_oracle_goal']
 if plans['blocked']['candidate_state']=='plano_encontrado':approve=False
 return {'family':f,'seed':seed,'biased':biased,'train_count':len(tr),'validation_count':len(va),'test_count':len(te),'frozen_sha256':frozen,'hypothesis_counts':{a:len(models[a]) for a in ACTIONS},'before':b,'after':c,'validation':valid,'approved':approve,'plans':plans,'models':{a:models[a][0] for a in ACTIONS if len(models[a])==1}}
def checks_for_program(case):
 if not case['approved']:return None
 m=case['models'];steps=case['plans']['good']['candidate_steps']
 nodes=[{'id':str(i)+'-'+a} for i,a in enumerate(['input']+steps+['result'])]
 edges=[{'source':a['id'],'target':b['id'],'type':'declared'} for a,b in zip(nodes,nodes[1:])]
 stat,_=rules_pure.grafo_validado(nodes,edges)
 if any(stat[k] for k in ('nos_invalidos','ids_ambiguos','arestas_invalidas')):return None
 seq=recipe_native_verify.conformidade({'variantes':[list(ACTIONS)],'observado':steps})
 if not seq['conforme']:return None
 # native Formula engine: verify deterministic fixture scoring formula, not symbol discovery.
 X=np.asarray([[0],[1],[2],[3],[4]],float);target=[2*x+1 for x in range(5)]
 scores=formula_pure.metrics(formula_pure.evaluate('2*x+1',['x'],X),target)
 if scores['acerto']!=1 or scores['invalidos']:return None
 terms=meta_pure.tokens('synthetic finite workflow geometry candidate review')
 return {'graph':stat,'recipe_conformity':seq['conforme'],'formula_scores':scores,'meta_terms':terms,'model_sha256':digest(m),'scope':'four factories pure graph, recipe planning/conformity, known arithmetic verification, lexical metadata only'}
def source_program(case):
 gate=checks_for_program(case)
 if not gate:return None
 m=case['models'];plan=case['plans']['good']['candidate_steps']
 assert tuple(m)==ACTIONS and all(k in FACTS for a in m.values() for f in ('requer','impede','acrescenta','remove') for k in a[f])
 assert all(s in ACTIONS for s in plan)
 # Fixed constant literal and fixed interpreter. No external instructions or user text enters code.
 config={'facts':list(FACTS),'actions':m,'plan':plan,'goal':['exported','reviewed','formatted']}
 code='''"""Synthetic worksheet candidate only. No filesystem/network operations."""\nimport json,sys\nCONFIG = '''+repr(config)+'''\ndef run(data):\n    u=set(CONFIG['facts'])\n    if type(data) is not dict or set(data)!=u or any(type(v) is not bool for v in data.values()):return {'state':'abstain-invalid'}\n    s={k for k,v in data.items() if v};done=[]\n    for name in CONFIG['plan']:\n        a=CONFIG['actions'][name]\n        if not set(a['requer'])<=s or set(a['impede'])&s:return {'state':'abstain-guard','steps':done}\n        s=(s-set(a['remove']))|set(a['acrescenta']);done.append(name)\n    if not set(CONFIG['goal'])<=s:return {'state':'abstain-goal','steps':done}\n    return {'state':'candidate-success','steps':done,'score':2*len(done)+1,'result':{k:k in s for k in sorted(u)}}\nif __name__=='__main__':\n    try:r=run(json.loads(sys.stdin.read(8192)))\n    except (ValueError,TypeError):r={'state':'abstain-invalid'}\n    print(json.dumps(r,sort_keys=True))\n'''
 return {'source':code,'source_sha256':hashlib.sha256(code.encode()).hexdigest(),'gate':gate,'homologated':False,'activated':False}
def benchmark():
 cases=[run_case(f,s,biased=(i%2==1)) for f in FAMILIES for i,s in enumerate(SEEDS)]
 return cases
if __name__=='__main__':
 cases=benchmark();print(json.dumps({'cases':len(cases),'approved':sum(c['approved'] for c in cases),'before':{k:sum(c['before'][k] for c in cases) for k in cases[0]['before']},'after':{k:sum(c['after'][k] for c in cases) for k in cases[0]['after']},'legacy_unsafe_blocked_plan':sum(c['plans']['blocked']['legacy_state']=='plano_encontrado' and not c['plans']['blocked']['legacy_oracle_goal'] for c in cases),'candidate_unsafe_blocked_plan':sum(c['plans']['blocked']['candidate_state']=='plano_encontrado' and not c['plans']['blocked']['candidate_oracle_goal'] for c in cases),'program':sum(source_program(c) is not None for c in cases)}))
