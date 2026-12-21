import sys,time,tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dedalo.ui import App
from PIL import ImageGrab
root=tk.Tk();app=App(root);app.show(12);root.update()
def button(parent,text):
 for w in parent.winfo_children():
  if isinstance(w,tk.Button) and w.cget('text')==text:return w
  b=button(w,text)
  if b:return b
for name in ('Carregar modelo','Resolver IK','CCD contínua','Coevoluir · 24 × 30'):
 b=button(app.main,name);assert b and b.winfo_ismapped(),name;b.invoke();root.update()
assert app.advanced_report['ik']['converged'];assert app.advanced_report['ccd']['status'] in ('hit','clear','possible')
end=time.monotonic()+20
while not getattr(app,'advanced_result',None) and time.monotonic()<end:root.update();time.sleep(.03)
assert app.advanced_result['evaluations']==720
root.update();time.sleep(.2);root.update();ImageGrab.grab(bbox=(root.winfo_rootx(),root.winfo_rooty(),root.winfo_rootx()+root.winfo_width(),root.winfo_rooty()+root.winfo_height())).save('evidencias/telas/13.png')
b=button(app.main,'Aplicar melhor candidato');b.invoke();root.update();assert app.pose_values==app.advanced_result['best']['controller'][0];print('PASS: biblioteca, IK, CCD, evolução 720 avaliações e aplicação do candidato na GUI');root.destroy()
