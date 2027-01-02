"""Pure, bounded precedence diagnosis. No external actions or trust decisions."""
from collections import deque

def executar(entrada,parametros=None):
    def invalid(reason): return {"erro":reason,"resultado":{"estado":"entrada_invalida","motivo":reason,"prontas":[],"executou":False}}
    if not isinstance(entrada,dict) or set(entrada)!={"dados"} or not isinstance(entrada["dados"],dict): return invalid("dados")
    d=entrada["dados"]
    if not set(d)<= {"tarefas","dependencias","comprovadas","consulta"}: return invalid("campo_desconhecido")
    tasks=d.get("tarefas"); edges=d.get("dependencias",[]); done=d.get("comprovadas",[])
    def token(v): return isinstance(v,str) and bool(v.strip()) and len(v)<=100 and v==v.strip()
    if not isinstance(tasks,list) or not 1<=len(tasks)<=128 or not all(token(t) for t in tasks) or len(set(tasks))!=len(tasks): return invalid("tarefas")
    if not isinstance(edges,list) or len(edges)>1024 or not isinstance(done,list) or len(done)>128: return invalid("limites")
    nodes=set(tasks); adj={n:set() for n in tasks}; pred={n:set() for n in tasks}; ev={}
    for e in edges:
        if not isinstance(e,dict) or set(e)!={"anterior","posterior","evidencia"}: return invalid("dependencia")
        a,b,s=e["anterior"],e["posterior"],e["evidencia"]
        if not all(token(x) for x in (a,b,s)) or a not in nodes or b not in nodes: return invalid("dependencia_referencia")
        if (a,b) in ev and ev[(a,b)]!=s: return invalid("evidencia_divergente")
        adj[a].add(b); pred[b].add(a); ev[a,b]=s
    receipts={}
    for row in done:
        if not isinstance(row,dict) or set(row)!={"tarefa","recibo"} or not token(row["tarefa"]) or not token(row["recibo"]): return invalid("recibo")
        n=row["tarefa"]; r=row["recibo"]
        if n not in nodes or (n in receipts and receipts[n]!=r): return invalid("recibo_referencia")
        receipts[n]=r
    q=d.get("consulta")
    if q is not None and (not isinstance(q,list) or len(q)!=2 or not all(token(x) and x in nodes for x in q) or q[0]==q[1]): return invalid("consulta")
    def path(a,b):
        parents={a:None}; queue=deque([a])
        while queue:
            n=queue.popleft()
            for nxt in sorted(adj[n]):
                if nxt not in parents: parents[nxt]=n; queue.append(nxt)
                if nxt==b:
                    steps=[b]
                    while steps[-1]!=a: steps.append(parents[steps[-1]])
                    steps.reverse()
                    return [{"de":x,"para":y,"evidencia":ev[x,y]} for x,y in zip(steps,steps[1:])]
        return []
    indeg={n:len(pred[n]) for n in tasks}; layer=sorted(n for n in tasks if not indeg[n]); layers=[]; order=[]
    while layer:
        layers.append(layer); order.extend(layer); following=[]
        for n in layer:
            for child in sorted(adj[n]):
                indeg[child]-=1
                if indeg[child]==0: following.append(child)
        layer=sorted(following)
    unresolved=sorted(nodes-set(order))
    # One witness and the nodes on it. Others are explicitly not inferred cyclic.
    cycle=[]
    if unresolved:
        color={}; active=[]; positions={}
        for start in unresolved:
            if color.get(start): continue
            stack=[(start,iter(sorted(adj[start])))]; color[start]=1; active=[start]; positions={start:0}
            while stack and not cycle:
                n,it=stack[-1]
                try: nxt=next(it)
                except StopIteration:
                    color[n]=2; stack.pop(); active.pop(); positions.pop(n,None); continue
                if nxt not in set(unresolved): continue
                if color.get(nxt)==1:
                    cycle=active[positions[nxt]:]+[nxt]; break
                if not color.get(nxt):
                    color[nxt]=1; positions[nxt]=len(active); active.append(nxt); stack.append((nxt,iter(sorted(adj[nxt]))))
            if cycle: break
    valid=set(); rejected=[]
    for n in order:
        if n in receipts:
            if pred[n]<=valid: valid.add(n)
            else: rejected.append(n)
    rejected.extend(n for n in unresolved if n in receipts)
    pending=sorted(nodes-valid)
    # No dispatch in presence of cycle or inconsistent receipt declaration.
    ready=[] if unresolved or rejected else sorted(n for n in pending if pred[n]<=valid)
    result={"estado":"ciclo" if unresolved else "evidencia_inconsistente" if rejected else "consistente",
            "camadas":layers,"ciclo_testemunha":cycle,
            "arestas_ciclo":[{"de":a,"para":b,"evidencia":ev[a,b]} for a,b in zip(cycle,cycle[1:])],
            "fora_da_ordenacao":unresolved,"comprovadas_declaradas_consistentes":sorted(valid),
            "comprovadas_inconsistentes":sorted(rejected),"pendentes":pending,"prontas":ready,
            "faltam":{n:sorted(pred[n]-valid) for n in pending},"recibos_autenticados":False,"executou":False}
    if q:
        a,b=q; ab=path(a,b); ba=path(b,a)
        result["consulta"]={"estado":"contradicao" if ab and ba else "anterior" if ab else "posterior" if ba else "indeterminado","cadeia_ab":ab,"cadeia_ba":ba}
    return {"resultado":result}
