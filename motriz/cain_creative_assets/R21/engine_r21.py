"""R21 deterministic benign project engines: pure input/output arrays."""
import math,hashlib,json,itertools,collections,functools
ops={}
def motor(f):ops[f.__name__]=f;return f
def need(x,msg='precondition'):
 if not x:raise ValueError(msg)
def number(x):return type(x) in (int,float) and math.isfinite(x)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def h(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
@motor
def global_match(scores,threshold):
 """Maximum total assignment with at most one per row/column, optional abstain."""
 n=len(scores);m=len(scores[0]);need(0<n<=10 and 0<m<=10 and all(len(r)==m for r in scores));need(number(threshold))
 @functools.lru_cache(None)
 def dp(i,used):
  if i==n:return (0,())
  best=dp(i+1,used)
  for j,s in enumerate(scores[i]):
   need(number(s))
   if s>=threshold and not used>>j&1:
    v,p=dp(i+1,used|1<<j);z=(s+v,((i,j),)+p)
    if z[0]>best[0]:best=z
  return best
 v,p=dp(0,0);return {'pairs':[list(x) for x in p],'total':v,'unmatched':n-len(p)}
@motor
def group_leakage(groups,splits):
 need(len(groups)==len(splits) and len(groups)>0);d=collections.defaultdict(set)
 for g,s in zip(groups,splits):need(type(g)is str and s in ('train','val','test'));d[g].add(s)
 return {'leaks':sorted(k for k,v in d.items() if len(v)>1),'groups':len(d)}
@motor
def probability_calibration(probs,labels,bins):
 need(len(probs)==len(labels)>0 and type(bins)is int and 1<=bins<=20);a=[[] for _ in range(bins)]
 for p,y in zip(probs,labels):need(number(p) and 0<=p<=1 and type(y)is int and y in (0,1));a[min(bins-1,int(p*bins))].append((p,y))
 n=len(probs);brier=sum((p-y)**2 for p,y in zip(probs,labels))/n;ece=sum(abs(sum(p-y for p,y in v))/n for v in a)
 return {'brier':brier,'ece':ece,'counts':[len(v) for v in a]}
@motor
def loop_continuity(frames):
 need(len(frames)>=4 and len(frames[0])>0 and all(len(f)==len(frames[0]) for f in frames))
 def minus(a,b):return [x-y for x,y in zip(a,b)]
 return {'position_jump':math.dist(frames[0],frames[-1]),'velocity_jump':math.dist(minus(frames[1],frames[0]),minus(frames[-1],frames[-2]))}
@motor
def texture_seam(tile):
 need(len(tile)>=2 and len(tile[0])>=2 and all(len(r)==len(tile[0]) for r in tile));need(all(number(v) and 0<=v<=1 for r in tile for v in r))
 h1=sum(abs(r[0]-r[-1]) for r in tile)/len(tile);v1=sum(abs(a-b) for a,b in zip(tile[0],tile[-1]))/len(tile[0]);return {'horizontal_mae':h1,'vertical_mae':v1}
@motor
def mesh_edge_topology(vertex_count,faces):
 need(type(vertex_count)is int and 0<vertex_count<=4096);edges=collections.Counter();seen=set();used=set()
 for f in faces:
  need(len(f)==3 and len(set(f))==3 and all(type(i)is int and 0<=i<vertex_count for i in f));sf=tuple(sorted(f));need(sf not in seen,'duplicate face');seen.add(sf);used.update(f)
  for a,b in zip(f,f[1:]+f[:1]):edges[tuple(sorted((a,b)))]+=1
 return {'boundary_edges':sum(n==1 for n in edges.values()),'nonmanifold_edges':sum(n>2 for n in edges.values()),'euler_used':len(used)-len(edges)+len(faces),'unused_vertices':vertex_count-len(used)}
@motor
def lab_color_difference(a,b):
 need(len(a)==len(b)==3 and all(number(x) for x in a+b) and 0<=a[0]<=100 and 0<=b[0]<=100);return math.dist(a,b)
@motor
def highlight_shadow_clipping(pixels):
 need(pixels and all(len(v)==3 and all(type(x)is int and 0<=x<=255 for x in v) for v in pixels));n=len(pixels)
 return {'shadow_all':sum(max(v)==0 for v in pixels)/n,'highlight_all':sum(min(v)==255 for v in pixels)/n,'highlight_any':sum(max(v)==255 for v in pixels)/n}
@motor
def cohen_kappa(a,b):
 need(len(a)==len(b)>0 and all(type(v)is str for v in a+b));n=len(a);ca=collections.Counter(a);cb=collections.Counter(b);p=sum(x==y for x,y in zip(a,b))/n;e=sum(ca[k]*cb[k] for k in ca)/n**2;need(e<1,'undefined constant agreement');return {'agreement':p,'kappa':(p-e)/(1-e)}
@motor
def ocr_edit_breakdown(reference,hypothesis):
 need(type(reference)is str and type(hypothesis)is str and 0<len(reference)<=256 and len(hypothesis)<=256)
 # tuple total, substitutions, deletions, insertions; deterministic tie
 a=[(j,0,0,j) for j in range(len(hypothesis)+1)]
 def inc(x,k):q=list(x);q[0]+=1;q[k]+=1;return tuple(q)
 for i,x in enumerate(reference,1):
  b=[(i,0,i,0)]
  for j,y in enumerate(hypothesis,1):b.append(min(a[j-1] if x==y else inc(a[j-1],1),inc(a[j],2),inc(b[-1],3)))
  a=b
 e,s,d,i=a[-1];return {'cer':e/len(reference),'substitutions':s,'deletions':d,'insertions':i}
@motor
def reading_order_columns(boxes,gutter):
 need(number(gutter));left=[];right=[];cross=[]
 for k,b in enumerate(boxes):
  need(len(b)==4 and b[0]<b[2] and b[1]<b[3])
  (left if b[2]<=gutter else right if b[0]>=gutter else cross).append(k)
 # ambiguous full-width headings intentionally excluded rather than guess.
 key=lambda i:(boxes[i][1],boxes[i][0],i)
 return {'columns':[sorted(left,key=key),sorted(right,key=key)],'spanning_abstain':cross}
@motor
def evidence_chain_audit(entries):
 prev='0'*64
 for i,row in enumerate(entries):
  need(set(row)=={'payload','previous','digest'})
  if row['previous']!=prev or row['digest']!=h({'payload':row['payload'],'previous':prev}):return {'valid':False,'first_invalid':i}
  prev=row['digest']
 return {'valid':True,'first_invalid':None}
@motor
def workload_knapsack(costs,benefits,budget):
 need(len(costs)==len(benefits)>0 and len(costs)<=100 and type(budget)is int and 0<=budget<=4096)
 dp=[(0,()) for _ in range(budget+1)]
 for i,(w,v) in enumerate(zip(costs,benefits)):
  need(type(w)is int and w>0 and number(v) and v>=0)
  for j in range(budget,w-1,-1):
   old,ix=dp[j-w];new=(old+v,ix+(i,))
   if new[0]>dp[j][0]:dp[j]=new
 v,ix=dp[budget];return {'indices':list(ix),'benefit':v,'cost':sum(costs[i] for i in ix)}
@motor
def dependency_slot_schedule(tasks,slots):
 need(type(slots)is int and 1<=slots<=32 and len(tasks)<=100);finished={};active=[];clock=0;records=[]
 by={t['id']:t for t in tasks};need(len(by)==len(tasks))
 for t in tasks:need(type(t['duration'])is int and t['duration']>0 and all(d in by and d!=t['id'] for d in t['deps']))
 pending=set(by)
 while pending or active:
  ready=sorted(i for i in pending if all(d in finished for d in by[i]['deps']))
  for i in ready[:slots-len(active)]:
   end=clock+by[i]['duration'];active.append((end,i));records.append([i,clock,end]);pending.remove(i)
  need(active,'cycle');clock=min(e for e,i in active)
  for e,i in active:
   if e==clock:finished[i]=e
  active=[(e,i) for e,i in active if e>clock]
 return {'makespan':clock,'schedule':records}
@motor
def breakpoint_overflow_intervals(widths,required):
 need(len(widths)==len(required)>0 and all(number(x) and x>0 for x in widths) and all(number(x) and x>=0 for x in required) and all(a<b for a,b in zip(widths,widths[1:])));runs=[];start=None;peak=0
 for w,r in zip(widths,required):
  delta=r-w
  if delta>0:
   if start is None:start=w
   peak=max(peak,delta);last=w
  elif start is not None:runs.append([start,last]);start=None
 if start is not None:runs.append([start,last])
 return {'observed_intervals':runs,'max_overflow':peak}
@motor
def affine_timestamp_fit(source,target):
 need(len(source)==len(target)>=3 and all(number(x) for x in source+target));n=len(source);a=sum(source)/n;b=sum(target)/n;den=sum((x-a)**2 for x in source);need(den>0)
 scale=sum((x-a)*(y-b) for x,y in zip(source,target))/den;off=b-scale*a;res=[y-(scale*x+off) for x,y in zip(source,target)]
 return {'scale':scale,'offset':off,'max_residual':max(map(abs,res))}

