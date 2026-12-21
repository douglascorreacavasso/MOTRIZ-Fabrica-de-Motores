from __future__ import annotations
import ast, hashlib, html, json, os, random, sqlite3, stat, time, uuid
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter

EXCLUDED={'.git','.venv','venv','node_modules','__pycache__','.pytest_cache','.cerberus','dist','build'}
MAX_BYTES=32*1024*1024
MAX_FILES=20000
STATES={'PASS','FAIL','NOT_RUN','ERROR','NOT_APPLICABLE'}

def now(): return datetime.now(timezone.utc).isoformat()
def dump(p,data):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8'); os.replace(tmp,p)
def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(b): return hashlib.sha256(b).hexdigest()
def strict_json(b):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError('chave JSON duplicada: '+k)
            d[k]=v
        return d
    def constant(v): raise ValueError('constante JSON inválida: '+v)
    return json.loads(b,object_pairs_hook=pairs,parse_constant=constant)

def snapshot(root):
    root=Path(root).resolve(strict=True)
    if not root.is_dir(): raise ValueError('Selecione uma pasta')
    files={}; issues=[]; syntax=[]; seen=0; stop=False
    def onerror(e): issues.append({'path':str(e.filename),'reason':'falha ao listar'})
    for base,dirs,names in os.walk(root,followlinks=False,onerror=onerror):
        dirs.sort(); names.sort()
        for d in dirs[:]:
            p=Path(base)/d
            if d in EXCLUDED: dirs.remove(d)
            elif p.is_symlink() or getattr(p,'is_junction',lambda:False)():
                dirs.remove(d); issues.append({'path':p.relative_to(root).as_posix(),'reason':'link/junção não seguido'})
        for name in names:
            p=Path(base)/name; rel=p.relative_to(root).as_posix(); seen+=1
            if seen>MAX_FILES: issues.append({'path':rel,'reason':'limite de arquivos'}); stop=True; break
            try:
                s=p.lstat()
                if not stat.S_ISREG(s.st_mode) or p.is_symlink(): raise ValueError('não é arquivo regular')
                if s.st_size>MAX_BYTES: raise ValueError('limite de tamanho')
                with p.open('rb') as f: b=f.read(MAX_BYTES+1)
                if len(b)>MAX_BYTES: raise ValueError('limite de tamanho')
                s2=p.stat()
                if (s.st_size,s.st_mtime_ns,s.st_ino)!=(s2.st_size,s2.st_mtime_ns,s2.st_ino): raise ValueError('arquivo mudou durante leitura')
                files[rel]={'sha256':sha(b),'bytes':len(b)}
                try:
                    if p.suffix.lower()=='.json': strict_json(b)
                    elif p.suffix.lower()=='.py': ast.parse(b,filename=rel)
                    else: continue
                    syntax.append({'path':rel,'status':'PASS'})
                except (ValueError,SyntaxError,UnicodeError,RecursionError) as e: syntax.append({'path':rel,'status':'FAIL','detail':str(e)[:500]})
            except (OSError,ValueError) as e: issues.append({'path':rel,'reason':str(e)})
        if stop: break
    return {'schema':1,'created':now(),'files':files,'issues':issues,'syntax':syntax,'excluded':sorted(EXCLUDED),'complete':not issues}

