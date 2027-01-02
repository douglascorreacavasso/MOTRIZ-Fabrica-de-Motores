def executar(entrada,parametros=None):
    d=entrada.get("dados") if isinstance(entrada,dict) else None
    if not isinstance(d,dict):return {"erro":"dados"}
    tools,start,ops,mat=[d.get(k) for k in ("ferramentas","inicial","operacoes","tempos")]
    if not isinstance(tools,dict) or not 1<=len(tools)<=12 or not isinstance(start,str) or start not in tools:return {"erro":"ferramentas"}
    if any(not isinstance(k,str) or not k or not isinstance(v,list) or not v or any(not isinstance(x,str) or not x for x in v) for k,v in tools.items()):return {"erro":"capacidade"}
    if not isinstance(ops,list) or not 1<=len(ops)<=32 or any(not isinstance(x,str) or not x for x in ops):return {"erro":"operacoes"}
    if not isinstance(mat,dict) or any(k not in tools or not isinstance(v,dict) or any(h not in tools or type(t) is not int or not 0<=t<=1000000 for h,t in v.items()) for k,v in mat.items()):return {"erro":"tempos"}
    def cost(a,b):return 0 if a==b else mat.get(a,{}).get(b)
    dp={start:(0,())}
    for i,cap in enumerate(ops):
        nxt={}
        for t in sorted(k for k,v in tools.items() if cap in v):
            for last,(c,path) in dp.items():
                w=cost(last,t)
                if w is None:continue
                item=(c+w,path+(t,))
                if t not in nxt or item<nxt[t]:nxt[t]=item
        if not nxt:return {"resultado":{"estado":"inviavel","operacao_index":i,"capacidade":cap}}
        dp=nxt
    value,path=min(dp.values())
    prior=start;changes=[]
    for i,t in enumerate(path):
        if t!=prior:changes.append({"operacao_index":i,"de":prior,"para":t,"tempo":cost(prior,t)})
        prior=t
    return {"resultado":{"estado":"viavel","ferramentas":list(path),"trocas":changes,"tempo_total":value,"escopo":"sequencia_virtual_ordem_fixa"}}