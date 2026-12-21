"""Fábrica de Regras local. Evidência observacional não é autorização nem causalidade."""
from __future__ import annotations
import csv, hashlib, json, sqlite3, re, wave, argparse, datetime, os, tempfile
from pathlib import Path
from dataclasses import asdict
from collections import Counter
from contextlib import contextmanager
from mre import MotorRegras
from descoberta import relacionais, sequencias, numericas
from evidencia import grafo_validado, temporais
MAX_BYTES = 64*1024*1024
MAX_ROWS = 10000
EXT = {'.txt':'texto','.md':'texto','.log':'texto','.csv':'tabela','.json':'json','.jsonl':'jsonl','.png':'imagem','.jpg':'imagem','.jpeg':'imagem','.bmp':'imagem','.webp':'imagem','.wav':'audio','.mp3':'audio','.flac':'audio','.ogg':'audio','.mp4':'video','.avi':'video','.mov':'video','.mkv':'video','.webm':'video'}

def agora(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def serial(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False)
def hash_obj(x): return hashlib.sha256(serial(x).encode()).hexdigest()
def arquivo_hash(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for bloco in iter(lambda:f.read(1024*1024),b''): h.update(bloco)
    return h.hexdigest()

def atomico(p, objeto):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=p.name+'.',suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(objeto,f,ensure_ascii=False,indent=2,allow_nan=False); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def bool_csv(v):
    if type(v) is bool or v is None: return v
    if isinstance(v,str):
        if v.strip().lower() in ('true','verdadeiro','sim','1'): return True
        if v.strip().lower() in ('false','falso','nao','não','0'): return False
        if not v.strip(): return None
    raise ValueError('Esperado booleano explicito, recebido '+str(v)[:60])

def candidatos_estruturais(registros, origem):
    if not registros: return []
    n=len(registros); cont=Counter(k for r in registros for k in r)
    return [{'tipo':'restricao_observada','condicao':'registro do conjunto','conclusao':f'campo {k} presente','suporte':c,'amostra':n,'estado':'candidato','origem':origem,'aviso':'regularidade amostral, nao regra universal'} for k,c in sorted(cont.items()) if c==n and n>=2][:200]

def analisar(caminho, rotulo='rotulo', semente=11):
    p=Path(caminho); tipo=EXT.get(p.suffix.lower(),'desconhecido')
    if not p.is_file(): raise ValueError('Arquivo inexistente')
    if p.stat().st_size>MAX_BYTES: raise ValueError('Arquivo acima do limite de 64 MiB; divida em amostras')
    origem=arquivo_hash(p); perfil={'arquivo':p.name,'sha256':origem,'tipo':tipo,'bytes':p.stat().st_size}; regras=[]; registros=[]; avisos=[]
    if tipo=='texto':
        txt=p.read_text(encoding='utf-8-sig'); linhas=txt.splitlines(); perfil.update(linhas=len(linhas),palavras=len(txt.split()))
        for i,l in enumerate(linhas):
            m=re.search(r'\b(?:se|if)\s+(.{1,400}?)\s+(?:então|entao|then)\s+(.{1,400})',l,re.I)
            if m: regras.append({'tipo':'condicional_textual','condicao':m[1],'conclusao':m[2],'estado':'candidato','origem':origem,'localizador':i+1,'aviso':'extracao textual; requer interpretacao e teste'})
            if len(regras)>=200: break
    elif tipo in ('tabela','json','jsonl'):
        if tipo=='tabela':
            with p.open(encoding='utf-8-sig',newline='') as f:
                amostra=f.read(8192); f.seek(0)
                try: dial=csv.Sniffer().sniff(amostra,delimiters=',;\t')
                except csv.Error: dial=csv.excel
                for i,r in enumerate(csv.DictReader(f,dialect=dial)):
                    if i>=MAX_ROWS: avisos.append('Amostra limitada a 10000 registros'); break
                    if None in r: raise ValueError('CSV com colunas excedentes')
                    registros.append(dict(r))
        elif tipo=='jsonl':
            with p.open(encoding='utf-8-sig') as f:
                for i,l in enumerate(f):
                    if i>=MAX_ROWS: avisos.append('Amostra limitada a 10000 registros'); break
                    if l.strip(): registros.append(json.loads(l))
        else:
            obj=json.loads(p.read_text(encoding='utf-8-sig'))
            if isinstance(obj,dict) and isinstance(obj.get('nodes'),list) and isinstance(obj.get('edges'),list):
                perfil['tipo']='grafo'; nos=obj['nodes']; arestas=obj['edges']; perfil.update(nos=len(nos),arestas=len(arestas))
                dados_grafo,validas=grafo_validado(nos,arestas,MAX_ROWS);perfil.update(dados_grafo)
                erros=dados_grafo['arestas_invalidas']
                registros=validas
                if dados_grafo['nos_invalidos'] or dados_grafo['ids_ambiguos']: avisos.append('Nos invalidos ou IDs duplicados excluidos da mineracao')
                novos,completo=relacionais(validas,origem); regras.extend(novos)
                if not completo or len(arestas)>MAX_ROWS: avisos.append('Mineracao relacional limitada pelo orcamento ou amostra')
                if erros: avisos.append('Grafo possui arestas sem extremos validos')
            else:
                registros=obj if isinstance(obj,list) else obj.get('registros',[]) if isinstance(obj,dict) else []
                if len(registros)>MAX_ROWS: avisos.append('Amostra limitada a 10000 registros')
                if not isinstance(registros,list): raise ValueError('Campo registros deve ser lista')
                registros=registros[:MAX_ROWS]
        if not all(isinstance(r,dict) for r in registros): raise ValueError('Registros devem ser objetos')
        perfil['registros']=len(registros); regras.extend(candidatos_estruturais(registros,origem))
        novos,ambiguos=sequencias(registros,origem); regras.extend(novos)
        if ambiguos: avisos.append(f'{ambiguos} casos com ordem ambigua excluidos')
        temporais_novas,_,temporal_completo=temporais(registros,origem); regras.extend(temporais_novas)
        if not temporal_completo: avisos.append('Mineracao temporal limitada pelo orcamento')
        regras.extend(numericas(registros,rotulo,origem,semente))
        if registros and all(rotulo in r for r in registros):
            try:
                ex=[({k:bool_csv(v) for k,v in r.items() if k!=rotulo},bool_csv(r[rotulo])) for r in registros]
                h=MotorRegras(semente).induzir(ex,conclusao=rotulo)
                if h:
                    regras.append({'tipo':'proposicional','regra':asdict(h.regra),'estado':h.estado,'acerto_treino':h.acerto_treino,'acerto_holdout':h.acerto_holdout,'contraexemplos':h.contrarios[:100],'total_contraexemplos':len(h.contrarios),'origem':origem,'semente':semente,'aviso':h.aviso})
                else: avisos.append('Exemplos insuficientes para inducao')
            except ValueError as e: avisos.append('Inducao nao executada: '+str(e))
    elif tipo=='imagem':
        try: from PIL import Image
        except ImportError: raise ValueError('Instale Pillow para imagens')
        with Image.open(p) as im:
            if im.width*im.height > 25000000: raise ValueError('Imagem acima de 25 megapixels; reduza antes de importar')
            perfil.update(largura=im.width,altura=im.height,modo=im.mode); im.thumbnail((256,256)); rgb=im.convert('RGB'); hist=rgb.histogram(); perfil['media_rgb']=[round(sum(i*hist[256*c+i] for i in range(256))/max(1,rgb.width*rgb.height),3) for c in range(3)]
        avisos.append('Perfil visual amostrado; nao extrai semantica nem regras de transformacao sem pares rotulados')
    elif tipo=='audio':
        if p.suffix.lower()=='.wav':
            with wave.open(str(p),'rb') as w: perfil.update(canais=w.getnchannels(),taxa=w.getframerate(),duracao=w.getnframes()/max(1,w.getframerate()),largura_amostra=w.getsampwidth())
        else:
            try: import soundfile as sf
            except ImportError: raise ValueError('Instale soundfile para audio nao WAV')
            info=sf.info(str(p)); perfil.update(canais=info.channels,taxa=info.samplerate,duracao=info.duration)
        # Analise limitada a 10 s, em PCM normalizado, sem reter audio bruto.
        try:
            import numpy as np
            if p.suffix.lower()=='.wav':
                with wave.open(str(p),'rb') as w:
                    raw=w.readframes(min(w.getnframes(),10*w.getframerate())); largura=w.getsampwidth()
                    if largura==1: x=(np.frombuffer(raw,dtype=np.uint8).astype(float)-128)/128
                    elif largura in (2,4): x=np.frombuffer(raw,dtype='<i'+str(largura)).astype(float)/(2**(8*largura-1))
                    else: x=np.array([])
            else:
                with sf.SoundFile(str(p)) as f: x=f.read(min(len(f),10*f.samplerate),dtype='float32').ravel()
            if x.size: perfil.update(rms_amostra=float(np.sqrt(np.mean(x*x))),pico_amostra=float(np.max(np.abs(x))),silencio_amostra=bool(np.max(np.abs(x))<1e-5))
        except (ValueError,RuntimeError) as e: avisos.append('Amostra acustica indisponivel: '+str(e))
        avisos.append('Metadados e amostra inicial; nao transcreve nem infere regras sem evidencia adicional')
    elif tipo=='video':
        try: import cv2
        except ImportError: raise ValueError('Instale opencv-python para videos')
        cap=cv2.VideoCapture(str(p))
        try:
            if not cap.isOpened(): raise ValueError('Video nao decodificavel')
            fps=float(cap.get(cv2.CAP_PROP_FPS)); n=float(cap.get(cv2.CAP_PROP_FRAME_COUNT)); perfil.update(fps=fps,quadros=n,largura=cap.get(cv2.CAP_PROP_FRAME_WIDTH),altura=cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); perfil['duracao']=n/fps if fps>0 else None
            ok,frame=cap.read(); perfil['primeiro_quadro_decodificado']=bool(ok)
            import numpy as np
            anterior=None; mudancas=[]; amostras=0
            if ok:
                anterior=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(64,64)).astype(float); amostras=1
                for idx in sorted({int(n*j/12) for j in range(1,12) if n>1}):
                    cap.set(cv2.CAP_PROP_POS_FRAMES,idx); ok,frame=cap.read()
                    if not ok: continue
                    atual=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(64,64)).astype(float); mudancas.append(float(np.abs(atual-anterior).mean())); anterior=atual; amostras+=1
            perfil['quadros_amostrados']=amostras; perfil['mudanca_visual_media']=sum(mudancas)/len(mudancas) if mudancas else None
        finally: cap.release()
        avisos.append('Metadados e ate 12 quadros amostrados; analise temporal semantica ainda nao integrada')
    else: raise ValueError('Formato nao suportado: '+p.suffix)
    return {'perfil':perfil,'regras':regras,'avisos':avisos,'versao':'MRE-31.0'}

