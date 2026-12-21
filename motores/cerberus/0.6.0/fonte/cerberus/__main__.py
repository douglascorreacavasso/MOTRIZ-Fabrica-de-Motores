import argparse,json,os
from pathlib import Path
from .core import *
def main():
    p=argparse.ArgumentParser(prog='cerberus'); p.add_argument('--home',default=str(Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'CERBERUS'))
    s=p.add_subparsers(dest='cmd'); a=s.add_parser('audit'); a.add_argument('project'); a.add_argument('--policy'); a.add_argument('--baseline'); b=s.add_parser('snapshot'); b.add_argument('project'); b.add_argument('output'); t=s.add_parser('stress'); t.add_argument('--cases',type=int,default=1000); t.add_argument('--seed',type=int,default=42); s.add_parser('history'); s.add_parser('gui'); d=s.add_parser('defect'); d.add_argument('title'); d.add_argument('reproduction')
    x=p.parse_args()
    if x.cmd in (None,'gui'):
        from .gui import App
        App(x.home).mainloop(); return 0
    if x.cmd=='snapshot': dump(x.output,snapshot(x.project)); return 0
    if x.cmd=='stress': r=stress(x.cases,x.seed); print(json.dumps(r,ensure_ascii=False,indent=2)); return int(r['status']!='PASS')
    st=Store(x.home)
    if x.cmd=='history': print(json.dumps(st.history(),ensure_ascii=False,indent=2)); return 0
    if x.cmd=='defect': print(st.defect(x.title,x.reproduction)); return 0
    r=audit(x.project,load(x.policy) if x.policy else None,load(x.baseline) if x.baseline else None); print(r['status'],st.save(r)); return {'APROVADO':0,'APROVADO COM RESSALVAS':1,'INCONCLUSIVO':2,'REPROVADO':3}[r['status']]
if __name__=='__main__': raise SystemExit(main())
