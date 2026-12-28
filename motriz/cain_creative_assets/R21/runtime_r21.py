import math,json,hashlib
import engine_r21 as E
def sha(x):return hashlib.sha256(E.canonical(x).encode()).hexdigest()
def eval_ast(a,r):return (r>>a['i'])&1 if a['op']=='var' else a['v'] if a['op']=='const' else 1-(eval_ast(a['a'],r)&eval_ast(a['b'],r))
def bound(x,depth=0,count=None):
 if count is None:count=[0]
 count[0]+=1
 E.need(depth<=8 and count[0]<=20000)
 if isinstance(x,(list,dict)):
  E.need(len(x)<=4096)
  for v in (x.values() if isinstance(x,dict) else x):bound(v,depth+1,count)
 elif type(x)is str:E.need(len(x)<=4096)
 elif type(x) in (int,float):E.need(math.isfinite(x))
 elif type(x)is not bool and x is not None:raise ValueError('type')
def greedy_match(scores,threshold):
 E.need(len(scores)>0 and len(scores)<=10 and len(scores[0])>0 and len(scores[0])<=10 and all(len(s)==len(scores[0]) and all(E.number(x) for x in s) for s in scores) and E.number(threshold) and threshold>=0)
 used=set();pairs=[];v=0
 for i,r in enumerate(scores):
  ok=[(x,-j) for j,x in enumerate(r) if j not in used and x>=threshold and x>0]
  if ok:
   s,j=max(ok);j=-j;used.add(j);pairs.append([i,j]);v+=s
 return {'pairs':pairs,'total':v,'unmatched':len(scores)-len(pairs)}
def greedy_knapsack(costs,benefits,budget):
 E.need(len(costs)==len(benefits)>0 and len(costs)<=100 and type(budget)is int and 0<=budget<=4096 and all(type(c)is int and c>0 for c in costs) and all(E.number(v) and v>=0 for v in benefits))
 ix=[];spent=0
 for i in sorted(range(len(costs)),key=lambda i:(-benefits[i]/costs[i],i)):
  if spent+costs[i]<=budget and benefits[i]>0:ix.append(i);spent+=costs[i]
 return {'indices':sorted(ix),'benefit':sum(benefits[i] for i in ix),'cost':spent}
def execute(op,fields,gate,route,entrada,parametros):
 d=entrada.get('dados');value=None;method='abstain'
 try:
  E.need(isinstance(d,dict) and set(d)==set(fields),'fields');bound(d)
  E.need(eval_ast(gate,int(entrada.get('autorizado') is True)|2|4*int(entrada.get('contexto') is True)),'CAIN gate')
  if route and op=='global_match':
   s=d['scores'];t=d['threshold'];baseline=greedy_match(**d)
   tops=[j for row in s for j in [max(range(len(row)),key=lambda k:row[k])] if row[j]>=t and row[j]>0];compete=len(set(tops))!=len(tops);exact=bool(eval_ast(route,1|int(compete)*2))
   method='optimal_assignment' if exact else 'greedy_noncompeting';value=E.ops[op](**d) if exact else baseline
  elif route and op=='workload_knapsack':
   baseline=greedy_knapsack(**d);hetero=len(set(d['costs']))>1;exact=bool(eval_ast(route,1|int(hetero)*2));method='dynamic_programming' if exact else 'greedy_equal_cost';value=E.ops[op](**d) if exact else baseline
  else:method='primitive';value=E.ops[op](**d)
  bound(value);status='ok';reason=None
 except Exception as e:status='rejected';reason=type(e).__name__+': '+str(e)[:120];value=None
 r={'operation':op,'status':status,'value':value,'method':method,'reason':reason,'input_sha256':sha(d)};r['receipt_sha256']=sha(r);return r