def compare(old,new):
    a,b=old['files'],new['files']; common=a.keys()&b.keys()
    return {'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'changed':sorted(k for k in common if a[k]!=b[k]),'complete':bool(old.get('complete') and new.get('complete'))}

def result(id,head,status,detail,required=True):
    if status not in STATES: raise ValueError('estado inválido')
    return dict(id=id,head=head,status=status,detail=detail,required=required)

def gate(results):
    if not results or not any(r['required'] for r in results): return 'INCONCLUSIVO'
    if any(r['status']=='FAIL' and r['required'] for r in results): return 'REPROVADO'
    if any(r['required'] and r['status']!='PASS' for r in results): return 'INCONCLUSIVO'
    if any(r['status'] in {'FAIL','ERROR','NOT_RUN'} for r in results): return 'APROVADO COM RESSALVAS'
    return 'APROVADO'

def stress(count=1000,seed=42):
    if not 1<=count<=1000000: raise ValueError('casos: 1 a 1.000.000')
    rng=random.Random(seed); failures=[]; start=time.perf_counter()
    for i in range(count):
        obj={'id':rng.randint(-10**12,10**12),'text': ''.join(rng.choice('abcá中\n\t😀') for _ in range(rng.randrange(60))),'values':[rng.randrange(-100,100) for _ in range(rng.randrange(10))]}
        try:
            b=json.dumps(obj,ensure_ascii=False).encode()
            if strict_json(b)!=obj or sha(b)!=hashlib.sha256(b).hexdigest(): raise AssertionError('roundtrip')
            for invalid in ('{"x":1,"x":2}','{"x":NaN}','{"x":'):
                try: strict_json(invalid)
                except ValueError: continue
                raise AssertionError('entrada inválida aceita')
        except Exception as e:
            if len(failures)<20: failures.append({'case':i,'detail':str(e)})
    return {'scope':'autoteste do núcleo JSON; não testa o projeto importado','cases':count,'seed':seed,'seconds':round(time.perf_counter()-start,4),'failures':failures,'status':'FAIL' if failures else 'PASS'}

def audit(root,policy=None,baseline=None):
    policy=policy or {'required_files':[],'required_external': ['PTSA-original','instalacao-limpa','testes-funcionais']}
    snap=snapshot(root); rows=[]; diff=None
    rows.append(result('inventario','VIGILÂNCIA','PASS' if snap['complete'] and snap['files'] else 'ERROR',f"{len(snap['files'])} arquivos; {len(snap['issues'])} limitações"))
    bad=[r['path'] for r in snap['syntax'] if r['status']=='FAIL']
    rows.append(result('sintaxe','VIGILÂNCIA','FAIL' if bad else ('PASS' if snap['syntax'] and snap['complete'] else 'NOT_RUN'),{'analisados':len(snap['syntax']),'falhas':bad},bool(policy.get('require_syntax',True))))
    missing=[p for p in policy.get('required_files',[]) if p not in snap['files']]
    rows.append(result('arquivos-obrigatorios','INTEGRIDADE','FAIL' if missing else ('PASS' if policy.get('required_files') else 'NOT_RUN'),{'ausentes':missing},bool(policy.get('required_files'))))
    if baseline is not None:
        diff=compare(baseline,snap)
        rows.append(result('regressao-arquivos','INTEGRIDADE','ERROR' if not diff['complete'] else ('FAIL' if diff['removed'] else 'PASS'),diff))
    else: rows.append(result('regressao-arquivos','INTEGRIDADE','NOT_RUN','Sem baseline aprovada',True))
    rows.append(result('estresse-projeto','RESISTÊNCIA','NOT_RUN','Necessita adaptador específico',True))
    for name in dict.fromkeys(policy.get('required_external',[])):
        rows.append(result('externo:'+str(name),'INTEGRIDADE','NOT_RUN','Sem executor/evidência verificada'))
    return {'schema':1,'id':uuid.uuid4().hex,'created':now(),'project':str(Path(root).resolve()),'status':gate(rows),'results':rows,'snapshot':snap,'diff':diff,'policy':policy}

class Store:
    def __init__(self,home):
        self.home=Path(home); self.home.mkdir(parents=True,exist_ok=True); self.db=self.home/'history.sqlite3'
        with sqlite3.connect(self.db) as c:
            c.execute('CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, created TEXT, project TEXT, status TEXT, report TEXT)')
            c.execute('CREATE TABLE IF NOT EXISTS defects(id TEXT PRIMARY KEY, created TEXT, title TEXT, reproduction TEXT, state TEXT)')
    def save(self,report):
        p=self.home/'runs'/report['id']/'report.json'; dump(p,report)
        export_html(report,p.with_suffix('.html'))
        with sqlite3.connect(self.db) as c: c.execute('INSERT INTO runs VALUES(?,?,?,?,?)',(report['id'],report['created'],report['project'],report['status'],str(p)))
        return p
    def history(self):
        with sqlite3.connect(self.db) as c: return c.execute('SELECT created,project,status,report FROM runs ORDER BY created DESC').fetchall()
    def defect(self,title,reproduction):
        if not title.strip() or not reproduction.strip(): raise ValueError('Título e reprodução obrigatórios')
        id=uuid.uuid4().hex
        with sqlite3.connect(self.db) as c: c.execute('INSERT INTO defects VALUES(?,?,?,?,?)',(id,now(),title,reproduction,'ABERTO'))
        return id
    def defects(self):
        with sqlite3.connect(self.db) as c: return c.execute('SELECT id,title,reproduction,state FROM defects ORDER BY created DESC').fetchall()

def export_html(report,path):
    esc=lambda x:html.escape(str(x)); rows=''.join(f"<tr><td>{esc(r['head'])}</td><td>{esc(r['id'])}</td><td>{esc(r['status'])}</td><td>{esc(r['detail'])}</td></tr>" for r in report['results'])
    Path(path).write_text(f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>CERBERUS | Evidências</title><style>body{{background:#101621;color:#e7eef6;font:16px system-ui;margin:5vw}}h1{{color:#f3bc63}}table{{border-collapse:collapse;width:100%}}td,th{{padding:12px;border-bottom:1px solid #405066;text-align:left}}td{{overflow-wrap:anywhere}}</style><h1>CERBERUS / {esc(report['status'])}</h1><p>{esc(report['project'])} · {esc(report['created'])}</p><p>Escopo: análise estática local; não certifica funcionamento nem segurança.</p><table><tr><th>Motor</th><th>Controle</th><th>Estado</th><th>Evidência</th></tr>{rows}</table></html>''',encoding='utf-8')
