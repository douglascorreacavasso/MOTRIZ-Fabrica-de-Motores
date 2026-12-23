"""Four existing factory components + N0 leakage audit. Advisory math only."""
import json,math,hashlib
import numpy as np
from collections import defaultdict
from rules_pure import identidade,grafo_validado
from formula_pure import names_ok,evaluate,metrics
from p_v31 import conformidade
from meta_pure import tokens
from diafragma import executar as split_audit
FIELDS={'schema','nodes','edges','names','rows','cuts','expression','expected_steps','observed_steps','label'}
def denied(state,reason):
    return {'state':state,'reason':reason,'activated':False,'homologated':False,'code_generated':False}
def digest_x(v):
    # Numeric canonical identity, +0/-0 equal, excludes target; group repeats and duplicated features both checked.
    a=[float(x) if float(x)!=0 else 0.0 for x in v]
    return hashlib.sha256(json.dumps(a,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def review_graph(nodes,edges):
    if not isinstance(nodes,list) or not 2<=len(nodes)<=32 or not isinstance(edges,list) or not 1<=len(edges)<=64:return False
    if any(not isinstance(n,dict) or type(n.get('id')) not in (str,int) or len(str(n['id']))>80 for n in nodes):return False
    stats,valid=grafo_validado(nodes,edges)
    if any(stats[k] for k in ('nos_invalidos','ids_ambiguos','arestas_invalidas')):return False
    ids={identidade(n['id']) for n in nodes};succ={i:set() for i in ids};pred={i:set() for i in ids}
    for q in valid:
        a,b=q['source'],q['target']
        if a==b or b in succ[a]:return False
        succ[a].add(b);pred[b].add(a)
    sources=[a for a in ids if not pred[a]];sinks=[a for a in ids if not succ[a]]
    if len(sources)!=1 or len(sinks)!=1:return False
    pending=list(sources);seen=set();counts={a:len(pred[a]) for a in ids}
    while pending:
        a=pending.pop();seen.add(a)
        for b in succ[a]:
            counts[b]-=1
            if counts[b]==0:pending.append(b)
    return seen==ids
def executar(e,p=None):
    if not isinstance(e,dict) or set(e)!=FIELDS or e.get('schema')!='motriz.review.synthetic/1':return {'erro':'restricted synthetic math review schema'}
    if not review_graph(e['nodes'],e['edges']):return denied('abstain_graph','invalid, disconnected or cyclic graph')
    try:
        names_ok(e['names'])
        rows=e['rows'];label=e['label'];parts={'treino':[],'validacao':[],'teste':[]}
        if not isinstance(rows,list) or not 9<=len(rows)<=192 or not isinstance(label,str) or not 1<=len(label)<=256 or not tokens(label):raise ValueError('fixture fields')
        aud=[]
        for r in rows:
            if not isinstance(r,dict) or set(r)!={'id','grupo','tempo','particao','x','target'} or r['particao'] not in parts:raise ValueError('row')
            x=r['x'];y=r['target']
            if not isinstance(x,list) or len(x)!=len(e['names']) or any(type(z) not in (float,int) or not math.isfinite(z) or abs(z)>1e6 for z in x+[y]):raise ValueError('finite bounded numbers')
            parts[r['particao']].append((x,y))
            aud.append({k:r[k] for k in ('id','grupo','tempo','particao')}|{'fingerprint':digest_x(x)})
        audit=split_audit({'modo':'auditar','registros':aud,'cortes':e['cuts']},{'minimo':3})
        if audit.get('erro') or not audit.get('resultado',{}).get('auditoria',{}).get('aprovado'):return denied('abstain_split','crossed or insufficient data partition')
        # The selected source implements a numeric AST interpreter. No exec/eval of proposed program text.
        scores={}
        for k,data in parts.items():
            X=np.asarray([x for x,y in data],float);y=[y for x,y in data]
            if len({digest_x(x) for x,_ in data})<3:return denied('abstain_split','three distinct inputs required per partition')
            pred=evaluate(e['expression'],e['names'],X);scores[k]=metrics(pred,y)
        if any(s['invalidos'] for s in scores.values()):return denied('abstain_formula','nonfinite formula')
        seq=conformidade({'variantes':[e['expected_steps']],'observado':e['observed_steps']})
        state='review_candidate' if all(s['acerto']==1 for s in scores.values()) and seq['conforme'] else 'review_failure'
        return {'state':state,'scores':scores,'recipe_distance':seq['distancia'],'terms':tokens(label),'split_audit':audit['resultado']['auditoria'],'activated':False,'homologated':False,'code_generated':False,'scope':'numeric synthetic review, not program generation or semantic metacognition'}
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):return denied('abstain_formula','invalid formula or task')
