"""Independent verification: graph connectivity via explicit quadratic pairs, no import of engine internals.
Run on synthetic metadata only. Baselines deliberately simple and not substitutes for known group-aware libraries."""
import hashlib, json, random, statistics, time, tracemalloc
from pathlib import Path
from motor import executar

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def rec(i,g,t,f):return {"id":i,"grupo":g,"tempo":t,"fingerprint":sha(f)}
P=("treino","validacao","teste")
def independent(rows, labels, cuts, embargo):
    # Exact pairwise reachability (BFS). No union-find, no engine helpers.
    ids={x["id"]:i for i,x in enumerate(rows)}
    assert len(ids)==len(labels)==len(rows)
    adj=[set() for _ in rows]
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            if a["grupo"]==b["grupo"] or a["fingerprint"]==b["fingerprint"]:
                adj[i].add(j);adj[j].add(i)
    seen=set();bad_components=0
    for i,x in enumerate(rows):
        if i in seen:continue
        todo=[i];sub=set()
        while todo:
            j=todo.pop()
            if j in sub:continue
            sub.add(j);todo.extend(adj[j]-sub)
        seen|=sub
        active={labels[rows[k]["id"]] for k in sub}-{ "descartado"}
        bad_components+=len(active)>1
    temporal=0
    for r in rows:
        p=labels[r["id"]]
        assert p in P+("descartado",)
        if p=="descartado":continue
        t=r["tempo"]
        if cuts[0]-embargo<=t<=cuts[0]+embargo or cuts[1]-embargo<=t<=cuts[1]+embargo:temporal+=1
        elif p=="treino" and t>=cuts[0] or p=="validacao" and not cuts[0]<t<cuts[1] or p=="teste" and t<=cuts[1]:temporal+=1
    return bad_components,temporal

def fixture(seed):
    rng=random.Random(seed)
    rows=[rec(f"i{part}-{j}",f"grp-{part}-{j//4}",t+rng.randint(-6,6),f"unique-{part}-{j}-{seed}") for part,t in enumerate((10,50,90)) for j in range(24)]
    # Three groups span cuts by duplicate fingerprint and a transitive bridge.
    for j in range(3):
        rows += [rec(f"a{j}",f"bx{j}",12+j,f"finger{j}-{seed}"),rec(f"b{j}",f"bx{j}",52+j,f"bridge{j}-{seed}"),rec(f"c{j}",f"by{j}",91+j,f"bridge{j}-{seed}")]
    # Component touches the embargo 1 on either side of fixed cut 30
    rows += [rec("e1","embargo",30,"e1"),rec("e2","embargo",16,"e2")]
    rng.shuffle(rows);return rows

def generate(rows,cut=(30,70),e=1,minimo=1):
    out=executar({"modo":"gerar","registros":rows,"cortes":list(cut)},{"embargo":e,"minimo":minimo})
    assert "resultado" in out, out
    return out["resultado"]

def metrics(labels,rows):
    c,t=independent(rows,labels,(30,70),1)
    return c,t,sum(k!="descartado" for k in labels.values())

def baseline(rows,seed):
    rnd=list(rows);random.Random(seed).shuffle(rnd)
    n=len(rows)
    return {r["id"]:P[0 if i<.6*n else 1 if i<.8*n else 2] for i,r in enumerate(rnd)}
def chrono(rows):
    def zone(t):
        if 29<=t<=31 or 69<=t<=71:return "descartado"
        return P[0 if t<30 else 1 if t<70 else 2]
    return {r["id"]:zone(r["tempo"]) for r in rows}

