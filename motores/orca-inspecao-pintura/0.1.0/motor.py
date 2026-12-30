"""Independent summary of already produced Orca --inspect-paint JSON, read-only."""
CHANNELS={"fuzzy_skin","mmu_segmentation","seam","supports"}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict) or not isinstance(entrada.get("resultado_orca"),dict):return {"erro":"resultado JSON Orca esperado"}
    o=entrada["resultado_orca"];objs=o.get("objects")
    if o.get("frame")!="mesh_local" or not isinstance(objs,list) or not 1<=len(objs)<=100:return {"erro":"frame ou objetos inválidos"}
    total=painted=vols=0;active=set()
    try:
        for obj in objs:
            values=obj["volumes"]
            if not isinstance(values,list) or not 1<=len(values)<=100:raise ValueError()
            for v in values:
                n,m=v["n_facets"],v["painted_facets_total"]
                if type(n) is not int or type(m) is not int or n<0 or not 0<=m<=n:raise ValueError()
                paints=v["paints"]
                if set(paints)!=CHANNELS or any(type(q.get("empty")) is not bool for q in paints.values()):raise ValueError()
                nonempty={k for k,q in paints.items() if not q["empty"]}
                if bool(nonempty)!=bool(m):raise ValueError()
                active.update(nonempty);total+=n;painted+=m;vols+=1
        summary=o["summary"]
        if summary["objects"]!=len(objs) or summary["volumes"]!=vols or summary["painted_facets_total"]!=painted:raise ValueError()
    except (KeyError,TypeError,ValueError,AttributeError):return {"erro":"resumo incoerente"}
    return {"objetos":len(objs),"volumes":vols,"facetas":total,"facetas_pintadas":painted,"canais_nao_vazios":sorted(active),
            "validacao_fisica":False,"permitir_envio":False,"origem":"JSON declarado Orca; não autentica fornecedor por si só"}
