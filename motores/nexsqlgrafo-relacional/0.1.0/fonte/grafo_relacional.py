"""Grafo derivado de evidências SQL, não de restrições declaradas do banco."""
import re,json,hashlib
from collections import defaultdict,deque
NAME=re.compile(r'[A-Za-z_][A-Za-z0-9_$]*\Z')
def ident(s):return isinstance(s,str) and bool(NAME.fullmatch(s))
def table(s):return isinstance(s,str) and len(s)<=300 and all(map(ident,s.split('.')))
def build(rows):
    nodes=set();edges={};legacy=0;skipped=0;reports=[]
    for i,r,o,n,d in rows:
        data=json.loads(d);plan=data.get('plano',{})
        for t in plan.get('testes',[]):
            if t.get('kind')!='cardinalidade':continue
            for ev in data.get('evidencias',[]):
                if ev.get('id')==t.get('id') and ev.get('status')=='recebido' and isinstance(ev.get('cardinalidade'),dict):
                    reports.append((t,ev,{'id':i,'rev':r,'data':o,'titulo':n,'recebido':ev.get('recebido')}))
        if 'relacoes' not in plan:legacy+=1;continue
        for e in plan['relacoes']:
            a,b,ps=e.get('esquerda'),e.get('direita'),e.get('pares')
            if not table(a) or not table(b) or a==b or not isinstance(ps,list) or not ps or not all(isinstance(p,list) and len(p)==2 and all(map(ident,p)) for p in ps):skipped+=1;continue
            if a>b:a,b=b,a;ps=[p[::-1] for p in ps]
            ps=sorted(set(map(tuple,ps)))
            if len({p[0] for p in ps})!=len(ps) or len({p[1] for p in ps})!=len(ps):skipped+=1;continue
            key=(a,b,tuple(ps));nodes.update([a,b]);edge=edges.setdefault(key,{'id':hashlib.sha256(json.dumps(key).encode()).hexdigest()[:24],'a':a,'b':b,'pares':ps,'observacoes':[],'estado':'observada em SQL (não validada no banco)'})
            edge['observacoes'].append({'id':i,'rev':r,'data':o,'titulo':n,'juncao':e.get('juncao'),'esquerda':e.get('esquerda'),'direita':e.get('direita'),'escopo':e.get('escopo'),'linhagem':e.get('linhagem',[]),'derivada':bool(e.get('derivada')),'metadata':bool(e.get('metadata')),'constraint':e.get('constraint')})
    for e in edges.values():
        if any(o.get('metadata') for o in e['observacoes']):e['estado']='FK declarada no catálogo importado (integridade não testada)'
        probe=cardinality_probe(e)
        e['perfis']=[{**meta,'perfil':ev['cardinalidade']} for t,ev,meta in reports if t.get('relacao')==e['id'] and t.get('sql')==probe['sql']]
    return {'nodes':sorted(nodes),'edges':list(edges.values()),'legacy':legacy,'skipped':skipped}
def probes(e):
    a,b,ps=e['a'],e['b'],e['pares'];out=[]
    for side,(src,dst,pairs) in enumerate(((a,b,ps),(b,a,[(y,x) for x,y in ps]))):
        cols=', '.join('S.'+x for x,y in pairs); nonnull=' AND '.join('S.'+x+' IS NOT NULL' for x,y in pairs);eq=' AND '.join('S.'+x+' = T.'+y for x,y in pairs)
        for k,title,sql in [('duplicidade','Chaves repetidas não nulas',f'SELECT {cols}, COUNT(*) AS QUANTIDADE FROM {src} S WHERE {nonnull} GROUP BY {cols} HAVING COUNT(*) > 1'),('ausencia','Linhas sem correspondência (chave não nula)',f'SELECT COUNT(*) AS QUANTIDADE FROM {src} S WHERE {nonnull} AND NOT EXISTS (SELECT 1 FROM {dst} T WHERE {eq})'),('nulos','Linhas com chave incompleta',f'SELECT COUNT(*) AS QUANTIDADE FROM {src} S WHERE NOT ({nonnull})'),('total','Total de linhas da fonte',f'SELECT COUNT(*) AS QUANTIDADE FROM {src} S')]:
            out.append({'id':f'grafo_{e["id"]}_{side}_{k}','titulo':f'{title} — {src}','sql':sql,'exp':'Teste de leitura da fonte inteira, sem filtros de negócio ou vigência. Revise custo, permissões e fotografia; não comprova FK nem reproduz a população filtrada de uma subconsulta.','kind':'grafo_duplicados' if k=='duplicidade' else 'grafo_contagem','relacao':e['id']})
    return out

