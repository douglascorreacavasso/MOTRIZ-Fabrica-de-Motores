import math
import p_caixa,p_txt
def _validate(xs):
 if not isinstance(xs,list) or len(xs)>64: raise ValueError('lista deve conter ate 64 elementos')
 ids=set()
 for x in xs:
  if not isinstance(x,dict) or not isinstance(x.get('id'),str) or not x['id'] or x['id'] in ids:raise ValueError('id vazio ou duplicado')
  ids.add(x['id']);b=x.get('caixa')
  if not isinstance(b,list) or len(b)!=4 or not all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e9 for v in b) or b[2]<=b[0] or b[3]<=b[1]:raise ValueError('caixa invalida')
  if any(not isinstance(x.get(k,''),str) or len(x.get(k,''))>512 for k in ('texto','cor')):raise ValueError('texto/cor invalido')
def _hungarian(cost):
 # Rectangular square matrix with dummy rows/columns. Exact integer minimum.
 n=len(cost);u=[0]*(n+1);v=[0]*(n+1);p=[0]*(n+1);way=[0]*(n+1)
 for i in range(1,n+1):
  p[0]=i;j0=0;minv=[10**18]*(n+1);used=[False]*(n+1)
  while True:
   used[j0]=True;i0=p[j0];delta=10**18;j1=0
   for j in range(1,n+1):
    if not used[j]:
     cur=cost[i0-1][j-1]-u[i0]-v[j]
     if cur<minv[j]:minv[j]=cur;way[j]=j0
     if minv[j]<delta:delta=minv[j];j1=j
   for j in range(n+1):
    if used[j]:u[p[j]]+=delta;v[j]-=delta
    else:minv[j]-=delta
   j0=j1
   if p[j0]==0:break
  while True:
   j1=way[j0];p[j0]=p[j1];j0=j1
   if j0==0:break
 return {p[j]-1:j-1 for j in range(1,n+1)}
def _parear(a,b,threshold):
 n,m=len(a),len(b);N=n+m
 if not m:return {}
 # Each admissible edge has an objective bonus larger than total secondary-score variation.
 # Therefore count is maximized first; then similarity over geometry, text, and colour.
 cost=[[0]*N for _ in range(N)]
 for i,x in enumerate(a):
  for j,y in enumerate(b):
   overlap=p_caixa.iou(x['caixa'],y['caixa'])
   if overlap<threshold:cost[i][j]=10**9;continue
   tx,ty=p_txt.normalizar(x.get('texto','')),p_txt.normalizar(y.get('texto',''))
   t=1 if tx and tx==ty else p_txt.similaridade(tx,ty) if tx and ty else 0
   cx,cy=x.get('cor','').lower(),y.get('cor','').lower();c=int(bool(cx) and cx==cy)
   score=round(600*overlap+300*t+100*c)
   cost[i][j]=-(100000+score)
 out=_hungarian(cost)
 return {i:j for i,j in out.items() if i<n and j<m and cost[i][j]<0}
def calcular(e,p):
 a,b=e.get('original'),e.get('copia');_validate(a);_validate(b)
 if not a:raise ValueError('original precisa conter elementos')
 threshold=p.get('sobreposicao',.3);tol=p.get('tolerancia_px',2)
 if type(threshold) not in (int,float) or not .05<=threshold<=.95 or type(tol) not in (int,float) or not 0<=tol<=50:raise ValueError('parametros invalidos')
 ua=_parear(a,b,threshold);ub=set(ua.values());dif=[]
 for i,x in enumerate(a):
  if i not in ua:dif.append({'peca':x['id'],'erro':'faltou'});continue
  y=b[ua[i]];desv=max(abs(m-n) for m,n in zip(x['caixa'],y['caixa']))
  if desv>tol:dif.append({'peca':x['id'],'erro':'fora do lugar','px':desv})
  if p_txt.normalizar(x.get('texto',''))!=p_txt.normalizar(y.get('texto','')):dif.append({'peca':x['id'],'erro':'texto','semelhanca':round(p_txt.similaridade(x.get('texto',''),y.get('texto','')),3)})
  if x.get('cor','').lower()!=y.get('cor','').lower():dif.append({'peca':x['id'],'erro':'cor'})
 dif.extend({'peca':y['id'],'erro':'sobrou'} for j,y in enumerate(b) if j not in ub)
 return {'diferencas':dif,'total':len(dif),'igual':not dif}
def executar(entrada,parametros=None):
 if not isinstance(entrada,dict):return {'erro':'entrada precisa ser um objeto'}
 try:return calcular(entrada,parametros or {})
 except (ValueError,TypeError,KeyError,OverflowError) as x:return {'erro':str(x)}

