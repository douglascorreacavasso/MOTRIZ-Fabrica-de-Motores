"""MOTRIZ candidate planning review API. Never constructs/executes generated code.
Only three explicit, previously reviewed registered source candidates may run.
"""
from pathlib import Path
import hashlib,json,math,re
from collections import defaultdict
from motriz import contrato as C
SLUGS=('diafragma','metron','integrador-das-quatro-fabricas')
VERSIONS={'diafragma':'0.1.0','metron':'0.1.2','integrador-das-quatro-fabricas':'0.1.0'}
EDGES=[['diafragma','metron'],['metron','integrador-das-quatro-fabricas']]
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode())
def order(ids,edges):
    if not isinstance(ids,list) or not 2<=len(ids)<=32 or any(type(k) is not str or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}',k) for k in ids) or len(set(ids))!=len(ids):raise ValueError('invalid node ids')
    if not isinstance(edges,list) or len(edges)>64:raise ValueError('invalid edges')
    adj={k:set() for k in ids};ind={k:0 for k in ids}
    for edge in edges:
        if not isinstance(edge,list) or len(edge)!=2 or any(type(k) is not str or k not in adj for k in edge):raise ValueError('orphan edge')
        a,b=edge
        if b in adj[a] or a==b:raise ValueError('duplicate/self edge')
        adj[a].add(b);ind[b]+=1
    ready=sorted(k for k in ids if ind[k]==0);result=[]
    while ready:
        # The legacy planner linearizes a graph; reject ambiguous/concurrent branches rather than invent semantics.
        if len(ready)!=1:raise ValueError('ambiguous order')
        k=ready.pop();result.append(k)
        for b in sorted(adj[k]):
            ind[b]-=1
            if ind[b]==0:ready.append(b)
    if len(result)!=len(ids):raise ValueError('cycle')
    return result
def denied(state,reason,completed=()):
    return {'state':state,'reason':reason,'completed':list(completed),'activated':False,'homologated':False,'generated_code_executed':False,'manifest':None}
def catalog_ready(f,pins,versions):
    if versions!=VERSIONS or set(pins)!=set(SLUGS):raise ValueError('unapproved version or missing pin')
    got={q['slug']:q for q in f.motores()}
    paths={}
    for sl in SLUGS:
        if sl not in got or got[sl]['versao_ativa'] is not None:raise ValueError('missing or active prereq')
        v,path=f.versao_pasta(sl,versions[sl]);p=Path(path).resolve()
        if Path(f.raiz).resolve() not in p.parents:raise ValueError('outside isolated profile')
        status=f.b.q('select estado from versoes where slug=? and versao=?',(sl,v))
        proofs=f.b.q('select aprovado from provas where slug=? and versao=? order by id desc limit 1',(sl,v))
        if v!=versions[sl] or len(status)!=1 or status[0]['estado']!='candidata' or not proofs or not proofs[0]['aprovado']:raise ValueError('unproven candidate version')
        expected=pins[sl]
        if not isinstance(expected,dict) or 'motor.py' not in expected or 'motor.json' not in expected:raise ValueError('incomplete pin')
        actual={x.name:sha(x.read_bytes()) for x in p.iterdir() if x.is_file() and x.suffix in ('.py','.json')}
        if actual!=expected:raise ValueError('source pin mismatch')
        paths[sl]=str(p)
    return paths
def call(path,e,p):
    a=C.rodar(path,[{'entrada':e,'parametros':p}])
    row=a.get('resultados',[{}])[0]
    if not row.get('ok'):raise ValueError('guard execution failed')
    r=row.get('saida')
    if not isinstance(r,dict) or r.get('erro'):raise ValueError('candidate rejected input')
    return r
