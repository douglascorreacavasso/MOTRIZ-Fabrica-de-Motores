"""Semantic observation/evidence contract; never labels by brightness alone.
Hypotheses are ranked by visual support, NOT calibrated probabilities.
Only a user-confirmed class may authorize a renderer; no automatic image changes.
RGB8 input, normalized coordinates, deterministic CPU.
"""
import hashlib,cv2,numpy as np

CLASSES={'estrela','lampada','neon','laser','tubo_vidro_plasma','reflexo','indefinido'}
MATERIAL={'neon':'emissor_tubular','tubo_vidro_plasma':'vidro_dieletrico_plasma','laser':'feixe_emissivo','estrela':'emissor_distante','lampada':'emissor_luminaria','reflexo':'superficie_refletiva','indefinido':'desconhecido'}

def observar(rgb):
 if not isinstance(rgb,np.ndarray) or rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.dtype!=np.uint8 or min(rgb.shape[:2])<24 or rgb.shape[0]*rgb.shape[1]>500000:raise ValueError('ROI RGB8 24px a 500mil pixels')
 h,w=rgb.shape[:2];gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY);g=gray.astype(np.float32);threshold=max(105,min(190,float(np.percentile(g,97))),float(np.median(g)+30));n,lab,stats,_=cv2.connectedComponentsWithStats((g>=threshold).astype(np.uint8));items=[]
 edge=cv2.Canny(gray,40,100);hough=cv2.HoughLinesP(edge,1,np.pi/180,25,minLineLength=max(12,min(h,w)//8),maxLineGap=5);lines=[] if hough is None else hough.reshape(-1,4).tolist()
 for i in range(1,n):
  x,y,bw,bh,area=map(int,stats[i]);
  if area<4 or area>.20*h*w:continue
  yy,xx=np.where(lab[y:y+bh,x:x+bw]==i);P=np.c_[xx+x,yy+y].astype(float);O=P.mean(0);C=P-O
  cov=C.T@C/max(1,len(P));eig,vec=np.linalg.eigh(cov);u=vec[:,-1];v=np.array([-u[1],u[0]]);T=C@u;S=C@v;length=float(np.percentile(T,98)-np.percentile(T,2)+1);width=float(np.percentile(S,95)-np.percentile(S,5)+1);aspect=length/max(width,1)
  if area<5:continue
  pixels=rgb[P[:,1].astype(int),P[:,0].astype(int)].astype(float);col=np.median(pixels,0);contrast=float(np.median(g[P[:,1].astype(int),P[:,0].astype(int)])-np.median(g[max(0,y-4):min(h,y+bh+4),max(0,x-4):min(w,x+bw+4)]));
  # observable geometry: parallel or enclosing edges distinct from luminous core.
  parallel=[];intersections=0
  for x0,y0,x1,y1 in lines:
   q=np.array([x1-x0,y1-y0],float);L=np.linalg.norm(q);center=np.array([(x0+x1)/2,(y0+y1)/2])-O
   if L<length*.35 or abs(center@u)>length*.70:continue
   off=float(center@v)
   if abs(q@u/max(L,1e-6))>.94 and width*.60<abs(off)<max(width*4.,8):parallel.append(off)
   if abs(q@u/max(L,1e-6))<.4 and abs(off)<width*2 and abs(abs(center@u)-length/2)<max(width*3,10):intersections+=1
  paired=bool(any(z<0 for z in parallel) and any(z>0 for z in parallel));elongated=aspect>=3.5 and length>=max(14,min(h,w)*.06);compact=aspect<=1.7 and max(bw,bh)<min(h,w)*.12
  chroma=float((col.max()-col.min())/max(col.max(),1));evidence={'aspect':round(aspect,3),'length_px':round(length,3),'width_px':round(width,3),'relative_color_rgb':[float(z) for z in col],'chromaticity':round(chroma,3),'parallel_support':len(parallel),'paired_sides':paired,'near_perpendicular_terminations':intersections,'local_contrast':round(contrast,3),'compact':compact,'elongated':elongated}
  hypotheses=[]
  def add(c,s,r):hypotheses.append({'classe':c,'suporte_heuristico':s,'motivo':r})
  if elongated:
   add('neon',.60 if intersections else .45,'núcleo luminoso alongado; luminária, feixe ou tubo ainda plausíveis')
   add('laser',.5 if width<=3.2 else .32,'direção dominante; espessura e ótica não identificadas')
   add('tubo_vidro_plasma',.65 if paired else .36,'bordas paralelas adjacentes, hipótese de seção tubular' if paired else 'sem confirmação de superfície transparente')
   add('reflexo',.35,'brilho pode ser reflexo em outra superfície')
  elif compact:
   add('estrela',.4,'fonte compacta; estrela compete com lâmpada e reflexo')
   add('lampada',.4,'fonte compacta; sem suporte mecânico identificado')
   add('reflexo',.4,'fonte aparente compacta; origem desconhecida')
  else:add('indefinido',.55,'geometria luminosa sem classe identificável')
  endpoints=[O+u*np.percentile(T,k) for k in (2,98)];norm=lambda q:[float(np.clip(q[0]/max(w-1,1),0,1)),float(np.clip(q[1]/max(h-1,1),0,1))]
  items.append({'id':f'regiao_{i}','bbox_norm':[x/w,y/h,(x+bw)/w,(y+bh)/h],'eixo_norm':[norm(z) for z in endpoints],'evidencias':evidence,'hipoteses':sorted(hypotheses,key=lambda z:-z['suporte_heuristico']),'classe_confirmada':None,'origem_classe':None,'material_confirmado':None})
 # multiple isolated compact emitters in dark field are star-field evidence only.
 compact_count=sum(z['evidencias']['compact'] for z in items)
 if compact_count>=5 and np.median(gray)<48 and len(lines)<=2:
  for z in items:
   if z['evidencias']['compact']:
    for j in z['hipoteses']:
     if j['classe']=='estrela':j.update(suporte_heuristico=.65,motivo='campo escuro com várias fontes compactas isoladas; estrela é hipótese, não identificação')
    z['hipoteses'].sort(key=lambda q:-q['suporte_heuristico'])
 for z in items:
  ranks=z['hipoteses'];margin=ranks[0]['suporte_heuristico']-(ranks[1]['suporte_heuristico'] if len(ranks)>1 else 0.)
  z['hipotese_preferida']=ranks[0]['classe'] if len(ranks)>1 and margin>=.15 else None
  z['ambiguidade']=z['hipotese_preferida'] is None
 return {'schema':'MOTRIZ.observacao_semantica/1','roi_sha256':hashlib.sha256(np.ascontiguousarray(rgb).tobytes()).hexdigest(),'dimensoes':[w,h],'objetos_observados':items,'hipoteses_nao_calibradas':True,'reconstrucao_autorizada':False,'nota':'Não há classe confirmada por brilho, cor ou forma. Evidências servem para pedir validação; não inferem a realidade.'}

def confirmar(observacao,confirmacoes,consentimento=False):
 """Accept only explicit confirmation per observed object and ROI SHA. No rendering."""
 if not isinstance(observacao,dict) or observacao.get('schema')!='MOTRIZ.observacao_semantica/1':raise ValueError('observacao v1')
 if type(consentimento) is not bool or not consentimento:raise ValueError('reconstrucao exige confirmacao explicita')
 if not isinstance(confirmacoes,list) or not confirmacoes:raise ValueError('confirmacoes obrigatorias')
 import copy
 o=copy.deepcopy(observacao);items={z['id']:z for z in o['objetos_observados']};used=set()
 for c in confirmacoes:
  if not isinstance(c,dict) or c.get('roi_sha256')!=o['roi_sha256'] or c.get('origem')!='usuario' or not isinstance(c.get('descricao'),str) or not c['descricao'].strip():raise ValueError('hipotese precisa origem usuario, descricao e mesma ROI')
  k=c.get('id');label=c.get('classe');
  if k not in items or k in used or label not in CLASSES or label=='indefinido':raise ValueError('regiao/classe invalidas ou repetidas')
  item=items[k];item.update(classe_confirmada=label,origem_classe='usuario',material_sugerido=MATERIAL[label],material_confirmado=c.get('material_confirmado'),descricao_confirmada=c['descricao']);used.add(k)
 o['reconstrucao_autorizada']=True;o['renderizar_apenas_ids']=sorted(used);o['nao_recuperacao_optica']=True;return o
