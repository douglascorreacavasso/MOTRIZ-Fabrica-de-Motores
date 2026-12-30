"""Native consultive graph import; zero learned weight, no qualification or activation."""
import json,hashlib,pathlib,re
from .fila_experiencias import hashok
TYPES={"experiencia_candidata","recibo_estatico","especializacao","etapa","prioridade"}
REL={"classificado_em","etapa_atual","evidenciado_por","prioridade_revisao"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def import_graph(fab):
    root=pathlib.Path(fab.dir_dados).resolve()/"fila_experiencias";f=root/"grafo-consultivo.json"
    if not f.is_file() or f.resolve()!=f or f.stat().st_size>10000000:raise ValueError("grafo consultivo ausente")
    d=json.loads(f.read_text("utf-8-sig"))
    if d.get("schema")!="motriz-experience-graph/1" or d.get("approved_motors")!=0 or d.get("no_training_weight") is not True:raise ValueError("escopo")
    inns={sha(p):p for p in root.glob("inbox*.json") if p.is_file() and p.resolve()==p}
    hashes=d.get("source_inbox_hashes",[])
    if not hashes or not all(hashok(x) and x in inns for x in hashes):raise ValueError("inbox fonte não verificado")
    records={}
    for h in hashes:
        q=json.loads(inns[h].read_text("utf-8-sig"))
        for e in q.get("records",[]):
            if e.get("authorized") is not True or e.get("protected") is not False:raise ValueError("escopo fonte")
            records[e["sha256"]]=e
    if len(records)!=d.get("metadata_records"):raise ValueError("quantidade")
    nodes=d.get("nodes");edges=d.get("edges")
    if not isinstance(nodes,list) or not isinstance(edges,list) or len(nodes)>10000 or len(edges)>30000:raise ValueError("limites")
    seen={};recids={e["receipt_sha256"] for e in records.values()}
    for n in nodes:
        if set(n)!={"id","tipo","rotulo","scope"} or n["tipo"] not in TYPES or n["scope"]!="consultivo_sem_qualificacao" or not isinstance(n["id"],str) or len(n["id"])>100 or not isinstance(n["rotulo"],str) or len(n["rotulo"])>120 or "/" in n["rotulo"] or "\\" in n["rotulo"]:raise ValueError("nó não sanitizado")
        if n["id"] in seen:raise ValueError("nó repetido")
        if n["tipo"]=="experiencia_candidata" and (not n["id"].startswith("experiencia:") or n["id"].split(":")[1] not in records):raise ValueError("experiência fonte")
        if n["tipo"]=="recibo_estatico" and (not n["id"].startswith("recibo:") or n["id"].split(":")[1] not in recids):raise ValueError("recibo fonte")
        seen[n["id"]]=n
    if sum(n["tipo"]=="experiencia_candidata" for n in nodes)!=len(records):raise ValueError("experiências faltantes")
    edge_ids=set();triples=set()
    for e in edges:
        if set(e)!={"id","de","para","tipo","scope"} or not hashok(e["id"]) or e["de"] not in seen or e["para"] not in seen or e["tipo"] not in REL or e["scope"]!="proveniencia_sem_peso" or e["id"] in edge_ids:raise ValueError("aresta")
        tup=(e["de"],e["para"],e["tipo"])
        if tup in triples:raise ValueError("aresta duplicada")
        edge_ids.add(e["id"]);triples.add(tup)
        if e["tipo"]=="evidenciado_por":
            sid=e["de"].split(":")[1];rid=e["para"].split(":")[1]
            if sid not in records or records[sid]["receipt_sha256"]!=rid:raise ValueError("recibo/experiência divergente")
    b=fab.b;ids={};news=[];nn=ne=0
    for n in nodes:
        kind="mineria_consultiva_"+n["tipo"];label="origem-rip:"+n["id"];data={"label":n["rotulo"],"scope":n["scope"],"approved":False,"training":False}
        rows=b.q("SELECT id,dados,peso FROM nos WHERE tipo=? AND nome=?",(kind,label))
        if rows:
            if len(rows)!=1 or json.loads(rows[0]["dados"])!=data or rows[0]["peso"]!=0:raise ValueError("conflito de grafo existente")
            ids[n["id"]]=rows[0]["id"]
        else:news.append((n["id"],kind,label,data))
    for sid,kind,label,data in news:ids[sid]=b.no(kind,label,data,peso_extra=-1.0);nn+=1
    for e in edges:
        k="etapa_na_tria_origem" if e["tipo"]=="etapa_atual" else e["tipo"]
        a,z=ids[e["de"]],ids[e["para"]]
        rows=b.q("SELECT peso FROM arestas WHERE origem=? AND destino=? AND tipo=?",(a,z,k))
        if rows:
            if rows[0]["peso"]!=0:raise ValueError("aresta com peso prévio")
        else:b.liga(a,z,k,peso=0.0);ne+=1
    return {"nodes_added":nn,"edges_added":ne,"source_sha256":sha(f),"metadata_records":len(records),"approved_motors":0,"training":False,"weight_added":0}