def review(f,pins,request):
    completed=[]
    if not isinstance(request,dict) or set(request)!={'descricao','fluxograma','versions','requires_edges','task'}:return denied('abstain_request','schema')
    try:
        d=request['descricao'];fl=request['fluxograma']
        if d!='entrada estatistica' or not isinstance(fl,dict) or set(fl)!={'nos','arestas'} or not isinstance(fl['nos'],list) or any(not isinstance(n,dict) or set(n)!={'id','rotulo'} for n in fl['nos']):raise ValueError('restricted numeric preview schema')
        seq=order([n['id'] for n in fl['nos']],fl['arestas']);by={n['id']:n['rotulo'] for n in fl['nos']}
        if [by[s] for s in seq]!=['entrada','estatistica']:raise ValueError('unknown or unsupported stages')
        prereqs=order(list(request['versions']),request['requires_edges'])
        if prereqs!=list(SLUGS) or request['requires_edges']!=EDGES:raise ValueError('unsupported dependency order')
    except (ValueError,TypeError,KeyError):return denied('abstain_graph','invalid, cyclic, ambiguous or unsupported workflow')
    try:paths=catalog_ready(f,pins,request['versions'])
    except (ValueError,TypeError,KeyError,IndexError,OSError):return denied('abstain_catalog','absent/unapproved/stale dependency')
    # Real API returns code text only; never compile, save or run it.
    preview=f.planejar(request['descricao'],request['fluxograma'])
    steps=[x.get('bloco') for x in preview.get('etapas',[])]
    if steps!=['entrada','estatistica'] or preview.get('avisos') or not isinstance(preview.get('codigo'),str):return denied('abstain_preview','planner contract changed')
    task=request['task']
    try:
        if not isinstance(task,dict) or task.get('schema')!='motriz.review.synthetic/1' or not isinstance(task.get('rows'),list) or not 9<=len(task['rows'])<=192:raise ValueError('math task')
        rows=[];train=[]
        for r in task['rows']:
            x=r['x']
            if not isinstance(x,list) or len(x)!=1 or type(x[0]) not in (int,float) or not math.isfinite(x[0]) or abs(x[0])>1e6:raise ValueError('bounded univariate numeric review')
            n=float(x[0]) if x[0]!=0 else 0.
            rows.append({k:r[k] for k in ('id','grupo','tempo','particao')}|{'fingerprint':sha(json.dumps([n],separators=(',',':'),allow_nan=False).encode())})
            if r['particao']=='treino':train.append(n)
        split=call(paths['diafragma'],{'modo':'auditar','registros':rows,'cortes':task['cuts']},{'minimo':3})
        completed.append('diafragma')
        if not split['resultado']['auditoria']['aprovado']:return denied('abstain_split','DIAFRAGMA rejected split',completed)
        summary=call(paths['metron'],{'tipo':'numeros','dado':train},{})
        completed.append('metron')
        # Validate the actual legacy numeric measurement independently; not a generated computation.
        if summary['medidas']['n']!=len(train) or abs(summary['medidas']['media']-sum(train)/len(train))>1e-6:raise ValueError('numeric summary mismatch')
        k=SLUGS[-1];r=call(paths[k],task,{})
        completed.append(k)
        if r.get('state')!='review_candidate':return denied(r.get('state','abstain_review'),'independent review not positive',completed)
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,ZeroDivisionError):return denied('abstain_review','invalid or failed registered review',completed)
    # Manifest holds source pins and a digest of the unexecuted preview, NOT generated code.
    # This is an advisory review receipt for the synthetic task, not a runnable program.
    manifest={'schema':'motriz.proposal.review/1','preview_steps':steps,'preview_sha256':sha(preview['codigo'].encode()),'task_sha256':digest(task),'prerequisites':[{'slug':s,'version':VERSIONS[s],'source_manifest_sha256':digest(pins[s])} for s in prereqs],'evidence':{'split':split['resultado']['auditoria'],'summary':summary['medidas'],'review_scores':r['scores']},'rollback':'discard_manifest_no_catalog_write','executable_created':False,'activated':False,'homologated':False}
    return {'state':'candidate_manifest','completed':completed,'manifest':manifest,'manifest_sha256':digest(manifest),'activated':False,'homologated':False,'generated_code_executed':False}
