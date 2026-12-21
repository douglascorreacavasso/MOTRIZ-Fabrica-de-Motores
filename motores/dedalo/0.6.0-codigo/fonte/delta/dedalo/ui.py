import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import json, math, threading, queue, importlib.util
from .assembly_ui import AssemblyUI
from .topology_ui import TopologyUI
from .kinematics_ui import KinematicsUI
from .advanced_ui import AdvancedUI
from .topology import default as default_topology
from .assembly import Assembly
from .core import Genome, BOUNDS, evaluate, evolve, mjcf, TERRAINS
BG='#101820'; PANEL='#182630'; CARD='#20333e'; LINE='#304650'; GOLD='#e9b675'; CYAN='#58d9d7'; WHITE='#edf5f4'; MUTED='#a0b6bf'; GREEN='#9cdaaa'; RED='#e3a28e'
ROOT=Path(__file__).resolve().parents[1]
TABS=['Laboratório','Estrutura','Simulação','Evolução','Diversidade','Genealogia','Integrações','Exportação','Montagem','Física 3D','Topologia','Cinemática','Avançado']
FIELDS={'length':'Comprimento · m','width':'Largura · m','radius':'Raio da roda · m','mass':'Massa · kg','torque':'Torque / roda · Nm','speed':'Velocidade alvo · m/s','steer':'Ganho direcional'}
ENGINES=[('Núcleo DÉDALO','Dinâmica planar, evolução e exportação','Ativo'),('MuJoCo','Contato e dinâmica 3D','Adaptador ampliado; não homologado'),('Menagerie','Modelos robóticos de referência','Planejado'),('Revolve2','Corpos modulares e controladores','Planejado'),('Evolution Gym','Corpos flexíveis 2D','Planejado'),('RoboGrammar','Gramáticas estruturais','Planejado'),('pyribs / pymoo','Diversidade / otimização','Planejado'),('Chrono / SOFA','Terrenos / deformações','Planejado'),('Webots / Choreonoid','Simulação e edição robótica','Referência de interface'),('CadQuery / FreeCAD','Engenharia paramétrica','Planejado')]
class App(AssemblyUI,TopologyUI,KinematicsUI,AdvancedUI):
 def __init__(self,root):
  self.root=root; root.title('DÉDALO • Forja Evolutiva'); root.geometry('1360x850+0+0'); root.minsize(1280,830); root.configure(bg=BG)
  self.icon=tk.PhotoImage(file=str(ROOT/'assets'/'dedalo.png')).subsample(10,10); root.iconphoto(True,self.icon)
  self.selected=evaluate(Genome()); self.result=None; self.tab=0; self.busy=False; self.q=queue.Queue(); self.status=tk.StringVar(value='Pronto para avaliação local'); self.vars={k:tk.StringVar(value=str(v)) for k,v in self.selected['genome'].items()}; self.args={k:tk.StringVar(value=str(v)) for k,v in [('seed',42),('population',24),('generations',12)]}; self.angle=.64
  style=ttk.Style(); style.theme_use('clam'); style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=WHITE,rowheight=30,borderwidth=0,font=('DejaVu Sans',10)); style.configure('Treeview.Heading',background=CARD,foreground=CYAN,font=('DejaVu Sans',9,'bold'),relief='flat'); style.map('Treeview',background=[('selected','#38525a')]); style.configure('TEntry',fieldbackground=BG,foreground=WHITE,insertcolor=WHITE,bordercolor=LINE,padding=5)
  h=tk.Frame(root,bg=PANEL,height=80); h.pack(fill='x'); h.pack_propagate(False); tk.Label(h,image=self.icon,bg=PANEL).pack(side='left',padx=(22,12)); brand=tk.Frame(h,bg=PANEL); brand.pack(side='left'); self.label(brand,'D É D A L O',24,GOLD,bold=True); self.label(brand,'FORJA EVOLUTIVA  /  Engenharia robótica',10,MUTED); tk.Label(h,text='●  LOCAL     /     v0.6.0     /     EXPERIMENTAL',bg=PANEL,fg=GREEN,font=('DejaVu Sans',10,'bold')).pack(side='right',padx=25)
  bar=tk.Frame(root,bg=BG); bar.pack(fill='x',padx=18,pady=9); self.nav=[]
  for i,name in enumerate(TABS):
   short={'Laboratório':'Lab.','Diversidade':'Diversid.','Genealogia':'Genealog.','Integrações':'Integr.','Exportação':'Export.','Cinemática':'Cinemát.'}.get(name,name); b=self.button(bar,f'{i+1:02} {short}',lambda i=i:self.show(i)); b.configure(font=('DejaVu Sans',8,'bold'),padx=2,pady=8,width=1); b.grid(row=0,column=i,sticky='ew',padx=2);bar.columnconfigure(i,weight=1,uniform='nav'); self.nav.append(b)
  outer=tk.Frame(root,bg=BG); outer.pack(fill='both',expand=True,padx=20,pady=(0,12)); self.left=tk.Frame(outer,bg=PANEL,width=224); self.left.pack(side='left',fill='y',padx=(0,12)); self.left.pack_propagate(False); self.main=tk.Frame(outer,bg=BG); self.main.pack(side='left',fill='both',expand=True)
  self.label(self.left,'  ESPAÇO DE TRABALHO',10,GOLD,bold=True,pady=(15,10)); self.scene=tk.Frame(self.left,bg=PANEL);self.scene.pack(fill='x')
  tk.Frame(self.left,bg=LINE,height=1).pack(fill='x',padx=12,pady=16); self.label(self.left,'  MOTOR ATIVO',9,GOLD,bold=True); self.motor_label=self.label(self.left,'  ●  Planar aproximado',11,GREEN,pady=7); self.motor_note=self.label(self.left,'  Geometria axonométrica\n  Não é física 3D.',10,MUTED,pady=3); self.button(self.left,'Restaurar robô padrão',self.reset_active).pack(fill='x',padx=12,pady=15)
  foot=tk.Frame(root,bg=PANEL,height=36); foot.pack(fill='x',side='bottom',before=outer); foot.pack_propagate(False); tk.Label(foot,textvariable=self.status,bg=PANEL,fg=WHITE,font=('DejaVu Sans',10)).pack(side='left',padx=20); tk.Label(foot,text='SEM PUBLICAÇÃO  •  UNIDADES SI  •  SIMULAÇÃO REDUZIDA',bg=PANEL,fg=MUTED,font=('DejaVu Sans',9)).pack(side='right',padx=20)
  self.init_assembly(); self.topology=default_topology(); self.pose_values={}; self.show(0); self.root.after(80,self.poll)
 def label(self,p,t,size=11,color=WHITE,bold=False,pady=0):
  l=tk.Label(p,text=t,bg=p.cget('bg'),fg=color,font=('DejaVu Sans',size,'bold' if bold else 'normal'),justify='left',anchor='w'); l.pack(anchor='w',pady=pady); return l
 def button(self,p,t,fn,accent=False):
  return tk.Button(p,text=t,command=fn,bg=GOLD if accent else CARD,fg=BG if accent else WHITE,activebackground=CYAN,activeforeground=BG,relief='flat',bd=0,padx=10,pady=9,font=('DejaVu Sans',10,'bold'),cursor='hand2')
 def panel(self,p,title,side='top',expand=False,width=None):
  f=tk.Frame(p,bg=PANEL,padx=15,pady=12,**({'width':width} if width else {})); f.pack(side=side,fill='both' if expand else 'x' if side=='top' else 'y',expand=expand,padx=0,pady=(0,10));
  if width:f.pack_propagate(False)
  self.label(f,title,10,GOLD,True,pady=(0,10)); return f
 def row(self,p):
  f=tk.Frame(p,bg=BG); f.pack(fill='both',expand=True); return f
 def metrics(self,p,items):
  f=tk.Frame(p,bg=BG); f.pack(fill='x',pady=(0,10));
  for k,v,u in items:
   a=tk.Frame(f,bg=PANEL,padx=14,pady=11); a.pack(side='left',fill='x',expand=True,padx=(0,5)); self.label(a,k,9,MUTED); self.label(a,v,23,CYAN,True,pady=3); self.label(a,u,9,MUTED)
 def entry(self,p,name,var):
  f=tk.Frame(p,bg=PANEL); f.pack(fill='x',pady=4); self.label(f,name,10,MUTED); ttk.Entry(f,textvariable=var,width=22).pack(fill='x',pady=3)
 def table(self,p,cols,rows,height=10):
  f=tk.Frame(p,bg=PANEL); f.pack(fill='both',expand=True); ids=[str(i) for i in range(len(cols))]; t=ttk.Treeview(f,columns=ids,show='headings',height=height); scroll=ttk.Scrollbar(f,orient='vertical',command=t.yview); t.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); t.pack(side='left',fill='both',expand=True)
  for i,(name,w) in enumerate(cols): t.heading(str(i),text=name); t.column(str(i),width=w,minwidth=50,anchor='w')
  for i,r in enumerate(rows): t.insert('', 'end',iid=str(i),values=r)
  return t
 def canvas(self,p,fn):
  c=tk.Canvas(p,bg='#101e27',highlightthickness=0,height=280); c.pack(fill='both',expand=True); c.bind('<Configure>',lambda e:fn(c)); return c
 def plot(self,c,series,xlabel,ylabel):
  c.delete('all'); w=max(c.winfo_width(),300); h=max(c.winfo_height(),200); x0=56;y0=h-42; x1=w-26;y1=35; pts=[p for _,_,s in series for p in s];
  if not pts: c.create_text(w/2,h/2,text='Execute uma rodada para obter dados.',fill=MUTED,font=('DejaVu Sans',12)); return
  xmin=min(p[0] for p in pts); xmax=max(p[0] for p in pts); ymin=min(p[1] for p in pts); ymax=max(p[1] for p in pts); dx=max(xmax-xmin,1e-6); dy=max(ymax-ymin,1e-6)
  for j in range(5):
   y=y0-(y0-y1)*j/4; c.create_line(x0,y,x1,y,fill=LINE); c.create_text(x0-7,y,text=f'{ymin+dy*j/4:.2f}',anchor='e',fill=MUTED,font=('DejaVu Sans',8)); x=x0+(x1-x0)*j/4;c.create_text(x,y0+12,text=f'{xmin+dx*j/4:.1f}',fill=MUTED,font=('DejaVu Sans',8))
  c.create_text(x0,12,text=ylabel,anchor='w',fill=MUTED); c.create_text((x0+x1)/2,h-12,text=xlabel,fill=MUTED)
  for i,(name,col,s) in enumerate(series):
   coords=[(x0+(x-xmin)/dx*(x1-x0),y0-(y-ymin)/dy*(y0-y1)) for x,y in s];
   if name!='Pareto' and len(coords)>1:c.create_line(*[v for p in coords for v in p],fill=col,width=2)
   for x,y in (coords if name=='Pareto' or len(coords)<30 else [coords[-1]]):c.create_oval(x-3,y-3,x+3,y+3,fill=col,outline='')
   c.create_text(x1-5,12+i*15,text=name,anchor='e',fill=col,font=('DejaVu Sans',9,'bold'))
 def robot(self,c):
  c.delete('all'); w=max(c.winfo_width(),300); h=max(c.winfo_height(),240); g=Genome(**self.selected['genome']); a=self.angle; s=min(w*.58,h*.95)/max(g.length,g.width+.17); cx=w*.5;cy=h*.61
  def P(x,y,z):
   u=x*math.cos(a)-y*math.sin(a); v=x*math.sin(a)+y*math.cos(a); return (cx+s*u,cy+s*(v*.40-z*.85))
  def poly(points,col,edge=LINE):c.create_polygon(*[v for p in points for v in P(*p)],fill=col,outline=edge,width=1)
  for i in range(-8,9):
   c.create_line(*P(i*.12,-.96,0),*P(i*.12,.96,0),fill='#263b43'); c.create_line(*P(-.96,i*.12,0),*P(.96,i*.12,0),fill='#263b43')
  def box(x,y,z,l,b,d,colors):
   X=x+l/2; x=x-l/2; Y=y+b/2; y=y-b/2; Z=z+d
   poly([(x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)],colors[0]); poly([(X,y,z),(X,Y,z),(X,Y,Z),(X,y,Z)],colors[1]); poly([(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],colors[2],CYAN)
  def wheel(x,y):
   r=g.radius; z=r; b=.06
   ring=lambda yy:[(x+r*math.cos(i*math.tau/32),yy,z+r*math.sin(i*math.tau/32)) for i in range(32)]
   A=ring(y-b/2); B=ring(y+b/2); poly(A,'#18262e');
   for i in range(32):poly([A[i],A[(i+1)%32],B[(i+1)%32],B[i]],'#354c53' if i%2 else '#283c44')
   poly(B,'#263940',GOLD); poly([(x+r*.48*math.cos(i*math.tau/24),y+b/2+.002,z+r*.48*math.sin(i*math.tau/24)) for i in range(24)],'#c08c50',GOLD)
  for x in [-g.length*.36,g.length*.36]:wheel(x,-g.width/2-.035)
  box(0,0,g.radius+.015,g.length,g.width,.08,['#285765','#1d3f4b','#408d96']); box(0,0,g.radius+.095,g.length*.64,g.width*.69,.045,['#5c5140','#715a3c','#b88a50'])
  for x in [-g.length*.36,g.length*.36]:wheel(x,g.width/2+.035)
  c.create_text(15,15,text='VISTA AXONOMÉTRICA  /  ROVER 4R',anchor='nw',fill=CYAN,font=('DejaVu Sans',10,'bold'));c.create_text(15,h-15,text='Geometria paramétrica • rotação por botão • sem contato 3D',anchor='sw',fill=MUTED,font=('DejaVu Sans',9));
 def rotate(self,c):self.angle=(self.angle+.45)%math.tau;self.robot(c)
 def apply(self):
  try:self.selected=evaluate(Genome(**{k:float(v.get()) for k,v in self.vars.items()}));self.status.set('Avaliação concluída em três perfis idealizados');self.show(self.tab)
  except Exception as e:messagebox.showerror('Parâmetros',str(e))
 def reset_active(self):
  if self.tab in (10,11,12):self.topology=default_topology();self.pose_values={};self.advanced_result=None;self.advanced_report={};self.show(self.tab);self.status.set("Topologia padrão restaurada")
  elif self.tab>=8:self.set_assembly(Assembly());self.show(self.tab);self.status.set('Montagem padrão restaurada')
  else:self.reset()
 def reset(self):
  self.selected=evaluate(Genome());self.sync();self.show(self.tab);self.status.set('Modelo padrão restaurado')
 def sync(self):
  for k,v in self.selected['genome'].items():self.vars[k].set(str(v))
 def start(self):
  if self.busy:return
  try:args=[int(self.args[k].get()) for k in ['seed','population','generations']]
  except ValueError:return messagebox.showerror('Experimento','Use números inteiros.')
  self.busy=True;self.status.set('Experimento em andamento…')
  def job():
   try:self.q.put(('done',evolve(*args,progress=lambda n,m,s:self.q.put(('progress',(n,m,s))))))
   except Exception as e:self.q.put(('error',str(e)))
  threading.Thread(target=job,daemon=True).start()
 def poll(self):
  try:
   while True:
    k,v=self.q.get_nowait()
    if k=='progress':self.status.set(f'Geração {v[0]}/{v[1]}  •  índice {v[2]:.3f}')
    elif k=='done':self.busy=False;self.result=v;self.selected=v['best'];self.sync();self.status.set(f'Rodada concluída • {v["evaluations"]} avaliações • {v["unique"]} genomas');self.show(self.tab)
    elif k=='physics_done':
     self.physics_busy=False
     if v['assembly_id']==self.assembly.id:self.physics_result=v;self.status.set('Ensaio 3D concluído')
     else:self.status.set('Ensaio concluído para montagem anterior; resultado descartado')
     if self.tab==9:self.show(9)
    elif k=='physics_error':self.physics_busy=False;self.status.set('Falha no ensaio 3D');messagebox.showerror('MuJoCo',v)
    else:self.busy=False;self.status.set('Falha no experimento');messagebox.showerror('Experimento',v)
  except queue.Empty:pass
  self.root.after(80,self.poll)
 def export_to(self,p):
  p=Path(p);p.mkdir(parents=True,exist_ok=True);(p/'selecionado.json').write_text(json.dumps(self.selected,indent=2),encoding='utf8');(p/'selecionado.xml').write_text(mjcf(Genome(**self.selected['genome'])),encoding='utf8')
  if self.result:(p/'experimento.json').write_text(json.dumps(self.result,indent=2),encoding='utf8')
 def export(self):
  p=filedialog.askdirectory()
  if p:
   try:self.export_to(p);self.status.set('Exportação concluída • JSON / MJCF')
   except OSError as e:messagebox.showerror('Exportação',str(e))
 def show(self,i):
  self.tab=i
  for ch in self.scene.winfo_children():ch.destroy()
  modular=8<=i<=9
  self.label(self.scene,f'  Projeto / Rover {self.assembly.axles*2 if modular else 4}R',13,WHITE,True,pady=5)
  self.label(self.scene,'  Montagem independente' if modular else '  DÉDALO · modelo planar',9,MUTED,pady=5)
  parts=self.assembly.parts() if modular else None
  rows=['▾  Cena experimental','    ▾  Chassi']+(['       •  '+p['name'] for p in parts[1:]] if modular else ['       •  Roda dianteira E','       •  Roda dianteira D','       •  Roda traseira E','       •  Roda traseira D'])+['    ▾  Terrenos','       •  Piso / rampa / cascalho']
  for t in rows:self.label(self.scene,t,10,WHITE if '▾' in t else MUTED,pady=3)
  self.motor_label.configure(text='  ●  Montagem geométrica' if i==8 else '  MuJoCo (opcional)' if i==9 else '  ●  Planar aproximado')
  self.motor_note.configure(text='  Sem simulação dinâmica.' if i==8 else '  Sem resultado até execução.' if i==9 else '  Geometria axonométrica\n  Não é física 3D.')
  for n,b in enumerate(self.nav):b.configure(bg=GOLD if n==i else CARD,fg=BG if n==i else WHITE)
  for ch in self.main.winfo_children():ch.destroy()
  if i in (10,11,12):
   for ch in self.scene.winfo_children():ch.destroy()
   self.label(self.scene,'  Projeto / Topologia',13,WHITE,True,pady=5);self.label(self.scene,'  Árvore articulada independente',9,MUTED,pady=5)
   self.motor_label.configure(text='  ●  Geometria modular');self.motor_note.configure(text='  Pose neutra; sem dinâmica.')
   if i==12:
    self.motor_label.configure(text="  ●  IK / CCD / Evolução");self.motor_note.configure(text="  Geometria; sem dinâmica.");self.show_advanced();return
   if i==11:
    self.motor_label.configure(text='  ●  Cinemática OBB');self.motor_note.configure(text='  Poses e amostragem.\n  Sem dinâmica.');self.label(self.main,'Cinemática articulada',22,WHITE,True);self.label(self.main,'Movimente juntas e investigue interferências',10,MUTED,pady=(2,12));self.show_kinematics();return
   self.label(self.main,'Topologia modular',22,WHITE,True);self.label(self.main,'Crie uma árvore de componentes rígidos e juntas',10,MUTED,pady=(2,12));self.show_topology();return
  desc=['Visão integrada do projeto e indicadores experimentais','Edite os parâmetros geométricos e mecânicos do Rover 4R','Compare respostas nos três perfis de terreno','Configure e execute a busca evolutiva reproduzível','Explore nichos e soluções não dominadas','Rastreie a linhagem e as gerações de candidatos','Motores externos e seu estado real de integração','Prepare entregáveis e arquivos de interoperabilidade','Edite e valide montagens paramétricas 4R e 6R','Execute ensaios com o motor físico externo, quando disponível'][i]
  self.label(self.main,TABS[i],22,WHITE,True);self.label(self.main,desc,10,MUTED,pady=(2,12));r=self.selected; g=Genome(**r['genome']); ex=self.result
  if i==0:
   self.metrics(self.main,[('DISTÂNCIA MÍN.',f'{r["distance_m"]:.2f}','m • 3 terrenos'),('TRABALHO MÉDIO',f'{r["work_j"]:.1f}','J • mecânico'),('MASSA',f'{g.mass:.2f}','kg'),('ÍNDICE',f'{r["score"]:.3f}','heurístico')]); f=self.row(self.main); a=self.panel(f,'01 / MODELO DO ROBÔ','left',True); c=self.canvas(a,self.robot);self.button(a,'Girar vista',lambda:self.rotate(c)).pack(anchor='e',pady=(8,0)); b=self.panel(f,'02 / TRAJETÓRIAS','left',True);self.canvas(b,lambda c:self.plot(c,[(t['terrain'],col,[(p[0],p[1]) for p in t['path']]) for t,col in zip(r['trials'],[CYAN,GOLD,GREEN])],'x · m','y · m')); self.button(b,'Avaliar modelo',self.apply,True).pack(anchor='e',pady=(8,0))
  elif i==1:
   f=self.row(self.main);a=self.panel(f,'GEOMETRIA PARAMÉTRICA','left',True);c=self.canvas(a,self.robot);self.button(a,'Girar vista',lambda:self.rotate(c)).pack(anchor='e',pady=8);b=self.panel(f,'INSPETOR DE PROPRIEDADES','right',False,300)
   for k in BOUNDS:self.entry(b,FIELDS[k],self.vars[k])
   self.button(b,'Aplicar e avaliar',self.apply,True).pack(fill='x',pady=8)
  elif i==2:
   self.metrics(self.main,[('PERFIS','03','piso / rampa / cascalho'),('TEMPO','6.0','s por perfil'),('PASSO','0.02','s • integração planar')]); a=self.panel(self.main,'TRAJETÓRIAS POR TERRENO',expand=True);self.canvas(a,lambda c:self.plot(c,[(t['terrain'],col,[(p[0],p[1]) for p in t['path']]) for t,col in zip(r['trials'],[CYAN,GOLD,GREEN])],'x · m','y · m')); b=self.panel(self.main,'MEDIÇÕES');self.table(b,[('Terreno',140),('Distância m',130),('Trabalho J',130),('Excesso tração N',140),('Proxy estabilidade',150)],[(t['terrain'],f'{t["distance_m"]:.3f}',f'{t["work_j"]:.2f}',f'{t["traction_excess_n"]:.2f}',f'{t["stability_proxy"]:.2f}') for t in r['trials']],3)
  elif i==3:
   f=self.row(self.main);a=self.panel(f,'CONFIGURAÇÃO DA RODADA','left',False,245)
   for k,v in self.args.items():self.entry(a,{'seed':'Semente','population':'População','generations':'Gerações'}[k],v)
   self.button(a,'Executar evolução',self.start,True).pack(fill='x',pady=10);self.label(a,'Até 4.096 avaliações.\nSeleção elitista + mutação.\nSem treinamento neural.',10,MUTED,pady=12);b=self.panel(f,'HISTÓRICO DE DESEMPENHO','left',True);self.canvas(b,lambda c:self.plot(c,[('Melhor índice',CYAN,[(h['generation'],h['best']) for h in ex['history']])] if ex else [],'Geração','Índice'));self.label(b,f'{ex["evaluations"]} avaliações / {ex["unique"]} genomas únicos' if ex else 'Nenhuma rodada nesta sessão',11,GREEN,pady=10)
  elif i==4:
   self.metrics(self.main,[('NICHOS',str(len(ex['archive']) if ex else 0),'arquivo por largura/massa'),('PARETO',str(len(ex['pareto']) if ex else 0),'distância / trabalho / massa')]);f=self.row(self.main); a=self.panel(f,'FRENTE NÃO DOMINADA','left',True);self.canvas(a,lambda c:self.plot(c,[('Pareto',GOLD,[(x['work_j'],x['distance_m']) for x in ex['pareto']])] if ex else [],'Trabalho · J','Distância · m'));b=self.panel(f,'CANDIDATOS / selecionar para usar','left',True); rows=sorted(ex['archive'],key=lambda x:-x['score']) if ex else [];t=self.table(b,[('Genoma',130),('Índice',80),('Massa kg',80)],[(x['id'][:12],f'{x["score"]:.3f}',f'{x["mass_kg"]:.2f}') for x in rows]);
   def choose():
    if t.selection():self.selected=rows[int(t.selection()[0])];self.sync();self.status.set('Candidato selecionado: '+self.selected['id']);self.show(0)
   self.button(b,'Abrir candidato no laboratório',choose,True).pack(fill='x',pady=8)
  elif i==5:
   self.metrics(self.main,[('REGISTROS',str(len(ex['genealogy']) if ex else 0),'candidatos por geração'),('GERAÇÕES',str(ex['generations'] if ex else 0),'histórico rastreável')]);a=self.panel(self.main,'LINHAGEM / registro cronológico',expand=True);self.table(a,[('Geração',100),('Genoma',225),('Genoma pai',225)],[(x['generation'],x['id'],x['parent'] or 'Fundador') for x in reversed(ex['genealogy'])] if ex else [])
  elif i==6:
   a=self.panel(self.main,'CATÁLOGO DE MOTORES • status explícito',expand=True);self.table(a,[('Motor',180),('Especialização',300),('Estado',230)],ENGINES);self.label(a,'Dependência local MuJoCo: '+('detectada (não homologada)' if importlib.util.find_spec('mujoco') else 'não instalada'),11,GOLD,pady=10);self.label(a,'Outros motores ainda não foram incorporados. Consulte docs/PESQUISA.md.',10,MUTED)
  elif i==7:
   a=self.panel(self.main,'PACOTE DE EXPORTAÇÃO',expand=True);self.metrics(a,[('MODELO','JSON','genoma e resultados'),('GEOMETRIA','MJCF','XML para MuJoCo'),('RODADA','JSON','se houver experimento')]);self.label(a,'Candidato selecionado: '+r['id'],13,CYAN,True,pady=12);self.label(a,'O MJCF contém a geometria de quatro rodas; não homologado em simulador 3D.\nURDF disponível na aba Montagem. STEP, STL, SDF e envio à ROBOFICINA planejados.\nNenhum envio a dispositivo físico ou GitHub é realizado.',11,MUTED,pady=14);self.button(a,'Exportar para pasta local',self.export,True).pack(anchor='w',pady=10)
  elif i==8:self.show_assembly()
  elif i==9:self.show_physics()
def launch():
 root=tk.Tk(); App(root);root.mainloop()
