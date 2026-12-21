"""Offline scoped checks. Never runs imported programs or contacts remote endpoints."""
from pathlib import Path
import importlib.util, math, sqlite3, stat, uuid, zipfile, re
from .core import strict_json, sha, now, result, gate, snapshot, compare

LIMIT=16*1024*1024

def file_bytes(path,limit=LIMIT):
    p=Path(path)
    if p.is_symlink() or not stat.S_ISREG(p.lstat().st_mode): raise ValueError('Arquivo regular obrigatório')
    with p.open('rb') as f: b=f.read(limit+1)
    if len(b)>limit: raise ValueError('Limite de leitura excedido')
    return b

def document(path): return strict_json(file_bytes(path))
def row(id,ok,detail,head='INTEGRIDADE'):
    return result(id,head,'PASS' if ok else 'FAIL',detail)
def pending(id,detail,head='INTEGRIDADE'):
    return result(id,head,'NOT_RUN',detail)
def report(action,values,rows,details=None):
    return dict(schema=1,id=uuid.uuid4().hex,created=now(),project=str(values[0]),scope=action,status=gate(rows),results=rows,details=details or {},note='Escopo parcial; não aprova release nem autentica evidência externa.')

def contract(v):
    schema=document(v[0]); instance=document(v[1]); rows=[]
    try:
        import jsonschema
        from referencing import Registry
    except ImportError: return [pending('jsonschema','Dependência opcional ausente')],{}
    def check_refs(x):
        if isinstance(x,dict):
            for k,y in x.items():
                if k in ('$ref','$dynamicRef','$recursiveRef') and (not isinstance(y,str) or not y.startswith('#')): raise ValueError('Referência externa não permitida')
                if k=='$id' and y: raise ValueError('$id não permitido neste perfil local')
                check_refs(y)
        elif isinstance(x,list):
            for y in x: check_refs(y)
    check_refs(schema)
    cls=jsonschema.validators.validator_for(schema); cls.check_schema(schema)
    from itertools import islice
    errors=[{'path':list(e.absolute_path),'validator':e.validator} for e in islice(cls(schema,registry=Registry()).iter_errors(instance),101)]
    rows.append(row('contrato-json-schema',not errors,{'erros':errors[:100],'truncado':len(errors)>100}))
    rows.append(pending('integracao-em-execucao','Consumidor e fornecedor não executados'))
    return rows,{'engine':'jsonschema'}

HTTP={'get','put','post','delete','options','head','patch','trace'}
def openapi(v):
    doc=document(v[0]); rows=[]
    if not isinstance(doc,dict): raise ValueError('Objeto OpenAPI esperado')
    version=doc.get('openapi',''); paths=doc.get('paths'); info=doc.get('info'); errors=[]; ids=set(); n=0
    rows.append(row('estrutura-openapi',isinstance(version,str) and bool(re.fullmatch(r'3\.[01]\.\d+',version)) and isinstance(info,dict) and all(isinstance(info.get(k),str) and info[k].strip() for k in ('title','version')) and isinstance(paths,dict),{'versao':version,'perfil':'OpenAPI 3.0/3.1 JSON; subconjunto estrutural'}))
    if isinstance(paths,dict):
        for path,methods in paths.items():
            if not path.startswith('/') or not isinstance(methods,dict): errors.append(f'rota inválida: {path}'); continue
            for method,op in methods.items():
                if method not in HTTP: continue
                n+=1
                if not isinstance(op,dict): errors.append(f'{method} {path}: operação inválida'); continue
                responses=op.get('responses'); oid=op.get('operationId')
                if not isinstance(responses,dict) or not responses: errors.append(f'{method} {path}: respostas ausentes')
                if oid is not None:
                    if not isinstance(oid,str) or not oid or oid in ids: errors.append(f'{method} {path}: operationId inválido ou duplicado')
                    else: ids.add(oid)
    rows.append(row('operacoes-documentadas',n>0 and not errors,{'operacoes':n,'erros':errors[:100]}))
    rows.append(pending('api-em-execucao','Nenhuma chamada HTTP; RESTler/Schemathesis não integrados','VIGILÂNCIA'))
    return rows,{}

