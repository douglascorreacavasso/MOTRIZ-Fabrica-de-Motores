import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from PIL import Image,ImageTk
import numpy as np
import cv2
from .core import automatic,grabcut,attention,overlay,propagate
from .io import load_image,export
from .sam import SAM2

BG='#0b1121'; PANEL='#131d32'; FG='#e6efff'; ACC='#7ce7f5'
class App:
    def __init__(self,root):
        self.root=root; root.title('ÍRIS • Laboratório de visão'); root.geometry('1150x740'); root.minsize(850,580); root.configure(bg=BG)
        icon=Path(__file__).resolve().parent.parent/'assets'/'iris.png'; self.icon=tk.PhotoImage(file=str(icon)); self.small_icon=self.icon.subsample(8,8); root.iconphoto(True,self.icon)
        self.image=None; self.regions=[]; self.box=None; self.start=None; self.positive=[]; self.negative=[]; self.mode='box'; self.cap=None; self.sam=None; self.view='overlay'; self.scale=1; self.offset=(0,0)
        style=ttk.Style(); style.theme_use('clam'); style.configure('TButton',background=PANEL,foreground=FG,padding=3); style.map('TButton',background=[('active','#293858')]); style.configure('TCombobox',fieldbackground=PANEL,foreground='black')
        head=tk.Frame(root,bg=BG); head.pack(fill='x',padx=24,pady=14); tk.Label(head,image=self.small_icon,bg=BG).pack(side='left'); tk.Label(head,text='ÍRIS  /  LABORATÓRIO DE VISÃO',font=('TkDefaultFont',20,'bold'),fg=FG,bg=BG).pack(side='left',padx=12); tk.Label(head,text='LOCAL • V0.1',fg=ACC,bg=BG).pack(side='right')
        body=tk.Frame(root,bg=BG); body.pack(fill='both',expand=True,padx=20,pady=(0,12)); rail=tk.Frame(body,bg=PANEL,width=250); rail.pack(side='left',fill='y',padx=(0,12)); rail.pack_propagate(False); scroll=tk.Scrollbar(rail); scroll.pack(side='right',fill='y'); sc=tk.Canvas(rail,bg=PANEL,highlightthickness=0,yscrollcommand=scroll.set); sc.pack(side='left',fill='both',expand=True); scroll.config(command=sc.yview); side=tk.Frame(sc,bg=PANEL); win=sc.create_window((0,0),window=side,anchor='nw'); side.bind('<Configure>',lambda e:sc.configure(scrollregion=sc.bbox('all'))); sc.bind('<Configure>',lambda e:sc.itemconfigure(win,width=e.width))
        def label(t): tk.Label(side,text=t,bg=PANEL,fg=ACC,anchor='w',font=('TkDefaultFont',10,'bold')).pack(fill='x',padx=12,pady=(7,2))
        def btn(t,f): ttk.Button(side,text=t,command=lambda:self.safe(f)).pack(fill='x',padx=12,pady=2)
        label('ENTRADA'); btn('Abrir imagem',self.open_image); btn('Abrir vídeo',self.open_video); btn('Próximo quadro',self.next_frame)
        label('SEGMENTAÇÃO'); btn('Automática',self.auto); btn('Selecionar caixa',lambda:self.set_mode('box')); btn('Ponto positivo / negativo',lambda:self.set_mode('point')); btn('Aplicar seleção',self.segment); btn('Limpar seleção',self.clear)
        label('VISUALIZAÇÃO'); btn('Atenção por contraste',self.heat); btn('Máscaras / original',self.show_masks); btn('Exportar sessão',self.save)
        label('MODELO OPCIONAL'); self.variant=tk.StringVar(value='small'); ttk.Combobox(side,textvariable=self.variant,values=['tiny','small','base_plus','large'],state='readonly').pack(fill='x',padx=12,pady=2); self.device=tk.StringVar(value='cpu'); ttk.Combobox(side,textvariable=self.device,values=['cpu','cuda'],state='readonly').pack(fill='x',padx=12,pady=2); btn('Carregar SAM 2.1',self.load_sam)
        center=tk.Frame(body,bg=PANEL); center.pack(side='left',fill='both',expand=True); self.canvas=tk.Canvas(center,bg='#060a14',highlightthickness=0); self.canvas.pack(fill='both',expand=True,padx=10,pady=10); self.canvas.bind('<Configure>',lambda e:self.render()); self.canvas.bind('<ButtonPress-1>',self.press); self.canvas.bind('<ButtonRelease-1>',self.release); self.canvas.bind('<Button-3>',lambda e:self.point(e,False)); self.canvas.bind('<B1-Motion>',self.drag)
        self.info=tk.StringVar(value='Abra uma imagem ou vídeo local. Arraste uma caixa para selecionar.'); tk.Label(center,textvariable=self.info,bg=PANEL,fg=FG,wraplength=650,justify='left').pack(fill='x',padx=12,pady=8)
        self.status=tk.StringVar(value='Motor: OpenCV CPU | Nenhum modelo neural carregado'); tk.Label(root,textvariable=self.status,bg=BG,fg=ACC,anchor='w').pack(fill='x',padx=24,pady=(0,12)); root.protocol('WM_DELETE_WINDOW',self.close)
    def safe(self,f):
        try: f()
        except Exception as e: messagebox.showerror('ÍRIS',str(e))
    def close(self):
        if self.cap: self.cap.release()
        self.root.destroy()
    def set_image(self,a):
        self.image=a; self.clear(); self.info.set(f'{a.shape[1]} × {a.shape[0]} pixels | Arraste a caixa ou use pontos.'); self.render()
    def open_image(self):
        p=filedialog.askopenfilename(filetypes=[('Imagens','*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff')]);
        if p:
            a=load_image(p)
            if self.cap: self.cap.release(); self.cap=None
            self.set_image(a)
    def open_video(self):
        p=filedialog.askopenfilename(filetypes=[('Vídeos','*.mp4 *.avi *.mov *.mkv')]);
        if not p:return
        cap=cv2.VideoCapture(p); ok,f=cap.read()
        if not ok: cap.release(); raise ValueError('Vídeo não pôde ser aberto')
        if self.cap:self.cap.release()
        self.cap=cap; self.frame=0; self.set_image(cv2.cvtColor(f,cv2.COLOR_BGR2RGB))
    def next_frame(self):
        if self.cap is None:raise ValueError('Abra um vídeo')
        ok,f=self.cap.read()
        if not ok:self.info.set('Fim do vídeo'); return
        new=cv2.cvtColor(f,cv2.COLOR_BGR2RGB); regions=[propagate(self.image,new,r) for r in self.regions]; self.image=new; self.regions=regions; self.frame+=1; self.box=None; self.positive=[]; self.negative=[]; self.view='overlay'; self.render(); self.info.set(f'Quadro {self.frame} | Fluxo óptico experimental; confirme a máscara. SAM vídeo disponível apenas na biblioteca.')
    def require(self):
        if self.image is None: raise ValueError('Abra uma imagem primeiro')
    def auto(self):
        self.require(); self.regions=self.sam.automatic(self.image) if self.sam else automatic(self.image); self.view='overlay'; self.render(); self.summary()
    def segment(self):
        self.require(); self.regions=[self.sam.segment(self.image,self.box,self.positive,self.negative) if self.sam else grabcut(self.image,self.box or self.default_box(),self.positive,self.negative)]; self.view='overlay'; self.render(); self.summary()
    def default_box(self):
        h,w=self.image.shape[:2]; return (1,1,w-1,h-1)
    def summary(self): self.info.set(f'{len(self.regions)} região(ões) | '+', '.join(f"#{r.object_id}: {r.metadata()['area']} px" for r in self.regions[:5]))
    def set_mode(self,m): self.mode=m; self.info.set('Arraste uma caixa.' if m=='box' else 'Clique esquerdo: incluir. Direito: excluir. Depois aplique a seleção.')
    def clear(self): self.regions=[]; self.box=None; self.positive=[]; self.negative=[]; self.view='overlay'; self.render()
    def heat(self): self.require(); self.view='heat'; self.render(); self.info.set('Mapa de contraste local — não é atenção semântica.')
    def show_masks(self): self.require(); self.view='original' if self.view=='overlay' else 'overlay'; self.render()
    def load_sam(self):
        p=filedialog.askopenfilename(filetypes=[('Pesos confiáveis SAM','*.pt')]);
        if p:self.sam=SAM2(p,self.variant.get(),self.device.get()); self.status.set(f'Motor: SAM 2.1 {self.variant.get()} / {self.device.get()}')
    def save(self):
        self.require(); parent=filedialog.askdirectory();
        if parent:
            import uuid
            dest=Path(parent)/('iris-'+uuid.uuid4().hex[:10]); export(self.image,self.regions,dest); self.info.set('Exportado: '+str(dest))
    def coords(self,e):
        if self.image is None:return None
        x,y=self.offset; h,w=self.image.shape[:2]; return max(0,min(w-1,int((e.x-x)/self.scale))),max(0,min(h-1,int((e.y-y)/self.scale)))
    def press(self,e):
        if self.mode=='point':self.point(e,True)
        else:self.start=self.coords(e)
    def drag(self,e):
        if self.start is not None:
            pt=self.coords(e); x,y=self.start; u,v=pt; self.box=(min(x,u),min(y,v),max(x,u)+1,max(y,v)+1); self.render()
    def release(self,e):
        if self.start is not None:self.drag(e); self.start=None
    def point(self,e,positive):
        if self.mode!='point':return
        p=self.coords(e)
        if p is not None:(self.positive if positive else self.negative).append(p); self.render()
    def render(self):
        self.canvas.delete('all')
        if self.image is None:self.canvas.create_text(max(50,self.canvas.winfo_width()/2),max(50,self.canvas.winfo_height()/2),text='Abra uma referência visual',fill=ACC,font=('TkDefaultFont',17));return
        a=self.image
        if self.view=='overlay':a=overlay(a,self.regions)
        elif self.view=='heat':a=cv2.cvtColor(cv2.applyColorMap((attention(a)*255).astype(np.uint8),cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB)
        h,w=a.shape[:2]; cw,ch=max(1,self.canvas.winfo_width()),max(1,self.canvas.winfo_height()); self.scale=min(cw/w,ch/h); nw,nh=max(1,int(w*self.scale)),max(1,int(h*self.scale)); self.offset=((cw-nw)/2,(ch-nh)/2); ox,oy=self.offset; self.photo=ImageTk.PhotoImage(Image.fromarray(a).resize((nw,nh))); self.canvas.create_image(ox,oy,image=self.photo,anchor='nw')
        if self.box:
            x,y,u,v=self.box; self.canvas.create_rectangle(ox+x*self.scale,oy+y*self.scale,ox+u*self.scale,oy+v*self.scale,outline=ACC,width=2,dash=(5,3))
        for pts,col in [(self.positive,'#69ff92'),(self.negative,'#ff697b')]:
            for x,y in pts:
                x,y=ox+x*self.scale,oy+y*self.scale; self.canvas.create_oval(x-4,y-4,x+4,y+4,fill=col,outline='white')

def main():
    root=tk.Tk(); app=App(root); root.mainloop()
if __name__=='__main__':main()
