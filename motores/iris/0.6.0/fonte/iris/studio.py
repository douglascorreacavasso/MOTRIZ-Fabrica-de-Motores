"""Local Studio, separate from the retained Tk application. No cloud or writes to Git."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
import argparse, base64, io, json, time, webbrowser, zipfile, tempfile, sys
from .runtime import segment, status as runtime_status
from .video import track_clip
from .recovery import recover_clip
from .hierarchy import containment
from .advanced import alpha_matte, mask_trimap, depth_stats, exchange, similarity, associate, descriptors, recall
import cv2, numpy as np
from PIL import Image, ImageOps
from .core import automatic, attention, grabcut, overlay, Region, metrics, propagate
ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parents[1]))
MAX_BODY=32*1024*1024

def image_decode(s):
    with Image.open(io.BytesIO(base64.b64decode(s.split(',',1)[-1],validate=True))) as im:
        if im.width*im.height>12_000_000: raise ValueError('Limite de 12 MP no Studio')
        return np.array(ImageOps.exif_transpose(im).convert('RGB'))

def grayscale_png(s):
    with Image.open(io.BytesIO(base64.b64decode(s.split(',',1)[-1],validate=True))) as im:
        if im.format!='PNG' or im.mode!='L': raise ValueError('Esperado PNG em tons de cinza de 8 bits (modo L)')
        if im.width*im.height>12_000_000: raise ValueError('Limite de 12 MP')
        return np.array(ImageOps.exif_transpose(im))

def png(a):
    b=io.BytesIO(); Image.fromarray(a).save(b,format='PNG'); return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()

def demo():
    return np.array(Image.open(ROOT/'evidencias/entrada_sintetica.png').convert('RGB'))

def run(data):
    op=data.get('op','auto')
    if op=='runtime': return runtime_status()
    if op=='video':
        t=time.perf_counter()
        raw=base64.b64decode(data['video'].split(',',1)[-1],validate=True)
        if not raw or len(raw)>20*1024*1024: raise ValueError('Vídeo: limite de 20 MB')
        suffix=data.get('suffix','.mp4')
        if suffix not in ('.mp4','.avi','.mov','.mkv','.webm'): raise ValueError('Formato não suportado')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/('entrada'+suffix); path.write_bytes(raw)
            frames=[]
            recovery=data.get('tracking')=='recovery'
            if recovery and not data.get('box'): raise ValueError('Informe caixa XYXY no primeiro quadro')
            stream=recover_clip(path,data['box'],max_frames=int(data.get('max_frames',24))) if recovery else track_clip(path,max_frames=int(data.get('max_frames',24)),min_area=int(data.get('min_area',64)))
            for f in stream:
                if 'mask' in f: f['mask']=png(f['mask'].astype(np.uint8)*255)
                for key in ('original','result'):
                    a=f[key]; h,w=a.shape[:2]; scale=min(1,640/max(h,w)); a=cv2.resize(a,(max(1,int(w*scale)),max(1,int(h*scale))),interpolation=cv2.INTER_AREA) if scale<1 else a
                    f[key]=png(a)
                frames.append(f)
            return {'frames':frames,'ms':round((time.perf_counter()-t)*1000,1),'notes':'Recuperação candidata por aparência, escala fixa; não confirma identidade.' if recovery else 'Prévia limitada aos primeiros quadros; fluxo óptico experimental, sem reidentificação.'}
    t=time.perf_counter(); a=image_decode(data['image']) if data.get('image') else demo(); op=data.get('op','auto'); h,w=a.shape[:2]; min_area=int(data.get('min_area',64)); rs=[]; notes=''; extra={}
    if op in ('box','compare'):
        box=data.get('box') or [int(w*.05),int(h*.1),int(w*.46),int(h*.78)]
        rs=segment(a,data.get('engine','opencv') if op=='box' else 'opencv',box=box,positive=data.get('positive',[]),negative=data.get('negative',[])); out=overlay(a,rs); notes=rs[0].engine+': seleção por caixa e sementes.'
        if op=='compare': extra['secondary']=png(overlay(a,automatic(a,min_area))); notes+=' Comparação: componentes Otsu à direita.'
    elif op in ('memory','annotation'):
        engine=data.get('engine','opencv'); rs=segment(a,engine,box=data.get('box') if op=='annotation' else None,positive=data.get('positive',[]) if op=='annotation' else [],negative=data.get('negative',[]) if op=='annotation' else [],min_area=min_area); out=overlay(a,rs)
        if op=='memory':
            extra['descriptors']=descriptors(a,rs);extra['recall']=recall(a,rs,data.get('memory',[]));notes='Memória local por histogramas HSV. Similaridade não confirma identidade nem representa aprendizado neural.'
        else:
            extra['exchange']=exchange(a,rs,op);notes='Preparação de anotação supervisionada; máscaras candidatas requerem revisão humana. Nenhum treinamento executado.'
    elif op in ('matting','depth','exchange','recognition'):
        rs=segment(a,data.get('engine','opencv'),min_area=min_area)
        union=np.logical_or.reduce([r.mask for r in rs]) if rs else np.zeros((h,w),bool)
        out=overlay(a,rs)
        if op=='matting':
            if data.get('trimap'):
                trim=grayscale_png(data['trimap'])
            else: trim=mask_trimap(union,3)
            alpha=alpha_matte(a,trim); out=np.dstack((a,np.rint(alpha*255).astype(np.uint8)))
            extra['secondary']=png(trim); notes='Alfa contínuo por projeção de cores próximas; trimap explícito ou estimado. Não é matting neural nem recuperação da cor real de objetos transparentes.'
        elif op=='depth':
            if not data.get('depth'): raise ValueError('Importe mapa de profundidade relativo alinhado à imagem (PNG de 8 bits).')
            dep=grayscale_png(data['depth'])
            if dep.shape!=a.shape[:2]: raise ValueError('Mapa e imagem com dimensões diferentes')
            values=dep.astype(np.float32)/255
            extra['depth_stats']=depth_stats(values,rs); out=cv2.cvtColor(cv2.applyColorMap(dep,cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB); notes='Mapa relativo importado; 0–1, sem unidade métrica ou inferência de distância. Alinhamento deve ser confirmado pelo usuário.'
        elif op=='exchange':
            extra['exchange']=exchange(a,rs,op); notes='Contrato local iris.regions/1: máscaras RLE, hashes e coordenadas. Nenhum consumidor externo conectado.'
        else:
            if not data.get('second'): raise ValueError('Importe uma imagem de referência no botão Segundo quadro.')
            b=image_decode(data['second']); extra['similarity']=similarity(a,rs,b,automatic(b,min_area)); extra['secondary']=png(b); notes='Similaridade de histogramas HSV entre regiões; não é identidade, reconhecimento semântico ou memória neural.'
    elif op=='hierarchy':
        rs=segment(a,data.get('engine','opencv'),min_area=min_area)
        extra['hierarchy']=containment(rs)
        out=overlay(a,rs)
        notes='Hierarquia geométrica por contenção de máscaras (95%); não identifica partes semânticas. Sem máscaras aninhadas, todas são raízes.'
    elif op in ('auto','mask','contours','alpha','validate','refine'):
        engine=data.get('engine','opencv') if op=='auto' else 'opencv'; rs=segment(a,engine,min_area=min_area); notes='SAM 2.1: máscaras neurais, sem identificação semântica.' if engine=='sam2.1' else 'Componentes de luminância; não é reconhecimento semântico.'
        if op=='refine':
            k=np.ones((3,3),np.uint8); rs=[Region(cv2.morphologyEx(r.mask.astype(np.uint8),cv2.MORPH_CLOSE,k)>0,'opencv-close',object_id=r.object_id) for r in rs]
        out=overlay(a,rs,float(data.get('opacity',.42)))
        union=np.logical_or.reduce([r.mask for r in rs]) if rs else np.zeros((h,w),bool)
        if op=='mask': out=np.uint8(union)*255
        if op=='alpha': out=np.dstack((a,union.astype(np.uint8)*255)); notes='Recorte alfa binário, sem estimativa de transparência real.'
        if op=='contours':
            out=np.zeros_like(a)
            for r in rs:
                cs,_=cv2.findContours(r.mask.astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(out,cs,-1,(94,232,226),2)
        if op=='validate':
            if data.get('truth'):
                truth=image_decode(data['truth']); extra['metrics']=metrics(union,cv2.cvtColor(truth,cv2.COLOR_RGB2GRAY)>127); notes='IoU/Dice contra máscara de referência importada (branco=figura). '
            elif data.get('image') or not data.get('demo_truth',False): notes='Sem máscara de referência: IoU e Dice não calculados.'
            else:
                bg=a[0,0]; truth=np.any(a!=bg,axis=2); extra['metrics']=metrics(union,truth); notes='IoU/Dice contra referência sintética por cor conhecida.'
    elif op=='attention':
        out=cv2.cvtColor(cv2.applyColorMap(np.uint8(attention(a)*255),cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB); notes='Atenção por contraste local; não é atenção semântica.'
    elif op=='light':
        lab=cv2.cvtColor(a,cv2.COLOR_RGB2LAB); lab[:,:,0]=cv2.createCLAHE(clipLimit=2.0,tileGridSize=(8,8)).apply(lab[:,:,0]); out=cv2.cvtColor(lab,cv2.COLOR_LAB2RGB); notes='CLAHE no canal de luminosidade.'
    elif op in ('motion','track','associate'):
        if data.get('second'): b=image_decode(data['second'])
        elif not data.get('image'): b=cv2.warpAffine(a,np.float32([[1,0,12],[0,1,6]]),(w,h),borderMode=cv2.BORDER_REPLICATE)
        else: raise ValueError('Importe um segundo quadro da mesma dimensão.')
        if b.shape!=a.shape: raise ValueError('Quadros com dimensões divergentes')
        if op=='motion':
            d=cv2.absdiff(a,b); out=cv2.cvtColor(cv2.applyColorMap(cv2.cvtColor(d,cv2.COLOR_RGB2GRAY),cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB); notes='Diferença absoluta entre dois quadros.'
        elif op=='associate':
            rs,extra['association']=associate(a,b,automatic(a,min_area,8),automatic(b,min_area,8)); out=overlay(b,rs); notes='Associação visual conservadora entre dois quadros. Ausência de correspondência não prova oclusão; sem reidentificação garantida.'
        else:
            rs=[propagate(a,b,r) for r in automatic(a,min_area)]; out=overlay(b,rs); notes='Propagação experimental por fluxo óptico, sem reidentificação.'
        extra['secondary']=png(b)
    elif op=='original': out=a; notes='Visualização original; motor especializado não conectado.'
    else: raise ValueError('Operação não disponível')
    return dict(original=png(a),result=png(out),regions=[r.metadata() for r in rs],masks=[png(r.mask.astype(np.uint8)*255) for r in rs],width=w,height=h,ms=round((time.perf_counter()-t)*1000,1),notes=notes,operation=op,**extra)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        allowed={'/':ROOT/'studio/index.html','/studio.css':ROOT/'studio/studio.css','/studio.js':ROOT/'studio/studio.js','/icon.png':ROOT/'assets/iris.png','/fluxo.png':ROOT/'evidencias/fluxograma.png'}
        f=allowed.get(path)
        if not f or not f.is_file(): return self.send_error(404)
        typ={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.png':'image/png'}[f.suffix]; self.send_response(200); self.send_header('Content-Type',typ); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(f.read_bytes())
    def do_POST(self):
        if self.path!='/api/run': return self.send_error(404)
        try:
            if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'): raise ValueError('Host não autorizado')
            if self.headers.get('Origin') and self.headers['Origin']!=f'http://{self.headers.get("Host")}': raise ValueError('Origem não autorizada')
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=MAX_BODY: raise ValueError('Tamanho inválido')
            d=run(json.loads(self.rfile.read(size))); status=200
        except Exception as e: d={'error':str(e)}; status=400
        body=json.dumps(d,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8765); p.add_argument('--no-browser',action='store_true'); args=p.parse_args(); server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler); url=f'http://127.0.0.1:{server.server_port}'; print('ÍRIS Studio:',url,flush=True)
    if not args.no_browser: webbrowser.open(url)
    server.serve_forever()
if __name__=='__main__': main()
