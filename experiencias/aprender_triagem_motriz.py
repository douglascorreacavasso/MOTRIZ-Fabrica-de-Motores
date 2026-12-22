"""MOTRIZ: learns which imported adapters warrant invalid-input review first.
Only reads existing proof metadata; no motor execution, mutation or approval.
"""
import argparse, hashlib, json, math
from pathlib import Path

GATE="Dados inválidos e vazios"

def contracts(seed):
    models={x["slug"]:x for x in seed["motores"]}
    versions={(x["slug"],x["versao"]):x for x in seed["versoes"]}
    graph={json.loads(x["dados"] or "{}").get("slug"):x["id"]
           for x in seed["nos"] if x["tipo"]=="motor"}
    latest={}
    for p in seed["provas"]:
        key=(p["slug"],p["versao"])
        if key not in latest or latest[key]["quando"]<p["quando"]:latest[key]=p
    for (slug,ver),p in sorted(latest.items()):
        m=models.get(slug,{}); v=versions.get((slug,ver),{})
        c=json.loads(v.get("contrato","{}")); path=c.get("arquivo_original","").replace("\\","/").lower()
        if m.get("origem")!="extraido" or not m.get("programa") or not path:continue
        if "/detectar.py" in path and "instalador/" in path:continue
        if any(w in slug for w in ("baixarvideos","spyware","hacker")):continue
        status=next((x["ok"] for x in json.loads(p["resultado"]).get("provas",[]) if x.get("prova")==GATE),None)
        if type(status) is not bool:continue
        yield dict(programa=m["programa"],clone=(path,c.get("funcao_principal")),slug=slug,versao=ver,
                   no=graph.get(slug),prova=p["id"],y=int(not status),x=features(c))

def features(c):
    args=c.get("entradas",[])
    return [1.0,float(any(p.get("tipo","qualquer")=="qualquer" for p in args)),
            min(4,len(args))/4,
            float(any(p.get("tipo") in {"lista","lista_numeros","objeto"} for p in args))]

def probability(w,x):return 1/(1+math.exp(-math.fsum(a*b for a,b in zip(w,x))))
def fit(train):
    w=[0.0]*len(train[0]["x"])
    for _ in range(400):
        err=[probability(w,r["x"])-r["y"] for r in train]
        w=[v-.45*(math.fsum(e*r["x"][i] for e,r in zip(err,train))/len(train)+(0 if not i else .025*v)) for i,v in enumerate(w)]
    return w

def evaluate(rows):
    # Combine whole-project and duplicate source + function exclusions.
    pred=[]
    for r in rows:
        train=[t for t in rows if t["programa"]!=r["programa"] and t["clone"]!=r["clone"]]
        assert not set(t["programa"] for t in train)&{r["programa"]}
        assert r["clone"] not in {t["clone"] for t in train}
        if len({t["y"] for t in train})<2: continue
        p=probability(fit(train),r["x"]); base=sum(t["y"] for t in train)/len(train)
        pred.append(dict(slug=r["slug"],versao=r["versao"],prova=r["prova"],no_grafo=r["no"],treino_n=len(train),
                         falha=bool(r["y"]),modelo=p,base=base,heuristica=float(r["x"][1]==1 and r["x"][2]<=.25)))
    return pred

def summarize(pred,k):
    split={name:sum(1 for r in pred if (r[k]>=.5)==selected and r["falha"]==truth)
           for name,selected,truth in (("tp",1,1),("tn",0,0),("fp",1,0),("fn",0,1))}
    loss=math.fsum((r[k]-r["falha"])**2 for r in pred)/len(pred)
    return dict(**split,acuracia=(split["tp"]+split["tn"])/len(pred),brier=loss)

def run(path):
    raw=Path(path).read_bytes();seed=json.loads(raw); rows=list(contracts(seed));pred=evaluate(rows)
    assert len(pred)>=10 and {r["falha"] for r in pred}=={True,False}
    m,b=summarize(pred,"modelo"),summarize(pred,"base")
    return dict(seed_sha256=hashlib.sha256(raw).hexdigest(),linhas=len(rows),avaliadas=len(pred),
                projetos=len({r["programa"] for r in rows}),com_no_grafo=sum(r["no"] is not None for r in rows),
                avaliacao="um projeto fora, removendo também cópias com o mesmo caminho original e função",
                objetivo=GATE,origem="resultado gravado no Banco de Provas, revisão histórica; não generaliza a contratos não ensaiados",
                baseline=b,heuristica_qualquer_entrada_unica=summarize(pred,"heuristica"),aprendizado=m,manter_em_laboratorio=True,por_caso=pred)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("base");a=p.parse_args()
    print(json.dumps(run(a.base),ensure_ascii=False,allow_nan=False,indent=2))
