"""Peças de fabricametacognic-fabrica: graph_profile."""
from __future__ import annotations

from collections import Counter

def graph_profile(obj):
    nodes=obj.get('nodes',obj.get('nos')); edges=obj.get('edges',obj.get('arestas',obj.get('links')))
    if not isinstance(nodes,list) or not isinstance(edges,list): raise ValueError('Grafo requer listas nodes/edges')
    ids=[str(n.get('id')) if isinstance(n,dict) and 'id' in n else str(n) if isinstance(n,(str,int)) else None for n in nodes]
    if None in ids: raise ValueError('Nó sem id')
    typed={}
    for n,i in zip(nodes,ids):
        raw=n.get('id') if isinstance(n,dict) else n
        if type(raw) not in (str,int) or (isinstance(raw,str) and not raw.strip()): raise ValueError('Identificador inválido')
        if i in typed and typed[i] is not type(raw): raise ValueError('Identificadores ambíguos de tipos diferentes')
        typed[i]=type(raw)
    known=set(ids); degree=Counter(); dangling=0; malformed=0; loops=0; pairs=Counter(); adj={n:set() for n in known}
    for e in edges:
        if not isinstance(e,dict) or not ('source' in e and 'target' in e): malformed+=1; continue
        a,b=str(e['source']),str(e['target']);
        if type(e['source']) not in (str,int) or type(e['target']) not in (str,int) or (a in typed and typed[a] is not type(e['source'])) or (b in typed and typed[b] is not type(e['target'])): malformed+=1; continue
        pairs[(a,b,str(e.get('type','')))]+=1
        if a not in known or b not in known: dangling+=1; continue
        degree[a]+=1; degree[b]+=1; loops+=a==b; adj[a].add(b); adj[b].add(a)
    visited=set(); comp=0
    for n in known:
        if n in visited: continue
        comp+=1; todo=[n];visited.add(n)
        while todo:
            for v in adj[todo.pop()]:
                if v not in visited: visited.add(v);todo.append(v)
    return {'nos':len(ids),'nos_unicos':len(known),'ids_duplicados':len(ids)-len(known),'arestas':len(edges),'arestas_orfas':dangling,'arestas_invalidas':malformed,'lacos':loops,'arestas_repetidas':sum(v-1 for v in pairs.values()),'isolados':len(known-set(degree)),'componentes_fracas':comp,'graus_top':sorted(degree.items(),key=lambda x:(-x[1],x[0]))[:10]}