def metrics(v):
    d=document(v[0]); limit=float(v[1]); errlimit=float(v[2]); data=d.get('samples') if isinstance(d,dict) else None
    if not isinstance(data,list) or not 1<=len(data)<=100000 or not math.isfinite(limit) or limit<0 or not 0<=errlimit<=100: raise ValueError('Amostras ou limites inválidos')
    lat=[]; errors=0
    for s in data:
        if not isinstance(s,dict) or type(s.get('ok')) is not bool or type(s.get('latency_ms')) not in (float,int): raise ValueError('Amostra inválida')
        x=s['latency_ms']
        if not math.isfinite(x) or x<0: raise ValueError('Latência inválida')
        lat.append(x); errors+=not s['ok']
    lat.sort(); p95=lat[math.ceil(.95*len(lat))-1]; rate=100*errors/len(lat)
    return [row('latencia-p95',p95<=limit,{'p95_ms':p95,'limite_ms':limit},'RESISTÊNCIA'),row('taxa-erros',rate<=errlimit,{'percentual':rate,'limite':errlimit},'RESISTÊNCIA'),pending('carga-verificada','Amostras importadas; origem e execução não verificadas','RESISTÊNCIA')],{'amostras':len(lat),'metodo':'nearest rank'}

def persistence(v):
    p=Path(v[0]); b=file_bytes(p,64*1024*1024)
    if not b.startswith(b'SQLite format 3\x00'): raise ValueError('Banco SQLite esperado')
    # Deserialize independent copy; original and WAL are never opened by SQLite.
    if Path(str(p)+'-wal').exists() or Path(str(p)+'-journal').exists(): raise ValueError('Forneça backup consistente e fechado, sem WAL/journal')
    if not hasattr(sqlite3.Connection,'deserialize'): return [pending('sqlite-integridade','Runtime sem deserialize; Python 3.11+ necessário')],{}
    with sqlite3.connect(':memory:') as c:
        c.deserialize(b); c.execute('PRAGMA trusted_schema=OFF'); c.execute('PRAGMA query_only=ON')
        count=0
        def budget():
            nonlocal count
            count+=1; return int(count>20000)
        c.set_progress_handler(budget,1000)
        check=[x[0] for x in c.execute('PRAGMA integrity_check(20)')]
        fk=c.execute('PRAGMA foreign_key_check').fetchmany(21)
    return [row('sqlite-integridade',check==['ok'],{'resultado':check}),row('sqlite-chaves-estrangeiras',not fk,{'violacoes_detectadas':len(fk),'limite':21}),pending('persistencia-apos-reinicio','Aplicativo alvo não executado')],{'sha256':sha(b)}

def mesh(v):
    try:
        import trimesh, numpy as np
    except ImportError: return [pending('malha','Instale trimesh e numpy no ambiente CERBERUS')],{}
    b=file_bytes(v[0]); vertices=[]; faces=[]
    # Deliberately restricted OBJ triangle profile, no external material or texture loading.
    for line in b.decode('utf-8').splitlines():
        t=line.split('#',1)[0].split()
        if not t: continue
        if t[0]=='v':
            if len(t)!=4: raise ValueError('OBJ: vértice XYZ esperado')
            xyz=[float(x) for x in t[1:]]
            if not all(math.isfinite(x) and abs(x)<=1e12 for x in xyz): raise ValueError('Coordenada inválida')
            vertices.append(xyz)
        elif t[0]=='f':
            if len(t)!=4: raise ValueError('OBJ: apenas faces triangulares')
            idx=[int(x.split('/')[0]) for x in t[1:]]
            if any(x<=0 for x in idx): raise ValueError('OBJ: índices positivos obrigatórios')
            faces.append([x-1 for x in idx])
        if len(vertices)>100000 or len(faces)>100000: raise ValueError('Limite de malha')
    if not vertices or not faces or max(max(f) for f in faces)>=len(vertices): raise ValueError('Malha vazia ou índice fora da faixa')
    m=trimesh.Trimesh(vertices=vertices,faces=faces,process=False); bad=int(np.count_nonzero(m.area_faces<=1e-12)); components=int(trimesh.graph.connected_component_labels(m.face_adjacency,node_count=len(faces)).max()+1)
    expected=int(v[1] or 1)
    if expected<1: raise ValueError('Número de componentes inválido')
    choice=v[2].strip().lower()
    if choice not in ('sim','s','true','1','não','nao','n','false','0'): raise ValueError('Informe sim ou não para malha fechada')
    closed=choice in ('sim','s','true','1')
    rows=[row('faces-nao-degeneradas',bad==0,{'degeneradas':bad},'VIGILÂNCIA'),row('componentes-conectados',components==expected,{'componentes':components,'esperados':expected},'VIGILÂNCIA')]
    if closed: rows.append(row('malha-fechada',bool(m.is_watertight),{'fechada':bool(m.is_watertight)},'VIGILÂNCIA'))
    from .geometry import transverse_crossings
    crossings=transverse_crossings(vertices,faces)
    if crossings['crossings']:
        rows.append(row('cruzamentos-transversais',False,{'pares_faces_base_zero':crossings['crossings'],'pares_testados':crossings['pairs_tested']},'VIGILÂNCIA'))
    elif crossings['truncated']:
        rows.append(pending('cruzamentos-transversais','Amostra limitada; nenhum cruzamento estrito encontrado até o limite','VIGILÂNCIA'))
    else:
        rows.append(row('cruzamentos-transversais',True,{'pares_testados':crossings['pairs_tested'],'escopo':'Sem cruzamento estrito detectado no subconjunto testado; não certifica malha'},'VIGILÂNCIA'))
    rows.append(pending('autointersecoes-e-colisoes','Cobertura parcial: contato, coplanaridade, faces adjacentes e movimento contínuo não certificados','VIGILÂNCIA'))
    return rows,{'engine':'trimesh','vertices':len(vertices),'faces':len(faces),'extensoes':m.extents.tolist(),'sha256':sha(b),'crossing_check':crossings}

