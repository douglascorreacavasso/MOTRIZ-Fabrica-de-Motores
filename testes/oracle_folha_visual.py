import math,re
def oracle(s,c):
 if 'erro' in s:return {'pass':False,'error':s['erro']}
 E=c['entrada']; L,n,q=E['largura'],E['tiras'],E['quadros']; a=c['parametros']['maciez']; ds=L/n
 maxcss=maxlen=maxposition=0.0; below=0.0
 for f,row in enumerate(s['quadros']):
  t=f/(q-1); expected=[(0.,0.)]; x=z=0.0
  for i in range(n):
   y=max(0.,min(1.,t*(1+a)-a*(i+.5)/n)); ang=math.pi*(3*y*y-2*y*y*y)
   x+=ds*math.cos(ang);z+=ds*math.sin(ang);expected.append((x,z))
  actual=row['curva']; assert len(actual)==n+1
  maxlen=max(maxlen,max(abs(math.dist(actual[i],actual[i+1])-ds)/ds for i in range(n)))
  maxposition=max(maxposition,max(math.dist(actual[i],expected[i]) for i in range(n+1)));below=min(below,min(p[1] for p in actual))
  ang=0.;xx=zz=0.;css=[(0.,0.)];disps=[]
  for i in range(n):
   m=re.fullmatch(r'(?:translateX\(([-+\d.eE]+)px\) )?rotateY\(([-+\d.eE]+)deg\)',s['tiras'][i]['keyframes'][f]['transform'])
   if not m: return {'pass':False,'error':'transform syntax'}
   if i:
    step=float(m[1]); xx+=step*math.cos(ang);zz+=step*math.sin(ang);css.append((xx,zz));disps.append(step)
   else: assert m[1] is None
   ang-=math.radians(float(m[2]))
  step=disps[-1] if disps else ds
  css.append((xx+step*math.cos(ang),zz+step*math.sin(ang)))
  maxcss=max(maxcss,max(math.dist(css[i],expected[i]) for i in range(n+1)))
  below=min(below,min(p[1] for p in css))
 endpoint=max(math.dist(s['quadros'][0]['curva'][-1],[L,0]),math.dist(s['quadros'][-1]['curva'][-1],[-L,0]))
 tol=1e-8*max(1,L)
 return {'pass':maxcss<=tol and maxlen<=1e-8 and maxposition<=tol and endpoint<=tol and below>=-tol,'max_css_px':maxcss,'max_relative_edge':maxlen,'max_curve_px':maxposition,'endpoint_px':endpoint,'lowest':below,'tolerance_px':tol}
