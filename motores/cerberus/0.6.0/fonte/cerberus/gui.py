import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
from pathlib import Path
import threading,queue,json,sys
from .core import Store,audit,load,dump,stress
from .catalog import BANKS
BG='#101722'; PANEL='#1a2636'; FG='#edf3fa'; MUTED='#9eafc5'; GOLD='#efbb65'; CYAN='#65d8e9'
class App(tk.Tk):
    def __init__(self,home):
        super().__init__(); self.title('CERBERUS | Motor Universal de Validação'); self.geometry('1220x780'); self.minsize(900,620); self.configure(bg=BG); self.store=Store(home); self.q=queue.Queue(); self.busy=False; self.report=None; self.project=tk.StringVar(); self.baseline=tk.StringVar(); self.policy=tk.StringVar(); self.cases=tk.StringVar(value='1000')
        asset=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))/'assets'/'cerberus.png'
        if asset.exists():
            self.icon=tk.PhotoImage(file=asset); self.iconphoto(True,self.icon)
            self.logo=self.icon.subsample(8,8)
        style=ttk.Style(self); style.theme_use('clam'); style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=28); style.configure('Treeview.Heading',background='#293950',foreground=FG); style.map('Treeview',background=[('selected','#36546c')]); style.configure('TButton',padding=9,background='#31445c',foreground=FG); style.map('TButton',background=[('active','#46617c')]); style.configure('TEntry',fieldbackground='#243249',foreground=FG)
        top=tk.Frame(self,bg=BG); top.pack(fill='x',padx=24,pady=15)
        if hasattr(self,'logo'): tk.Label(top,image=self.logo,bg=BG).pack(side='left',padx=(0,12))
        tk.Label(top,text='CERBERUS',font=('Segoe UI',25,'bold'),fg=GOLD,bg=BG).pack(side='left'); tk.Label(top,text='  /  MOTOR UNIVERSAL DE VALIDAÇÃO   •   0.1.0 LOCAL',font=('Segoe UI',10),fg=MUTED,bg=BG).pack(side='left',pady=10)
        body=tk.Frame(self,bg=BG); body.pack(fill='both',expand=True,padx=24,pady=(0,18)); left=tk.Frame(body,bg=PANEL,width=290); left.pack(side='left',fill='y',padx=(0,15)); left.pack_propagate(False)
        tk.Label(left,text='26 BANCADAS',bg=PANEL,fg=CYAN,font=('Segoe UI',12,'bold')).pack(anchor='w',padx=12,pady=10)
        self.list=tk.Listbox(left,bg=PANEL,fg=FG,selectbackground='#36546c',borderwidth=0,highlightthickness=0,font=('Segoe UI',10)); self.list.pack(fill='both',expand=True,padx=8,pady=4)
        for i,(n,s) in enumerate(BANKS,1): self.list.insert('end',f'{i:02}  {n}  [{s}]')
        self.list.bind('<<ListboxSelect>>',self.bank)
        right=tk.Frame(body,bg=BG); right.pack(side='left',fill='both',expand=True)
        cards=tk.Frame(right,bg=BG); cards.pack(fill='x')
        for title,sub,color in [('VIGILÂNCIA','Inventário • sintaxe','#ff777a'),('RESISTÊNCIA','Autoteste • estresse',GOLD),('INTEGRIDADE','Regressão • evidências',CYAN)]:
            c=tk.Frame(cards,bg=PANEL); c.pack(side='left',fill='x',expand=True,padx=(0,5)); tk.Label(c,text=title,fg=color,bg=PANEL,font=('Segoe UI',12,'bold')).pack(anchor='w',padx=12,pady=(12,0)); tk.Label(c,text=sub,fg=MUTED,bg=PANEL).pack(anchor='w',padx=12,pady=(3,12))
        self.status=tk.Label(right,text='PRONTO  |  Nenhuma validação executada',bg=BG,fg=GOLD,font=('Segoe UI',13,'bold'),anchor='w'); self.status.pack(fill='x',pady=12)
        for label,var,kind in [('Projeto',self.project,'dir'),('Baseline (JSON)',self.baseline,'file'),('Política (JSON)',self.policy,'file')]:
            row=tk.Frame(right,bg=BG); row.pack(fill='x',pady=3); tk.Label(row,text=label,width=17,anchor='w',bg=BG,fg=FG).pack(side='left'); ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True); ttk.Button(row,text='Selecionar',command=lambda v=var,k=kind:self.choose(v,k)).pack(side='left',padx=(6,0))
        row=tk.Frame(right,bg=BG); row.pack(fill='x',pady=10)
        for text,cmd in [('Validar projeto',self.run),('Salvar snapshot',self.save_baseline),('Histórico',self.history),('Registrar falha',self.defect)]: ttk.Button(row,text=text,command=cmd).pack(side='left',padx=(0,5))
        row=tk.Frame(right,bg=BG); row.pack(fill='x',pady=(0,7)); tk.Label(row,text='Casos de autoteste:',bg=BG,fg=FG).pack(side='left'); ttk.Entry(row,textvariable=self.cases,width=12).pack(side='left',padx=6); ttk.Button(row,text='Executar autoteste',command=self.run_stress).pack(side='left'); ttk.Button(row,text='Memória de defeitos',command=self.defects).pack(side='left',padx=6)
        self.text=tk.Text(right,bg=PANEL,fg=FG,insertbackground=FG,wrap='word',relief='flat',font=('Consolas',10),padx=12,pady=12); self.text.pack(fill='both',expand=True); self.show('Selecione uma pasta local. O CERBERUS não executa código do projeto importado.\n\nControles não executados permanecem INCONCLUSIVOS. Baseline é uma referência de arquivos, não aprovação funcional.\n\nAs bancadas planejadas estão identificadas no menu lateral.'); self.after(100,self.poll)
    def show(self,t): self.text.delete('1.0','end'); self.text.insert('end',t)
    def choose(self,var,kind):
        p=filedialog.askdirectory() if kind=='dir' else filedialog.askopenfilename(filetypes=[('JSON','*.json')]);
        if p: var.set(p)
    def bank(self,e):
        if not self.list.curselection(): return
        n,s=BANKS[self.list.curselection()[0]]; self.show(f'{n.upper()}\nEstado: {s}\n\n'+('Não existe executor específico nesta versão.' if s=='planejado' else 'Utilize os controles centrais. Consulte docs/ARQUITETURA.md para o escopo e limitações.'))
    def task(self,fn):
        if self.busy: return
        self.busy=True; self.status.config(text='EXECUTANDO…')
        def go():
            try: self.q.put(('ok',fn()))
            except Exception as e: self.q.put(('error',str(e)))
        threading.Thread(target=go,daemon=True).start()
    def poll(self):
        try:
            kind,v=self.q.get_nowait(); self.busy=False
            if kind=='error': self.status.config(text='ERRO'); self.show(v)
            elif 'results' in v:
                self.report=v; self.status.config(text=v['status']); self.show(json.dumps({'results':v['results'],'report':v.get('report_path')},ensure_ascii=False,indent=2))
            else: self.status.config(text='AUTOTESTE: '+v['status']); self.show(json.dumps(v,ensure_ascii=False,indent=2))
        except queue.Empty: pass
        self.after(100,self.poll)
    def run(self):
        root,base,policy=self.project.get(),self.baseline.get(),self.policy.get()
        if not root: return messagebox.showwarning('Projeto','Selecione uma pasta')
        def fn():
            r=audit(root,load(policy) if policy else None,load(base) if base else None); r['report_path']=str(self.store.save(r)); return r
        self.task(fn)
    def run_stress(self):
        try: n=int(self.cases.get())
        except ValueError: return messagebox.showerror('Casos','Número inválido')
        self.task(lambda:stress(n))
    def save_baseline(self):
        if not self.report: return messagebox.showwarning('Snapshot','Execute uma validação primeiro')
        p=filedialog.asksaveasfilename(defaultextension='.json');
        if p: dump(p,self.report['snapshot']); self.baseline.set(p)
    def history(self): self.show(json.dumps(self.store.history(),ensure_ascii=False,indent=2))
    def defect(self):
        t=simpledialog.askstring('Falha','Título'); r=simpledialog.askstring('Falha','Passos de reprodução') if t else None
        if t and r: self.store.defect(t,r); self.defects()
    def defects(self): self.show(json.dumps(self.store.defects(),ensure_ascii=False,indent=2))