def package(v):
    p=Path(v[0]); b=file_bytes(p,128*1024*1024)
    import io
    errors=[]; total=0; seen=set()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        infos=z.infolist()
        if len(infos)>20000: raise ValueError('Limite de entradas ZIP')
        for i in infos:
            n=i.filename.replace('\\','/'); parts=n.rstrip('/').split('/'); key=n.rstrip('/').casefold(); total+=i.file_size
            if n.startswith('/') or any(x in ('','.','..') or ':' in x for x in parts) or key in seen or stat.S_ISLNK(i.external_attr>>16): errors.append(n)
            seen.add(key)
        if total>256*1024*1024: raise ValueError('Limite de descompressão')
        crc=z.testzip() if not errors else None
    return [row('zip-caminhos',bool(infos) and not errors,{'entradas':len(infos),'suspeitas':errors[:100]}),row('zip-crc',crc is None,{'arquivo_com_erro':crc}) if not errors else pending('zip-crc','Não executado: caminhos inválidos'),pending('instalacao-limpa','Somente inspeção do pacote, sem instalação')],{'sha256':sha(b),'bytes_expandidos':total}

def compatibility(v):
    import platform,sys
    d=document(v[0]); expected=d.get('platform'); minimum=d.get('python_min'); modules=d.get('modules',[])
    if not isinstance(expected,str) or not isinstance(minimum,str) or not re.fullmatch(r'\d+\.\d+(\.\d+)?',minimum) or not isinstance(modules,list) or len(modules)>200 or any(not isinstance(m,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',m) for m in modules): raise ValueError('Manifesto de compatibilidade inválido')
    missing=[m for m in modules if importlib.util.find_spec(m) is None]; req=tuple(map(int,minimum.split('.')))
    return [row('sistema-local',platform.system().casefold()==expected.casefold(),{'atual':platform.system(),'esperado':expected}),row('python-local',sys.version_info[:len(req)]>=req,{'atual':platform.python_version(),'minimo':minimum}),row('modulos-local',not missing,{'ausentes':missing}),pending('compatibilidade-alvo','Programa alvo não executado')],{}

def backup(v):
    original=document(v[1]); actual=snapshot(v[0]); diff=compare(original,actual)
    if not diff['complete']: rows=[pending('backup-completo','Inventário incompleto')]
    else: rows=[row('backup-completo',not any(diff[k] for k in ('added','removed','changed')) and bool(actual['files']),diff)]
    rows.append(pending('rollback-executado','Somente conferência do backup; restauração não executada'))
    return rows,{'arquivos':len(actual['files'])}

from .extra_checks import sbom, ai_eval, stability, ptsa_check

VALIDATORS={'sbom':sbom,'ai_eval':ai_eval,'stability':stability,'ptsa_check':ptsa_check,'contract':contract,'openapi':openapi,'metrics':metrics,'persistence':persistence,'mesh':mesh,'package':package,'compatibility':compatibility,'backup':backup}

def validate(action,values):
    rows,details=VALIDATORS[action](values)
    return report(action,values,rows,details)
