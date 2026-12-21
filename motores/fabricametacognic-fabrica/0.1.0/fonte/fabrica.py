"""MMC29: perfil metacognitivo local, observações verificáveis e memória versionada."""
from __future__ import annotations
import argparse, hashlib, json, math, mimetypes, os, re, sqlite3, subprocess, time, wave
from collections import Counter
from contextlib import closing
from pathlib import Path
import numpy as np
import cognicao_dados as cog
import evolucao as evo
import cognicao31 as c31
MAX_BYTES=256*1024*1024
MAX_TEXT=2*1024*1024
VERSION='31.0'
def encode(v): return json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
def identify(p):
    with p.open('rb') as f: h=f.read(64)
    if h.startswith(b'SQLite format 3\x00'): return 'sqlite'
    if h.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff',b'GIF87a',b'GIF89a',b'BM')): return 'imagem'
    if h.startswith(b'RIFF') and h[8:12]==b'WAVE': return 'audio'
    if h.startswith(b'RIFF') and h[8:12]==b'WEBP': return 'imagem'
    if h.startswith(b'RIFF') and h[8:12]==b'AVI ': return 'video'
    if h.startswith((b'ID3',b'fLaC',b'OggS')) or (len(h)>1 and h[0]==255 and h[1]&224==224): return 'audio'
    if h[4:8]==b'ftyp' or h.startswith(b'\x1a\x45\xdf\xa3'): return 'audio' if p.suffix.lower() in ('.m4a','.aac') else 'video'
    if p.suffix.lower() in ('.json','.jsonl','.csv','.txt','.md','.log','.xml','.py','.sql','.graphml','.tsv'): return 'texto'
    try:
        if b'\0' not in h: h.decode('utf-8'); return 'texto'
    except UnicodeError: pass
    return 'desconhecido'
def graph_profile(obj):
    nodes=obj.get('nodes',obj.get('nos')); edges=obj.get('edges',obj.get('arestas',obj.get('links')))
    if not isinstance(nodes,list) or not isinstance(edges,list): raise ValueError('Grafo requer listas nodes/edges')
    ids=[str(n.get('id')) if isinstance(n,dict) and 'id' in n else str(n) if isinstance(n,(str,int)) else None for n in nodes]
    if None in ids: raise ValueError('Nó sem id')
    typed={}
    for n,i in zip(nodes,ids):
        raw=n.get('id') if isinstance(n,dict) else n
        if type(raw) not in (str,int) or (isinstance(raw,str) and not raw.strip()): raise ValueError('Identificador inválido')
        if i in typed and typed[i] is not type(raw): raise ValueError('Identificadores ambíguos de tipos diferentes')
        typed[i]=type(raw)
    known=set(ids); degree=Counter(); dangling=0; malformed=0; loops=0; pairs=Counter(); adj={n:set() for n in known}
    for e in edges:
        if not isinstance(e,dict) or not ('source' in e and 'target' in e): malformed+=1; continue
        a,b=str(e['source']),str(e['target']);
        if type(e['source']) not in (str,int) or type(e['target']) not in (str,int) or (a in typed and typed[a] is not type(e['source'])) or (b in typed and typed[b] is not type(e['target'])): malformed+=1; continue
        pairs[(a,b,str(e.get('type','')))]+=1
        if a not in known or b not in known: dangling+=1; continue
        degree[a]+=1; degree[b]+=1; loops+=a==b; adj[a].add(b); adj[b].add(a)
    visited=set(); comp=0
    for n in known:
        if n in visited: continue
        comp+=1; todo=[n];visited.add(n)
        while todo:
            for v in adj[todo.pop()]:
                if v not in visited: visited.add(v);todo.append(v)
    return {'nos':len(ids),'nos_unicos':len(known),'ids_duplicados':len(ids)-len(known),'arestas':len(edges),'arestas_orfas':dangling,'arestas_invalidas':malformed,'lacos':loops,'arestas_repetidas':sum(v-1 for v in pairs.values()),'isolados':len(known-set(degree)),'componentes_fracas':comp,'graus_top':sorted(degree.items(),key=lambda x:(-x[1],x[0]))[:10]}
