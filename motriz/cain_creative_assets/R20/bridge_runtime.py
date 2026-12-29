import json,hashlib,math
import engine
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def ev(a,r):return ((r>>a['i'])&1) if a['op']=='var' else a['v'] if a['op']=='const' else 1-(ev(a['a'],r)&ev(a['b'],r))
def bound(x,depth=0,ctr=None):
 if ctr is None:ctr=[0]
 ctr[0]+=1
 if depth>8 or ctr[0]>20000:raise ValueError('input envelope')
 if isinstance(x,list):
  if len(x)>4096:raise ValueError('array limit')
  for a in x:bound(a,depth+1,ctr)
 elif isinstance(x,dict):
  if len(x)>256:raise ValueError('map limit')
  for k,v in x.items():bound(k,depth+1,ctr);bound(v,depth+1,ctr)
 elif isinstance(x,str):
  if len(x)>4096:raise ValueError('string limit')
 elif type(x) in (int,float):
  if not math.isfinite(x):raise ValueError('nonfinite')
 elif x is not None and type(x)is not bool:raise ValueError('type')
def nums(x):
 if type(x) in (int,float):yield float(x)
 elif isinstance(x,(dict,list)):
  for a in (x.values() if isinstance(x,dict) else x):yield from nums(a)
def stable(op,d):
 if op=='mae_arrays':
  a,b=d['a'],d['b'];pairs=list(engine.same(a,b));m=max(abs(x-y) for x,y in pairs)
  return m*math.fsum(abs(x-y)/m for x,y in pairs)/len(a) if m and math.isfinite(m) and m<1e307 else (math.fsum(abs(x/m-y/m) for x,y in pairs)/len(a))*m if m and math.isfinite(m) else 0 if not m else (_ for _ in ()).throw(ValueError('difference overflow'))
 if op=='remove_mean':
  x=d['x'];m=math.fsum(v/len(x) for v in x);return [v-m for v in x]
 return engine.ops[op](**d)
def direct(op,d):
 if op=='amplitude_ratio_db':return 20*math.log10(d['a']/d['b'])
 if op=='power_ratio_db':return 10*math.log10(d['a']/d['b'])
 if op=='combine_uncorrelated_db':return 10*math.log10(sum(10**(v/10) for v in d['levels']))
 if op=='remove_mean':
  x=d['x'];m=sum(x)/len(x);return [v-m for v in x]
 if op=='cosine_similarity':
  a,b=d['a'],d['b'];pairs=list(engine.same(a,b));return sum(x*y for x,y in pairs)/math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
 if op=='matrix2_inverse':
  (a,b),(c,d)=d['matrix'];z=a*d-b*c;return [[d/z,-b/z],[-c/z,a/z]]
 if op=='numeric_softmax_stable':
  z=[math.exp(x) for x in d['logits']];return [x/sum(z) for x in z]
 if op=='mae_arrays':
  a,b=d['a'],d['b'];return sum(abs(x-y) for x,y in engine.same(a,b))/len(a)
 return engine.ops[op](**d)
def run(op,fields,gate,method,entrada,parametros):
 d=entrada.get('dados');auth=entrada.get('autorizado') is True;context=entrada.get('contexto') is True;value=None;kind='abstain'
 try:
  valid=isinstance(d,dict) and set(d)==set(fields);bound(d)
  if not valid:raise ValueError('fields')
  if not ev(gate,int(auth)|2|4*int(context)):raise ValueError('CAIN gate')
  if op in ('cue_overlap','game_spawn_spacing','fir_response_grid') and any(isinstance(v,list) and len(v)>256 for v in d.values()):raise ValueError('quadratic budget')
  if method:
   v=list(nums(d));ext=any(abs(x)>500 or 0<abs(x)<1e-100 for x in v);cancel=bool(v and max(v)>0>min(v) and abs(max(v)+min(v))<max(v)*1e-8)
   kind='stable' if ev(method,1|int(ext)*2|int(cancel)*4) else 'direct'
   value=(stable if kind=='stable' else direct)(op,d)
  else:kind='primitive';value=engine.ops[op](**d)
  bound(value);status='ok';reason=None
 except Exception as e:status='rejected';reason=type(e).__name__+': '+str(e)[:120];value=None
 result={'operation':op,'status':status,'value':value,'method':kind,'reason':reason}
 result['receipt_sha256']=sha(result);return result
