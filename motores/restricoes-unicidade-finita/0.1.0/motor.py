"""Pure bounded finite all-different constraint solver with uniqueness certification."""
def executar(entrada,parametros=None):
    def invalid(reason): return {"erro":reason,"resultado":{"estado":"entrada_invalida","motivo":reason,"solucoes":[],"busca_completa":False}}
    if not isinstance(entrada,dict) or set(entrada)!={"dados"} or not isinstance(entrada["dados"],dict): return invalid("dados")
    d=entrada["dados"]
    if not set(d)<= {"dominios","grupos","orcamento"}: return invalid("campo_desconhecido")
    dom=d.get("dominios"); groups=d.get("grupos",[]); budget=d.get("orcamento",2000)
    def token(x): return isinstance(x,str) and bool(x.strip()) and x==x.strip() and len(x)<=64
    if not isinstance(dom,dict) or not 1<=len(dom)<=16 or not all(token(k) for k in dom): return invalid("variaveis")
    if not isinstance(budget,int) or isinstance(budget,bool) or not 1<=budget<=5000: return invalid("orcamento")
    for k,vals in dom.items():
        if not isinstance(vals,list) or len(vals)>12 or not all(token(v) for v in vals) or len(set(vals))!=len(vals): return invalid("dominio")
    if not isinstance(groups,list) or len(groups)>24: return invalid("grupos")
    gset=set()
    for g in groups:
        if not isinstance(g,list) or not 2<=len(g)<=16 or not all(token(v) and v in dom for v in g) or len(set(g))!=len(g): return invalid("grupo")
        gset.add(tuple(sorted(g)))
    groups=sorted(gset); sols=[]; visited=0; truncated=False; prunes=0
    degree={k:sum(k in g for g in groups) for k in dom}
    def matching(dd,g):
        # Existence of local all-different matching (augmenting path).
        assign={}
        def augment(k,seen):
            for value in sorted(dd[k]):
                if value in seen: continue
                seen.add(value)
                if value not in assign or augment(assign[value],seen):
                    assign[value]=k; return True
            return False
        return all(augment(k,set()) for k in sorted(g,key=lambda k:(len(dd[k]),k)))
    def propagate(dd):
        if any(not v for v in dd.values()): return False
        changed=True
        while changed:
            changed=False
            for g in groups:
                singles=[next(iter(dd[k])) for k in g if len(dd[k])==1]
                if len(singles)!=len(set(singles)): return False
                used=set(singles)
                for k in g:
                    if len(dd[k])>1:
                        keep=dd[k]-used
                        if not keep: return False
                        if len(keep)!=len(dd[k]): dd[k]=keep; changed=True
                if not matching(dd,g): return False
        return True
    def search(dd):
        nonlocal visited,truncated,prunes
        if len(sols)>=2: return
        if visited>=budget: truncated=True; return
        visited+=1
        if not propagate(dd): prunes+=1; return
        opens=[k for k in dd if len(dd[k])>1]
        if not opens:
            sols.append({k:next(iter(dd[k])) for k in sorted(dd)}); return
        k=min(opens,key=lambda x:(len(dd[x]),-degree[x],x))
        for value in sorted(dd[k]):
            if len(sols)>=2 or truncated: break
            branch={k0:set(vals) for k0,vals in dd.items()}; branch[k]={value}; search(branch)
    search({k:set(v) for k,v in dom.items()})
    state="multipla" if len(sols)>=2 else "inconclusiva" if truncated else "unica" if len(sols)==1 else "impossivel"
    return {"resultado":{"estado":state,"solucoes":sols,"busca_completa":not truncated and len(sols)<2,"nos_visitados":visited,"ramos_podados":prunes,"limite_atingido":truncated,"executou":False}}