def text_profile(p):
    with p.open('rb') as f: data=f.read(MAX_TEXT+1)
    truncated=len(data)>MAX_TEXT; s=data[:MAX_TEXT].decode('utf-8-sig',errors='replace'); words=re.findall(r'\w+',s.lower(),flags=re.UNICODE)
    if p.suffix.lower()=='.json' and p.stat().st_size<=64*1024*1024:
        with p.open(encoding='utf-8-sig') as f: obj=json.load(f)
        if isinstance(obj,dict) and ('nodes' in obj or 'nos' in obj): return 'grafo',graph_profile(obj)
    if p.suffix.lower()=='.json' and truncated:
        return 'texto',{'truncado':True,'aviso':'JSON acima de 64 MiB; use grafo SQLite ou particione para análise estrutural'}
    return 'texto',{'caracteres_amostra':len(s),'linhas_amostra':len(s.splitlines()),'palavras_amostra':len(words),'vocabulario_amostra':len(set(words)),'frequencias':Counter(words).most_common(20),'truncado':truncated,'caracteres_substituidos':s.count('\ufffd')}
def image_profile(p):
    from PIL import Image
    with Image.open(p) as im:
        w,h=im.size
        if w*h>40_000_000: raise ValueError('Imagem excede limite de pixels')
        im.thumbnail((256,256)); a=np.asarray(im.convert('RGB'),dtype=float)
        return {'largura':w,'altura':h,'modo':im.mode,'media_rgb':a.mean((0,1)).round(3).tolist(),'contraste_amostra':round(float(a.std()),3),'amostra_pixels':int(a.shape[0]*a.shape[1])}