class Banco:
    def __init__(self,caminho):
        self.caminho=Path(caminho); self.caminho.parent.mkdir(parents=True,exist_ok=True)
        with self.con() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS analises(id INTEGER PRIMARY KEY, data TEXT NOT NULL, hash TEXT UNIQUE NOT NULL, corpo TEXT NOT NULL); CREATE TABLE IF NOT EXISTS regras(id TEXT NOT NULL, versao INTEGER NOT NULL, hash TEXT UNIQUE NOT NULL, corpo TEXT NOT NULL, analise INTEGER NOT NULL REFERENCES analises(id), PRIMARY KEY(id,versao));''')
    @contextmanager
    def con(self):
        c=sqlite3.connect(self.caminho,timeout=10)
        try:
            c.execute('PRAGMA foreign_keys=ON')
            with c: yield c
        finally: c.close()
    def salvar(self,a):
        h=hash_obj(a)
        with self.con() as c:
            c.execute('BEGIN IMMEDIATE'); c.execute('INSERT OR IGNORE INTO analises(data,hash,corpo) VALUES(?,?,?)',(agora(),h,serial(a))); aid=c.execute('SELECT id FROM analises WHERE hash=?',(h,)).fetchone()[0]
            for r in a['regras']:
                rh=hash_obj(r); ident=hash_obj({k:v for k,v in r.items() if k in ('tipo','condicao','conclusao','origem','localizador','regra')}); v=c.execute('SELECT COALESCE(MAX(versao),0)+1 FROM regras WHERE id=?',(ident,)).fetchone()[0]
                c.execute('INSERT OR IGNORE INTO regras VALUES(?,?,?,?,?)',(ident,v,rh,serial(r),aid))
        return aid
    def exportar(self,p):
        with self.con() as c:
            c.execute('BEGIN')
            regras=[{'id':i,'versao':v,'hash':h,'conteudo':json.loads(b),'analise':a} for i,v,h,b,a in c.execute('SELECT id,versao,hash,corpo,analise FROM regras ORDER BY id,versao')]
            analises=[{'id':i,'data':d,'hash':h,'conteudo':json.loads(b)} for i,d,h,b in c.execute('SELECT id,data,hash,corpo FROM analises ORDER BY id')]
        atomico(p,{'schema':'nerael.rules.candidates/1','autorizacao_automatica':False,'regras':regras,'analises':analises})
    def resumo(self):
        with self.con() as c: return {'analises':c.execute('SELECT COUNT(*) FROM analises').fetchone()[0],'regras':c.execute('SELECT COUNT(*) FROM regras').fetchone()[0]}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('arquivos',nargs='*'); ap.add_argument('--banco',default=str(Path.home()/'.fabrica_regras'/'regras.sqlite')); ap.add_argument('--rotulo',default='rotulo'); ap.add_argument('--exportar'); a=ap.parse_args(); b=Banco(a.banco)
    if not a.arquivos and not a.exportar:
        from interface import abrir
        abrir(b); return
    falhas=0
    for p in a.arquivos:
        try: r=analisar(p,a.rotulo); b.salvar(r); print(serial(r))
        except Exception as e: print('ERRO',p,str(e)); falhas+=1
    if a.exportar: b.exportar(a.exportar)
    if falhas: raise SystemExit(1)
if __name__=='__main__': main()