def run():
    totals={k:{"componentes_cruzados":0,"temporal":0,"retidos":0,"datasets_contaminados":0} for k in ("shuffle","cronologico_sem_grupo","diafragma")}
    values=[]; total_rows=0;checks=0
    for seed in range(8675309,8675409):
        rows=fixture(seed);total_rows+=len(rows)
        start=time.perf_counter();out=generate(rows);values.append((time.perf_counter()-start)*1000)
        labels={r["id"]:r["particao"] for r in out["particoes"]}
        clean=metrics(labels,rows);assert clean[0]==clean[1]==0 and out["auditoria"]["aprovado"]
        assert clean[2]==72 and len(rows)==83
        assert all(labels[x]=="descartado" for x in ["a0","b0","c0","e1","e2"])
        checks+=3
        # Input order must not alter assignment, manifest hash or audit.
        assert out==generate(list(reversed(rows)));checks+=1
        for name,pred in (("shuffle",baseline(rows,seed)),("cronologico_sem_grupo",chrono(rows)),("diafragma",labels)):
            c,t,n=metrics(pred,rows);r=totals[name];r["componentes_cruzados"]+=c;r["temporal"]+=t;r["retidos"]+=n;r["datasets_contaminados"]+=bool(c or t)
        audited=[dict(r,particao=labels[r["id"]]) for r in rows]
        a=executar({"modo":"auditar","registros":audited,"cortes":[30,70]},{"embargo":1})["resultado"]["auditoria"]
        assert a["aprovado"];checks+=1
        for f in (baseline(rows,seed),chrono(rows)):
            audited=[dict(r,particao=f[r["id"]]) for r in rows]
            a=executar({"modo":"auditar","registros":audited,"cortes":[30,70]},{"embargo":1})["resultado"]["auditoria"]
            assert not a["aprovado"];checks+=1
    for v in totals.values():v["retencao_pct"]=round(100*v["retidos"]/total_rows,3)
    # Boundary/minimum/ malformed cases not reused in factory example.
    rows=fixture(9)
    bad=[
     ({},{}),({"modo":"gerar","registros":rows,"cortes":[30,30]},{}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70]},{"embargo":20}),
     ({"modo":"gerar","registros":rows+[rows[0]],"cortes":[30,70]},{}),
     ({"modo":"auditar","registros":rows,"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70],"labels":[]},{}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70]},{"unknown":5}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70]},{"embargo":True}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70]},{"minimo":0}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70]},{"minimo":1.1}),
     ({"modo":"gerar","registros":rows,"cortes":[30,70]},{"embargo":-1}),
     ({"modo":"gerar","registros":[dict(rows[0],fingerprint="hash")]+rows[1:],"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":[dict(rows[0],grupo="../private")]+rows[1:],"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":[dict(rows[0],tempo=True)]+rows[1:],"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":[dict(rows[0],tempo=float("nan"))]+rows[1:],"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":rows,"cortes":[30.1,70]},{}),
     ({"modo":"gerar","registros":rows[:2],"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":[rows[0]]*10001,"cortes":[30,70]},{}),
     ({"modo":"gerar","registros":[dict(rows[0],label=0)]+rows[1:],"cortes":[30,70]},{}),
     ({"modo":"wrong","registros":rows,"cortes":[30,70]},{}),
    ]
    for x,p in bad:assert "erro" in executar(x,p),(x,p)
    refusal=generate(rows,minimo=25)["auditoria"];assert not refusal["aprovado"] and not refusal["minimo_satisfeito"];checks+=1
    # Cross-component via discarded connector still rejected in external audit
    chain=[rec("a","g",10,"one"),rec("b","g",30,"two"),rec("c","h",50,"two"),rec("d","other",90,"three")]
    labels=["treino","descartado","validacao","teste"]
    audited=[dict(r,particao=p) for r,p in zip(chain,labels)]
    result=executar({"modo":"auditar","registros":audited,"cortes":[30,70]},{"embargo":0})["resultado"]["auditoria"]
    assert result["componentes_cruzados"]==1 and result["grupos_cruzados"]==result["hashes_cruzados"]==0 and not result["aprovado"];checks+=1
    # Large fixture; tracemalloc captures Python heap, not whole RSS. Time
    # without instrumentation measured separately.
    large=[rec(f"max{i}",f"g{i//4}",[10,50,90][min(2,i//3336)],f"hash{i}") for i in range(10000)]
    start=time.perf_counter();res=generate(large);ms=(time.perf_counter()-start)*1000;assert res["auditoria"]["aprovado"]
    tracemalloc.start(); res2=generate(large);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    assert res==res2 and ms<500 and peak<256*1024**2;checks+=1
    summary={"schema":"diafragma-benchmark-authoral/1","datasets":100,"records_total":total_rows,"seeds":"8675309..8675408","strategies":totals,"additional_assertion_groups":checks,"malformed_rejected":len(bad),"median_ms_83_rows":round(statistics.median(values),4),"max_10000_rows_ms":round(ms,3),"max_10000_rows_python_heap_bytes":peak,"oracle":"quadratic independent BFS on synthetic groups and fingerprints, plus temporal audit; no engine internals","baseline_limit":"shuffle and chronological-only illustrative, no claim superiority to mature group-aware splitters","limits":"exact fingerprints/declared links only; no real datasets, no model training, no Windows validation or L1 integration"}
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    return summary

if __name__=="__main__":run()