def audio_profile(p):
    import soundfile as sf
    with sf.SoundFile(str(p)) as f:
        frames,sr,ch=len(f),f.samplerate,f.channels
        a=f.read(min(frames,sr*20,2_000_000//max(ch,1)),dtype='float32',always_2d=True)
    return {'duracao_s':frames/sr,'frequencia_hz':sr,'canais':ch,'amostra_s':len(a)/sr,'rms':float(np.sqrt(np.mean(a*a))) if a.size else 0.,'pico':float(np.max(np.abs(a))) if a.size else 0.}
def video_profile(p):
    import cv2
    cap=cv2.VideoCapture(str(p))
    try:
        if not cap.isOpened(): raise ValueError('Codec não disponível')
        fps=float(cap.get(cv2.CAP_PROP_FPS)); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); samples=[]
        for idx in sorted(set(int(i) for i in np.linspace(0,max(0,n-1),min(12,max(1,n))))):
            cap.set(cv2.CAP_PROP_POS_FRAMES,idx);ok,a=cap.read()
            if ok: samples.append({'frame':idx,'rgb_medio':cv2.resize(a,(64,64)).mean((0,1))[::-1].round(3).tolist()})
        if not samples: raise ValueError('Nenhum quadro decodificado')
        return {'fps':fps if math.isfinite(fps) and fps>0 else None,'frames_reportados':n,'duracao_s':n/fps if fps>0 and math.isfinite(fps) else None,'amostras':samples}
    finally: cap.release()
def sqlite_profile(p):
    # Sem execução de SQL externo ou alteração do banco de origem.
    with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as c:
        c.execute('PRAGMA query_only=ON'); c.execute('PRAGMA trusted_schema=OFF')
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name LIMIT 200")]
        out={'tabelas':tables,'limite_tabelas':200,'modo':'somente leitura; sem inferir semântica'}
        if {'nodes','edges'} <= set(tables):
            # Adaptador explícito: nodes(id), edges(source,target); não adivinhar campos.
            ns={r[1] for r in c.execute('PRAGMA table_info(nodes)')}; es={r[1] for r in c.execute('PRAGMA table_info(edges)')}
            if 'id' in ns and {'source','target'} <= es:
                deadline=time.monotonic()+20
                c.set_progress_handler(lambda: int(time.monotonic()>deadline),10000)
                out['grafo']={'nos':c.execute('SELECT COUNT(*) FROM nodes').fetchone()[0], 'nos_unicos':c.execute('SELECT COUNT(DISTINCT id) FROM nodes').fetchone()[0], 'arestas':c.execute('SELECT COUNT(*) FROM edges').fetchone()[0], 'arestas_orfas':c.execute('SELECT COUNT(*) FROM edges e WHERE NOT EXISTS(SELECT 1 FROM nodes n WHERE n.id=e.source) OR NOT EXISTS(SELECT 1 FROM nodes n WHERE n.id=e.target)').fetchone()[0]}
        return out
def analyze(p):
    p=Path(p); size=p.stat().st_size
    if not p.is_file() or size>MAX_BYTES: raise ValueError('Arquivo inválido ou excede limite de 256 MiB')
    before=(size,p.stat().st_mtime_ns); h=digest(p); kind=identify(p); status='observado'; data={}
    try:
        if kind=='texto': kind,data=text_profile(p)
        elif kind=='imagem': data=image_profile(p)
        elif kind=='audio': data=audio_profile(p)
        elif kind=='video': data=video_profile(p)
        elif kind=='sqlite':
            data=sqlite_profile(p)
            if 'grafo' in data:
                g=data['grafo'];g['ids_duplicados']=g['nos']-g['nos_unicos'];data.update(g);kind='grafo'
        else: status='nao_suportado'
    except Exception as e: status='falha_extracao';data={'erro':str(e)[:500]}
    if before!=(p.stat().st_size,p.stat().st_mtime_ns): raise ValueError('Fonte mudou durante análise')
    evidence=[]
    if status=='observado' and kind=='texto':
        with p.open('rb') as f: raw=f.read(32768)
        for i,line in enumerate(raw.decode('utf-8-sig',errors='replace').splitlines()[:100]):
            if line.strip(): evidence.append({'localizador':f'linha_amostra:{i+1}','texto':line[:1000]})
    elif status=='observado' and kind!='desconhecido':
        evidence=[{'localizador':'perfil_estrutural','texto':encode(data)[:1000]}]
    if before!=(p.stat().st_size,p.stat().st_mtime_ns): raise ValueError('Fonte mudou durante evidências')
    return {'evidencias_textuais':evidence,'versao':VERSION,'sha256':h,'nome':p.name,'bytes':size,'modalidade':kind,'estado':status,'observacoes':data,'limites':'Perfil estrutural/amostral; não implica compreensão semântica ou verdade universal.'}
class Memory:
    def __init__(self,p):
        self.db=sqlite3.connect(p); self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA foreign_keys=ON');self.db.executescript('''CREATE TABLE IF NOT EXISTS fontes(id TEXT PRIMARY KEY, perfil TEXT NOT NULL); CREATE TABLE IF NOT EXISTS analises(id INTEGER PRIMARY KEY, instante REAL, hash TEXT, perfil TEXT NOT NULL, FOREIGN KEY(hash) REFERENCES fontes(id));''')
        cog.setup(self.db)
        evo.setup(self.db)
        c31.setup(self.db)
    def add(self,r):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO fontes VALUES (?,?)',(r['sha256'],encode(r)))
            self.db.execute('INSERT INTO analises(instante,hash,perfil) VALUES (?,?,?)',(time.time(),r['sha256'],encode(r)))
    def feedback(self,modalidade,metodo,util,nota=''):
        cog.feedback(self.db,modalidade,metodo,util,nota)
    def export(self):
        return {'mmc31_evidencias_pagina':c31.export(self.db),'evolucao':evo.export(self.db),'schema':'mmc29.perfil.v1','conhecimentos_promovidos':[],'feedback_metodos':[dict(zip(('modalidade','metodo','util','nota','instante'),r)) for r in self.db.execute('SELECT modalidade,metodo,util,nota,instante FROM feedback_metodos ORDER BY id')],'observacoes':[json.loads(r[0]) for r in self.db.execute('SELECT perfil FROM analises ORDER BY id')]}
    def close(self): self.db.close()
def aggregate(rows):
    counts=Counter(r['modalidade'] for r in rows); states=Counter(r['estado'] for r in rows); hashes=Counter(r['sha256'] for r in rows); issues=[]
    for r in rows:
        if r['estado']!='observado': issues.append({'fonte':r['nome'],'acao':'revisar suporte ou integridade'})
        if r['modalidade']=='grafo' and any(r['observacoes'].get(k,0)>0 for k in ('ids_duplicados','arestas_orfas','arestas_invalidas')): issues.append({'fonte':r['nome'],'acao':'investigar integridade referencial'})
    if any(v>1 for v in hashes.values()): issues.append({'acao':'deduplicar fontes antes de inferir evidência independente'})
    return {'schema':'mmc29.lote.v1','fontes':len(rows),'conteudos_unicos':len(hashes),'modalidades':dict(counts),'estados':dict(states),'diagnosticos':issues,'estrategias_recomendadas':[{'modalidade':k,'metodo':{'grafo':'integridade e topologia','texto':'frequências e cobertura','imagem':'perfil visual amostrado','audio':'perfil de sinal','video':'amostragem temporal','sqlite':'inventário somente leitura'}.get(k,'solicitar adaptador')} for k in counts],'observacoes':rows,'status_aprendizado':'observacoes; nenhuma hipótese semântica promovida automaticamente'}
def run(paths,db):
    mem=Memory(db); rows=[]
    try:
        for p in paths:
            p=Path(p)
            candidates=(x for x in p.rglob('*') if x.is_file() and not x.is_symlink()) if p.is_dir() else [p]
            for f in candidates:
                if len(rows)>=1000: raise ValueError('Limite de 1000 fontes por lote')
                if f.resolve()==Path(db).resolve() or str(f.resolve()) in (str(Path(db).resolve())+'-wal',str(Path(db).resolve())+'-shm'): continue
                try: r=analyze(f)
                except (ValueError,OSError) as e:
                    r={'versao':VERSION,'sha256':hashlib.sha256(('erro:'+str(f)).encode()).hexdigest(),'nome':f.name,'bytes':0,'modalidade':'desconhecido','estado':'falha_entrada','observacoes':{'erro':str(e)}}
                mem.add(r);rows.append(r)
        result=aggregate(rows)
        result['hipoteses_observacionais']=[h for r in rows for h in cog.hypotheses(r)]
        result['preferencias_metodologicas']={k:cog.recommend(mem.db,k) for k in result['modalidades']}
        result['metacognicao_v30']=evo.process(mem.db,rows)
        result['metacognicao_v31']=c31.process(mem.db,rows)
        return result
    finally: mem.close()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('fontes',nargs='*');ap.add_argument('--db',default='memoria_mmc29.sqlite');ap.add_argument('--saida',default='relatorio_mmc29.json');ap.add_argument('--exportar',action='store_true');ap.add_argument('--feedback',nargs=3,metavar=('MODALIDADE','METODO','UTIL_0_OU_1'));ap.add_argument('--nota',default='');ap.add_argument('--buscar');ap.add_argument('--entidade');ap.add_argument('--pagina-evidencias',action='store_true');ap.add_argument('--apos',default='');a=ap.parse_args()
    if a.buscar is not None or a.entidade is not None or a.pagina_evidencias:
        mem=Memory(a.db)
        try:
            if a.buscar is not None:r={'resultados':c31.retrieve(mem.db,a.buscar)}
            elif a.entidade is not None:r=c31.links(mem.db,a.entidade)
            else:r=c31.export(mem.db,100,a.apos)
        finally:mem.close()
    elif a.feedback:
        k,m,u=a.feedback
        if u not in ('0','1'):ap.error('UTIL deve ser 0 ou 1')
        mem=Memory(a.db)
        try:mem.feedback(k,m,u=='1',a.nota);r={'preferencias_metodologicas':cog.recommend(mem.db,k)}
        finally:mem.close()
    elif a.exportar:
        m=Memory(a.db)
        try:r=m.export()
        finally:m.close()
    else:r=run(a.fontes,a.db)
    Path(a.saida).write_text(encode(r),encoding='utf-8');print('Relatório:',a.saida)
if __name__=='__main__':main()
