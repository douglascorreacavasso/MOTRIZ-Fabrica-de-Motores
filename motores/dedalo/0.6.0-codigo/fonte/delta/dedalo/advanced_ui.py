"""Aba de IK, CCD, biblioteca e coevolução geométrica."""
import json, queue, threading, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from . import advanced as a, topology as t

class AdvancedUI:
    def show_advanced(self):
        self.label(self.main,'Engenharia evolutiva articulada',22,'#edf5f4',True)
        self.label(self.main,'IK numérica • CCD conservadora • coevolução de corpo e setpoints (sem dinâmica)',10,'#a0b6bf',pady=(2,10))
        row=self.row(self.main);left=self.panel(row,'01 / MODELO E CONTROLES','left',False,305);right=self.panel(row,'02 / GEOMETRIA E RESULTADOS','left',True)
        kind=tk.StringVar(value='braco');self.label(left,'Biblioteca paramétrica',10);ttk.Combobox(left,textvariable=kind,values=['braco','perna','mao','garra'],state='readonly').pack(fill='x')
        sf=tk.StringVar(value='1 1 1');self.entry(left,'Escalas: comprimento, largura, massa',sf)
        tip=tk.StringVar();pair=tk.StringVar();target=tk.StringVar(value='.30 0 .60');self.entry(left,'Alvo XYZ · m',target)
        names=[p.name for p in self.topology.links];tip.set(names[-1]);pair.set(f'{names[0]} {names[-1]}');self.label(left,'Ponta / link alvo',10);tipbox=ttk.Combobox(left,textvariable=tip,values=names,state='readonly');tipbox.pack(fill='x');self.entry(left,'CCD: dois links separados por espaço',pair)
        report=tk.StringVar(value='Carregue um modelo ou use a topologia atual.');c=self.canvas(right,self.draw_kinematics);chart=self.canvas(right,lambda w:self.plot(w,[('Melhor', '#58d9d7',[(h['generation'],h['best']) for h in self.advanced_result['history']]),('Média','#e9b675',[(h['generation'],h['mean']) for h in self.advanced_result['history']])] if getattr(self,'advanced_result',None) else [],'Geração','Fitness geométrico'))
        c.configure(height=180);chart.configure(height=160)
        tk.Label(right,textvariable=report,bg=right.cget('bg'),fg='#9cdaaa',justify='left',wraplength=600,anchor='w').pack(fill='x',pady=4)
        def refresh():
            names=[p.name for p in self.topology.links];tipbox.configure(values=names);tip.set(names[-1]);pair.set(f'{names[0]} {names[-1]}');self.draw_kinematics(c)
        def load_preset():
            self.topology=a.preset(kind.get(),*map(float,sf.get().split()));self.pose_values={};self.advanced_result=None;self.advanced_report={};refresh();chart.delete('all');report.set(f'Modelo {kind.get()} carregado: {len(self.topology.links)} links.');self.status.set('Biblioteca carregada na topologia compartilhada')
        def solve():
            r=a.ik(self.topology,tip.get(),tuple(map(float,target.get().split())),self.pose_values);self.pose_values=r['joints'];self.advanced_report={'ik':r};self.draw_kinematics(c);report.set(f"IK: {r['status']} • erro {r['error_m']:.8f} m • {r['iterations']} iterações")
        def scan():
            x,y=pair.get().split();r=a.articulated_ccd(self.topology,{},self.pose_values,x,y);self.advanced_report={**getattr(self,'advanced_report',{}),'ccd':r};report.set(f"CCD zero → pose: {r['status']} • testemunha {r['witness_fraction']} • {r['evaluations']} avaliações\nCápsulas envolventes; possível ≠ colisão confirmada de caixas.")
        def evolve():
            snapshot=self.topology;end=tip.get();goal_text=target.get();goal=tuple(map(float,goal_text.split()));q=queue.Queue();ev.configure(state='disabled');report.set('Coevolução em execução…')
            def work():
                try:q.put((True,a.coevolve(snapshot,end,[goal],population=24,generations=30)))
                except Exception as e:q.put((False,str(e)))
            def poll():
                if not ev.winfo_exists():return
                try:ok,r=q.get_nowait()
                except queue.Empty:self.root.after(80,poll);return
                ev.configure(state='normal')
                if not ok:report.set(r);return
                if self.topology!=snapshot or tip.get()!=end or target.get()!=goal_text:report.set('Modelo alterado; resultado descartado.');return
                self.advanced_source=snapshot;self.advanced_result=r;self.advanced_report={**getattr(self,'advanced_report',{}),'evolution':r};self.plot(chart,[('Melhor','#58d9d7',[(h['generation'],h['best']) for h in r['history']]),('Média','#e9b675',[(h['generation'],h['mean']) for h in r['history']])],'Geração','Fitness geométrico');report.set(f"{r['evaluations']} candidatos • fitness {r['history'][0]['best']:.5f} → {r['best_fitness']:.5f} • erro {r['best']['errors_m'][0]:.5f} m");self.status.set('Coevolução geométrica concluída')
            threading.Thread(target=work,daemon=True).start();self.root.after(80,poll)
        def apply_best():
            r=getattr(self,'advanced_result',None)
            if not r or self.topology!=getattr(self,'advanced_source',None):raise ValueError('Execute a coevolução para o modelo atual')
            self.topology=t.load(json.dumps(r['best']['topology']));self.pose_values=r['best']['controller'][0];refresh();report.set('Melhor morfologia e setpoints aplicados à topologia.')
        def save():
            d=filedialog.askdirectory()
            if d:
                p=Path(d);(p/'avancado_topologia.json').write_text(t.dump(self.topology),encoding='utf8');(p/'avancado_resultados.json').write_text(json.dumps(getattr(self,'advanced_report',{}),indent=2),encoding='utf8');report.set('Modelo e resultados exportados.')
        def safe(fn):
            def call():
                try:fn()
                except Exception as e:report.set(str(e))
            return call
        for txt,fn in [('Carregar modelo',load_preset),('Resolver IK',solve),('CCD contínua',scan)]:b=self.button(left,txt,safe(fn));b.configure(pady=3);b.pack(fill='x',pady=2)
        ev=self.button(left,'Coevoluir · 24 × 30',safe(evolve),True);ev.configure(pady=3);ev.pack(fill='x',pady=2)
        for txt,fn in [('Aplicar melhor candidato',apply_best),('Exportar resultados',save)]:b=self.button(left,txt,safe(fn));b.configure(pady=3);b.pack(fill='x',pady=2)