def paths(g,start,end,max_hops=5):
    if start not in g['nodes'] or end not in g['nodes'] or start==end:return {'paths':[],'truncated':False}
    adj=defaultdict(list)
    for e in g['edges']:
        adj[e['a']].append((e['b'],e));adj[e['b']].append((e['a'],e))
    q=deque([([start],[])]);out=[];expanded=0
    while q and len(out)<5 and expanded<10000:
        ns,es=q.popleft();expanded+=1
        if ns[-1]==end:
            out.append({'nodes':ns,'edges':[e['id'] for e in es]});continue
        if len(es)>=max_hops:continue
        for neighbor,e in adj[ns[-1]]:
            if neighbor not in ns:
                q.append((ns+[neighbor],es+[e]))
                if len(q)>=10000:return {'paths':out,'truncated':True}
    return {'paths':out,'truncated':bool(q)}

# Single-statement bilateral profile. Counts grouped keys instead of materializing
# the potentially much larger raw join. The source population is the whole table.
def cardinality_probe(e):
    a,b,ps=e['a'],e['b'],e['pares']
    def grouped(src,cols):
        return '(SELECT '+', '.join(f'{c} AS K{i}' for i,c in enumerate(cols))+', COUNT(*) AS N FROM '+src+' GROUP BY '+', '.join(cols)+')'
    def side(label,src,dst,pairs):
        s=grouped(src,[x for x,y in pairs]);t=grouped(dst,[y for x,y in pairs]);valid=' AND '.join(f'S.K{i} IS NOT NULL' for i in range(len(pairs)));eq=' AND '.join(f'S.K{i} = T.K{i}' for i in range(len(pairs)))
        matched='T.N IS NOT NULL'
        def total(expr):return f'COALESCE(SUM({expr}), 0)'
        def maximum(cond):return f'COALESCE(MAX(CASE WHEN {cond} THEN S.N ELSE 0 END), 0)'
        metrics=[total('S.N'),total(f'CASE WHEN {valid} THEN 0 ELSE S.N END'),total(f'CASE WHEN {valid} THEN 1 ELSE 0 END'),maximum(valid),total(f'CASE WHEN {matched} THEN S.N ELSE 0 END'),total(f'CASE WHEN {matched} THEN 1 ELSE 0 END'),maximum(matched),total('CAST(S.N AS DECIMAL(38,0)) * COALESCE(T.N, 0)')]
        cols=['TOTAL','NULAS','CHAVES','MAXIMO','LINHAS_CASADAS','CHAVES_CASADAS','MAX_CASADO','PARES']
        return f"SELECT '{label}' AS LADO, "+', '.join(f'{v} AS {c}' for v,c in zip(metrics,cols))+f' FROM {s} S LEFT JOIN {t} T ON {eq}'
    sql=side('A',a,b,ps)+'\nUNION ALL\n'+side('B',b,a,[(y,x) for x,y in ps])
    return {'id':f'card_{e["id"]}','titulo':f'Cardinalidade bilateral — {a} ↔ {b}','sql':sql,'kind':'cardinalidade','relacao':e['id'],'a':a,'b':b,'exp':'Execute uma vez no contexto autorizado e cole as duas linhas A/B completas. A e B seguem a ordem do título. Perfil das tabelas inteiras, sem filtros ou vigências do SELECT original. Revise custo, compatibilidade e consistência da fotografia. Não comprova FK.'}
