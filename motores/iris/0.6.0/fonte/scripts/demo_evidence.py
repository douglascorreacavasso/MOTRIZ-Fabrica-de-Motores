from pathlib import Path
import tkinter as tk
from PIL import Image,ImageGrab
import numpy as np,cv2,json
from iris.app import App
from iris.core import metrics,grabcut,automatic
from iris.io import export
out=Path('evidencias'); out.mkdir(exist_ok=True)
a=np.full((420,640,3),(22,35,57),np.uint8)
cv2.rectangle(a,(60,80),(235,300),(65,194,225),-1); cv2.circle(a,(420,190),90,(222,137,80),-1); cv2.ellipse(a,(345,350),(90,25),0,0,360,(153,95,214),-1)
Image.fromarray(a).save(out/'entrada_sintetica.png')
root=tk.Tk(); app=App(root); root.update(); app.set_image(a); app.auto(); root.update(); root.after(150); root.update()
ImageGrab.grab(bbox=(root.winfo_rootx(),root.winfo_rooty(),root.winfo_rootx()+root.winfo_width(),root.winfo_rooty()+root.winfo_height())).save(out/'tela_segmentacao.png')
if not (out/'export_demo').exists(): export(a,app.regions,out/'export_demo')
app.heat(); root.update(); root.after(150); root.update(); ImageGrab.grab(bbox=(root.winfo_rootx(),root.winfo_rooty(),root.winfo_rootx()+root.winfo_width(),root.winfo_rooty()+root.winfo_height())).save(out/'tela_atencao.png'); root.destroy()
