"""MOTRIZ proof-triage experiment: in-memory neural challenger, never auto-applied."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from contextlib import closing
from .mlp_reference import DynamicMLPReference

SAFE=frozenset({"nexsql","mnemos","origami","studio games","studio-games","foton","orfeu",
                "fabrica de receitas","fábrica de receitas","arquiteto infinity","-arquiteto-infinity"})

def extrair(db):
    """Read only historical proof verdict and complexity proxies known by the proof date."""
    rows=db.execute("""SELECT p.aprovado,m.programa,p.slug,p.versao,p.quando,v.criado,
         (SELECT count(*) FROM versoes vv WHERE vv.slug=p.slug AND vv.criado<=p.quando)
         FROM provas p JOIN motores m ON m.slug=p.slug
         JOIN versoes v ON v.slug=p.slug AND v.versao=p.versao
         ORDER BY p.quando,p.id""")
    out=[];seen=set()
    for y,group,slug,version,when,created,n in rows:
        if type(y) is not int or y not in (0,1) or not isinstance(group,str) or group.casefold() not in SAFE:
            continue
        if not all(type(x) in (int,float) and math.isfinite(x) for x in (when,created,n)) or when<created or n<1:
            continue
        key=slug,version
        if key in seen:continue
        seen.add(key)
        out.append((group.casefold(),{"idade":min(1.,math.log1p((when-created)/3600)/8),
                                     "versoes":min(1.,math.log1p(n)/4)},y))
    return out

def avaliar(rows):
    all_groups={r[0] for r in rows}
    ordered=sorted(all_groups,key=lambda g:hashlib.sha256(g.encode()).digest())
    hold=set(ordered[:max(1,len(ordered)//3)])
    train=[r for r in rows if r[0] not in hold];test=[r for r in rows if r[0] in hold]
    summary={"amostras":len(rows),"grupos":len(ordered),"positivos":sum(y for _,_,y in rows),
             "treino":len(train),"reserva":len(test),"autoridade":"regra nativa","promovido":False}
    def valid(xs,k,g):
        return len({a for a,_,_ in xs})>=g and min(sum(y==label for _,_,y in xs) for label in (0,1))>=k
    if not valid(train,12,4) or not valid(test,4,2):
        return dict(summary,estado="abstencao_amostra_ou_classes",atualizacoes=0)
    prev=(sum(y for _,_,y in train)+1)/(len(train)+2)
    def perfil(x):
        return x["idade"]>=.50,x["versoes"]>=.50
    def baseline(x):
        pool=[y for _,f,y in train if perfil(f)==perfil(x)]
        return (sum(pool)+2*prev)/(len(pool)+2)
    m=DynamicMLPReference()
    for epoch in range(12):
        for _,x,y in train:m.learn(x,y)
    mse=lambda pairs:sum((p-y)**2 for p,y in pairs)/len(pairs)
    return dict(summary,estado="avaliado_sombra",atualizacoes=m.updates,largura=m.n,expansoes=len(m.growth),
                brier_empirico=mse([(baseline(x),y) for _,x,y in test]),
                brier_neural=mse([(m.probability(x),y) for _,x,y in test]))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("backup",type=Path,help="Cópia SQLite do MOTRIZ; consulta somente leitura.")
    p.add_argument("--experimental",action="store_true",required=True)
    a=p.parse_args()
    if not a.backup.is_file() or a.backup.is_symlink():p.error("Aponte uma cópia local do banco.")
    with closing(sqlite3.connect(a.backup.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("pragma query_only=on")
        verdict=avaliar(extrair(db))
    print(json.dumps(verdict,sort_keys=True))
if __name__=="__main__":cli()
