def integer(x,lo=0,hi=1000000):return type(x) is int and lo<=x<=hi
def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    cells=d.get("celulas");jobs=d.get("tarefas")
    if not isinstance(cells,dict) or not 1<=len(cells)<=4 or any(not isinstance(k,str) or not k or not integer(v) for k,v in cells.items()):return {"erro":"celulas"}
    if not isinstance(jobs,list) or not 1<=len(jobs)<=6:return {"erro":"tarefas"}
    ids=set()
    for j in jobs:
        if not isinstance(j,dict) or not isinstance(j.get("id"),str) or not j["id"] or j["id"] in ids:return {"erro":"identidade"}
        ids.add(j["id"]);p=j.get("duracao")
        if not integer(j.get("liberacao")) or not integer(j.get("prazo")) or not isinstance(p,dict) or not p or any(k not in cells or not integer(v,1) for k,v in p.items()):return {"erro":"tempos/compatibilidade"}
    count=0;best=None;bestplan=None
    def step(j,k,free):
        a=max(free[k],j["liberacao"]);b=a+j["duracao"][k]
        return {"id":j["id"],"celula":k,"inicio":a,"fim":b,"atraso":max(0,b-j["prazo"])}
    def score(free,path):
        return (sum(x["atraso"] for x in path),max(x["fim"] for x in path),tuple(x["celula"] for x in path))
    def search(i,free,path):
        nonlocal count,best,bestplan
        if i==len(jobs):
            count+=1;s=score(free,path)
            if best is None or s<best:best,bestplan=s,path[:]
            return
        j=jobs[i]
        for k in sorted(j["duracao"]):
            x=step(j,k,free);n=free.copy();n[k]=x["fim"];search(i+1,n,path+[x])
    search(0,cells.copy(),[])
    free=cells.copy();greedy=[]
    for j in jobs:
        k=min(j["duracao"],key=lambda k:(max(free[k],j["liberacao"])+j["duracao"][k],k))
        x=step(j,k,free);free[k]=x["fim"];greedy.append(x)
    g=score(free,greedy)
    return {"resultado":{"plano":bestplan,"atraso_total":best[0],"makespan":best[1],"atribuicoes_examinadas":count,"guloso":{"atraso_total":g[0],"makespan":g[1]},"escopo":"otimo_enumerado_ordem_fixa"}}