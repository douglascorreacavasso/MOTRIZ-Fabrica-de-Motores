"""Independent synthetic safe software contracts through native validator, no motor execution."""
from pathlib import Path
import hashlib,json,sqlite3,sys,subprocess,time,statistics,random
from motriz.banco import Banco
from motriz import contrato, laboratorio_neural as lab, prioridade_neural
from motriz.cognitive import Cognitive,canonical,digest,model_state,native_snapshot
ROOT=Path(__file__).resolve().parent
P=ROOT/"perfis"/"checkout"; DB=P/"dados"/"motriz.db";SCOPE=P/"cognitive-scope.json";SIDE=P/"dados"/"cognitive-r2.sqlite"
def check(c,m):
    if not c:raise AssertionError(m)
    checks.append(m)
checks=[]
def create():
    if DB.exists():raise ValueError("fixture already exists")
    P.mkdir(parents=True);(P/"motores").mkdir();(P/"motores_locais").mkdir()
    b=Banco(str(DB));db=b.con
    groups={"nexsql":"train","mnemos":"train","origami":"train","studio games":"train","foton":"train","orfeu":"validation","fabrica de receitas":"holdout","arquiteto infinity":"holdout"}
    scopes=[];expected={};seed=20261225
    for gi,(g,part) in enumerate(groups.items()):
        for i in range(20):
            slug=f"qa-software-{gi:02d}-{i:02d}";v="1.0.0";t=1700000000.+gi*100000+i*100
            # Independent deterministic expected rule: parameter default must lie in range.
            good=(i%4!=0 and i%4!=3)
            n_in=1+(i%3);n_out=1+(i%2);n_ex=4+(i%5) if good else i%3
            ins=[{"nome":"value"+str(k),"tipo":"numero"} for k in range(n_in)]
            outs=[{"nome":"value"+str(k),"tipo":"numero"} for k in range(n_out)]
            c={"nome":slug,"versao":v,"categoria":"validacao de software","descricao":"fixture sintética de contrato de cálculo civil/software, sem motor executável","entradas":ins,"saidas":outs,"parametros":[{"nome":"tuning","padrao":.5 if good else 1.5,"faixa":[0.,1.]}],"exemplos":[{"entrada":{"value0":k},"esperado":{"value0":k}} for k in range(n_ex)]}
            actual=not contrato.validar(c);assert actual==good
            db.execute("INSERT INTO motores VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(slug,slug,"software QA","fixture benigno","sintetico","[]",v,"","{}","candidata",g,t,t))
            db.execute("INSERT INTO versoes VALUES(?,?,?,?,?,?,?,?)",(slug,v,"candidata","fixture sem motor.py",json.dumps(c),"{}","native validation only",t))
            result={"aprovado":actual,"provas":[{"prova":"Contrato válido","ok":actual}],"scope":"synthetic native contract validation, no executable proof"}
            db.execute("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,?)",(slug,v,t+3600*(1+(i%4)),json.dumps(result),int(actual)))
            scopes.append({"project":g,"slug":slug,"version":v,"contract_sha":digest(c),"partition":part});expected[slug]=good
    # Distinct negative unknown, not a failed proof; never train or graph.
    slug="qa-software-unknown";g="nexsql";v="1.0.0";c={"nome":slug,"versao":v,"categoria":"software QA","descricao":"no prior proof","entradas":[{"nome":"value0","tipo":"numero"}],"saidas":[{"nome":"value0","tipo":"numero"}]}
    db.execute("INSERT INTO motores VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(slug,slug,"software QA","fixture","sintetico","[]",v,"","{}","candidata",g,1700000000.,1700000000.))
    db.execute("INSERT INTO versoes VALUES(?,?,?,?,?,?,?,?)",(slug,v,"candidata","fixture sem motor.py",json.dumps(c),"{}","no proof",1700000000.))
    scopes.append({"project":g,"slug":slug,"version":v,"contract_sha":digest(c),"partition":"review"})
    db.commit();counts=lab.counts(db);db.close()
    SCOPE.write_text(canonical({"schema":"motriz.cognitive.scope/1","revision":1,"allowed":scopes}))
    (P/"perfil-laboratorio.json").write_text(canonical({"copia_restaurada":True,"perfil":"checkout","contagens_origem":counts}))
    (ROOT/"laboratorio.json").write_text(canonical({"raiz_de_fontes":str(P),"escopo":{},"godot":{"componentes":0,"motores_executaveis":0}}))
    (ROOT/"frozen-holdout.json").write_text(canonical({"scope_sha":hashlib.sha256(SCOPE.read_bytes()).hexdigest(),"groups":[g for g,p in groups.items() if p=="holdout"],"labels":{x["slug"]:expected[x["slug"]] for x in scopes if x["partition"]=="holdout"}}))
    return counts
def run_cli(limit):
    return json.loads(subprocess.check_output([sys.executable,"-m","motriz.laboratorio_neural","--modo","cognitive","--experimental","--limit",str(limit)],cwd=ROOT,text=True))
def snap():
    with sqlite3.connect(DB.resolve().as_uri()+"?mode=ro",uri=True) as db:
        return lab.counts(db),{t:digest(list(db.execute("SELECT * FROM "+t+" ORDER BY rowid"))) for t in lab.NATIVE}
def main():
    counts=create(); before=snap();check(before[0]==counts,"native fixture count receipt")
    check(hashlib.sha256(SCOPE.read_bytes()).hexdigest()==json.loads((ROOT/"frozen-holdout.json").read_text())["scope_sha"],"holdout source frozen before learning")
    t0=time.perf_counter()
    first=run_cli(16);check(len(first["results"])==16,"native lab CLI bounded pulse")
    all_r=first["results"];times=[(time.perf_counter()-t0)*1000]
    while first["status"]["ledger"]<161:
        t0=time.perf_counter();first=run_cli(16);times.append((time.perf_counter()-t0)*1000);all_r.extend(first["results"])
        if not first["results"]:raise AssertionError(first["status"])
    check(len(all_r)==161,"complete 161 independent proof requests")
    check(all(r["state"]=="audited" for r in all_r),"native result receipts typed")
    check(sum(r["approved"] for r in all_r)==80,"all 80 positives native-exact only")
    check(sum(r["native_label"] is False for r in all_r)==80,"80 negative native verdicts preserved")
    check(sum(r["native_label"] is None for r in all_r)==1,"unknown not false")
    check(first["status"]["updates"]==100,"100 genuine MLP backprop updates only training")
    check(first["status"]["nodes"]==50,"only 50 training positives graph nodes")
    end=run_cli(16);check(not end["results"] and end["status"]==first["status"],"restart no duplicate pulse/weight")
    after=snap();check(before==after,"all ten native tables content hashes unchanged")
    with sqlite3.connect(DB.resolve().as_uri()+"?mode=ro",uri=True) as db:
        db.execute("PRAGMA query_only=ON");c=Cognitive(db,SCOPE,SIDE)
        try:
            keys=list(c.scope);m,u=c.model();model_hash=digest(model_state(m));check(u==100 and m.n==12 and bool(m.W),"actual native MLP weights persisted")
            evidence=[(k,c.snapshot(k)) for k in keys]
            train=[s for _,s in evidence if s["partition"]=="train"];hold=[s for _,s in evidence if s["partition"]=="holdout"];check(len(hold)==40,"holdout independent two groups 40")
            train_prior=(sum(x["native_verdict"] for x in train)+1)/(len(train)+2)
            def brier(pred):return statistics.mean((pred(x)-int(x["native_verdict"]))**2 for x in hold)
            b0=brier(lambda x:train_prior);bn=brier(lambda x:m.probability(x["features"]))
            check(digest(model_state(c.model()[0]))==model_hash,"holdout inference no writes")
            k=keys[1];req=c.request(k);r=c.run(req);check(r["reused"] and r["native_fresh"] and not r["graph_written"],"fresh native proof exact restart cache")
            bad=dict(req,source_digest="0"*64);check(c.run(bad)["reason"]=="stale_source","stale source abstains")
            bad=dict(req,revision=req["revision"]+1);check(c.run(bad)["reason"]=="stale_source","stale revision abstains")
            outside=dict(req,identity=["nexsql","not-approved","9.9.9"]);check(c.run(outside)["reason"]=="out_of_scope","no unknown source reads")
            try:c.run(dict(req,operation="execute"))
            except ValueError:checks.append("unregistered operation denied")
            else:raise AssertionError("execution allowed")
            before_status=c.status()
            ranked=c.retrieve([.1,.1,.1],5);check(len(ranked)==5,"persistent XYZ weighted retrieval")
            all_nodes=[dict(x) for x in c.db.execute("SELECT * FROM nodes")]
            expected_rank=sorted(all_nodes,key=lambda x:(sum((x[a]-.1)**2 for a in ("x","y","z"))/(1+x["weight"]),x["id"]))[:5]
            check([x["id"] for x in ranked]==[x["id"] for x in expected_rank],"weighted exact exhaustive baseline equality")
            edge=c.db.execute("SELECT src,dst FROM edges LIMIT 1").fetchone();check(edge is not None,"typed compatible graph relationships")
            check(c.compose(edge[0],edge[1])["state"]=="proposal_only","canonical typed recipe proposal never executes")
            check(c.compose(edge[0],edge[0])["reason"]=="cycle","cycle refusal")
            check(c.compose("unknown",edge[0])["reason"]=="unverified_node","unknown composition abstains")
            check(c.status()==before_status,"retrieval and composition no training or graph mutation")
            def bench(fn,n=120):
                vals=[]
                for _ in range(n):
                    t=time.perf_counter_ns();fn();vals.append((time.perf_counter_ns()-t)/1e6)
                ss=sorted(vals);return {"p50_ms":statistics.median(ss),"p95_ms":ss[int(.95*(len(ss)-1))]}
            native_t=bench(lambda:c.snapshot(k));warm=bench(lambda:c.run(req))
            check(c.status()==before_status and c.model()[1]==100,"warm audit no work replay")
            result={"native_baseline":native_t,"warm_audit":warm,"cold_pulse_wall_ms":times,"brier_empirical":b0,"brier_native_mlp":bn,"model_sha":model_hash,"holdout_count":len(hold),"native_source_unchanged":True,"authority":"native read-only","nn_promoted":False,"engine_execution_count":0,"checks":checks,"status":c.status()}
        finally:c.close()
    (ROOT/"proof-r2.json").write_text(json.dumps(result,indent=2,sort_keys=True));print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()

