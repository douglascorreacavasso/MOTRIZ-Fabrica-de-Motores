"""Single in-app worker with persistent checkpoint; never runs unreviewed legacy code."""
import hashlib,json,os,pathlib,threading,time,uuid,shutil,sys,zipfile
from . import contrato as C, provas as P
from .criativo import guard
from .fila_experiencias import digest
from .supermotor_serial import STAGES,SUPER
from .campanha_geracao import Campaign
DRIFT="detector-deriva-esquema-tabular"
DRIFT_HASHES={
  "motor.json": "ea6638d462d0870f7bd6cec68feab8fc917f9bc235df89b2047003a4227f7747",
  "motor.py": "e3b8d8f3a9f7bb6598178b8be6ae19dcd08cb803ef36dfb2225b531f4525ea85",
  "prova_de_fabrica.json": "1b30b815ce6e39b4664a26c8dddfdd2847ace81c7e059a70b01135531911b040"
}
DRIFT_REPORT_SHA="d59836005e82896bf18ea063a05a129e39d2fab27f3a350cbf8dfcc6529c2af5"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Processor:
    def __init__(self,workshop,gerador=None):
        self.serial=workshop;self.fab=workshop.fab;self.gerador=gerador
        self.root=pathlib.Path(self.fab.dir_dados)/"fila_experiencias"
        self.path=self.root/"processor.json";self.bim_file=self.root/"bim-authorization.json";self.lock=threading.RLock();self.worker=None;self.pause_flag=threading.Event()
        self.state={"state":"idle","mode":None,"batch_size":0,"completed":[],"lease":None,"current":None}
        self.corrupt=False;self.campaign=Campaign(self.root)
        if self.path.exists():
            try:
                d=json.loads(self.path.read_text("utf8"))
                if d.get("schema")!=1 or not isinstance(d.get("status"),dict) or d.get("sha256")!=digest(d["status"]):raise ValueError("checkpoint divergente")
                self.state=d["status"];self.campaign.recovery(self.state.get("mode"))
                if self.state.get("state") in ("running","waiting_resources","pause_requested"):self.state=dict(self.state,state="paused_recovery",lease=None);self._save()
            except (OSError,ValueError,TypeError,KeyError):
                self.corrupt=True;self.state=dict(self.state,state="held",reason="checkpoint_corrupt_preserved")
    def _save(self):
        self.root.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_name("processor.tmp")
        d={"schema":1,"status":self.state,"sha256":digest(self.state)}
        with tmp.open("w",encoding="utf8") as f:json.dump(d,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,self.path)
    def _update(self,**kw):
        with self.lock:self.state.update(kw);self._save()
    def bim_authorized(self):
        try:return json.loads(self.bim_file.read_text("utf8"))=={"schema":1,"authorized":True,"scope":"auditado-batch1"}
        except (OSError,ValueError):return False
    def authorize_bim(self,d):
        if not isinstance(d,dict) or set(d)!={"confirmed","enabled"} or d["confirmed"] is not True or type(d["enabled"]) is not bool:raise ValueError("confirmação BIM")
        with self.lock:
            self.root.mkdir(parents=True,exist_ok=True);tmp=self.bim_file.with_suffix(".tmp")
            tmp.write_text(json.dumps({"schema":1,"authorized":d["enabled"],"scope":"auditado-batch1"}),encoding="utf8");os.replace(tmp,self.bim_file)
            return {"bim_authorized":self.bim_authorized()}
    def _source(self,d):
        if not isinstance(d,dict):raise ValueError("entrada")
        d=dict(d);source=d.pop("source","ui")
        if source not in ("ui","bim") or (source=="bim" and not self.bim_authorized()):raise ValueError("supervisão BIM não autorizada")
        return d,source
    def authorize_campaign(self,d):
        with self.lock:
            if self.worker and self.worker.is_alive():raise ValueError("aguarde tarefa atual")
            return self.campaign.authorize(d)
    def _metadata_pending(self):return bool(self.serial.fila.pending_metadata(1))
    def bind_contract_review(self,service):
        """Trusted host wiring only; never exposed as an API operation."""
        with self.lock:
            if self.corrupt or (self.worker and self.worker.is_alive()):raise ValueError("revisão bloqueada por checkpoint/trabalho ativo")
            if not callable(getattr(service,"review",None)) or not callable(getattr(service,"receipt",None)):raise ValueError("serviço de revisão inválido")
            self.contract_review_service=service
    def review_contract(self,d):
        # Independent, user-authorized fixture review, never authorizes a campaign.
        with self.lock:
            if self.corrupt or (self.worker and self.worker.is_alive()):raise ValueError("revisão bloqueada por checkpoint/trabalho ativo")
            cam=self.campaign.status(self._metadata_pending())
            if cam.get("pending") is True or cam.get("manual_paused") is True:raise ValueError("campanha pendente ou pausa preservada")
            guard()
            svc=getattr(self,"contract_review_service",None)
            if svc is None:raise ValueError("revisão de contrato ainda não configurada pelo host")
            out=svc.review(d)
            self.last_contract_review={"candidate_id":out["receipt"]["candidate_id"],"state":out["native"]["state"],"receipt_sha256":out["native"]["receipt_sha256"],"activated":False,"published":False}
            return out
    def contract_review_receipt(self,d):
        if not isinstance(d,dict) or set(d)!={"confirmed","candidate_id"} or d.get("confirmed") is not True:raise ValueError("identidade de recibo")
        svc=getattr(self,"contract_review_service",None)
        if svc is None:raise ValueError("revisão de contrato ainda não configurada pelo host")
        return svc.receipt(d["candidate_id"])
    def import_consultive_graph(self,d):
        if d!={"confirmed":True}:raise ValueError("confirmação")
        with self.lock:
            if self.worker and self.worker.is_alive():raise ValueError("aguarde tarefa atual")
            guard()
            from .grafo_experiencias import import_graph
            return import_graph(self.fab)
    def bind_structural_idea(self,service):
        """Trusted startup metadata-only review. Separate from campaign and catalog."""
        with self.lock:
            if self.corrupt or (self.worker and self.worker.is_alive()):raise ValueError("ideia bloqueada por checkpoint/trabalho ativo")
            if not all(callable(getattr(service,n,None)) for n in ("propose","receipt","status","plan")):raise ValueError("serviço de ideia inválido")
            self.structural_idea_service=service
    def propose_structural_idea(self,d):
        with self.lock:
            if self.corrupt or (self.worker and self.worker.is_alive()):raise ValueError("ideia bloqueada por checkpoint/trabalho ativo")
            svc=getattr(self,"structural_idea_service",None)
            if svc is None:raise ValueError("serviço de ideia não configurado pelo host")
            return svc.propose(d)
    def structural_idea_receipt(self,d):
        svc=getattr(self,"structural_idea_service",None)
        if svc is None:raise ValueError("serviço de ideia não configurado pelo host")
        return svc.receipt(d)
    def plan_structural_idea(self,d):
        with self.lock:
            if self.corrupt or (self.worker and self.worker.is_alive()):raise ValueError("proposta bloqueada por checkpoint/trabalho ativo")
            svc=getattr(self,"structural_idea_service",None)
            if svc is None:raise ValueError("serviço de ideia não configurado pelo host")
            return svc.plan(d)
    def structural_idea_status(self):
        svc=getattr(self,"structural_idea_service",None)
        return svc.status() if svc is not None else {"enabled":False,"ticket_count":0,"head":None}
    def _audit_tasks(self):
        tasks=[]
        try:
            for s in [*STAGES,SUPER]:self.serial._verify(self.serial._folder(self.serial.bundle,s),s)
            done=all(self.serial._rows(s) and self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(s,"0.1.0")) for s in [*STAGES,SUPER]) and bool(self.fab.b.q("SELECT 1 FROM nos WHERE tipo=? AND nome=?",("receita_publica","supermotor-proveniencia-r1")))
            if not done:tasks.append(("supermotor-r1",self._prepare_once))
        except (ValueError,OSError):pass
        try:
            src=self.serial.bundle/"motores"/DRIFT/"0.1.0"
            if all((src/n).is_file() and sha(src/n)==h for n,h in DRIFT_HASHES.items()) and (self.serial.bundle.parent/"proof-deriva.json").is_file() and sha(self.serial.bundle.parent/"proof-deriva.json")==DRIFT_REPORT_SHA and not self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(DRIFT,"0.1.0")):tasks.append(("deriva-r1",self._drift))
        except (ValueError,OSError):pass
        return tasks

    def status(self):
        with self.lock:
            queue,metadata_pending,contract_pending=self.serial.fila.status_bundle()
            return {"processor":dict(self.state),"queue":queue,"nonexecutable_ideas":self.structural_idea_status(),"bim_authorized":self.bim_authorized(),"audited_pending":len(self._audit_tasks()),"automatic_publication":False,"campaign":self.campaign.status(metadata_pending),"contract_review_pending":contract_pending,"contract_review_enabled":getattr(self,"contract_review_service",None) is not None,"last_contract_review":getattr(self,"last_contract_review",None),"scope":"audited packages + consultative metadata; R24 generated series with independent examples and native full proof, registration only in frozen app"}
    def start(self,d):
        d,source=self._source(d)
        if not isinstance(d,dict) or not {"confirmed","mode","batch_size"}<=set(d) or set(d)-{"confirmed","mode","batch_size","seed"} or d.get("confirmed") is not True or d["mode"] not in ("auditado","triagem","series-r24") or type(d["batch_size"]) is not int or not 1<=d["batch_size"]<=3:raise ValueError("modo, confirmação e lote 1..3")
        seed=d.get("seed")
        if seed is not None and (d["mode"]!="series-r24" or type(seed) is not int or not 0<=seed<=2**31-1):raise ValueError("semente incompatível")
        with self.lock:
            if self.corrupt:raise ValueError("checkpoint corrompido: revisão manual")
            if self.worker and self.worker.is_alive():raise ValueError("já processando")
            if source=="bim":
                if d["mode"]=="auditado":
                    if d["batch_size"]!=1 or not self._audit_tasks():raise ValueError("BIM limitado ao auditado/lote1")
                else:self.campaign.reserve_batch(d["mode"],d["batch_size"],seed,self._metadata_pending())
            elif d["mode"]=="series-r24":seed=self.campaign.reserve_seed(seed,"ui")
            self.pause_flag.clear();self.state={"state":"running","mode":d["mode"],"batch_size":d["batch_size"],"completed":[],"lease":uuid.uuid4().hex,"current":None,"source":source,"seed":seed}
            self._save();self.worker=threading.Thread(target=self._run,daemon=True);self.worker.start()
            return self.status()
    def pause(self,d):
        d,source=self._source(d)
        if source=="bim" and (self.state.get("mode")!="auditado" or self.state.get("batch_size")!=1):raise ValueError("BIM fora do escopo")
        if d!={"confirmed":True}:raise ValueError("confirmação")
        with self.lock:
            if source=="ui":self.campaign.manual_pause()
            self.pause_flag.set()
            if self.worker and self.worker.is_alive():self._update(state="pause_requested")
            return self.status()
    def resume(self,d):
        d,source=self._source(d)
        if source=="bim":
            audit=self.state.get("mode")=="auditado" and self.state.get("batch_size")==1
            triage=self.state.get("mode")=="triagem" and self.state.get("source")=="bim" and self.campaign.data.get("status")=="running" and self.campaign.data.get("enabled") is True and not self.campaign.data.get("manual_paused") and time.time()<self.campaign.data["deadline"]
            if self.state.get("state")!="paused_recovery" or not(audit or triage):raise ValueError("BIM só retoma checkpoint de reboot autorizado")
        if d!={"confirmed":True}:raise ValueError("confirmação")
        with self.lock:
            if self.worker and self.worker.is_alive():raise ValueError("já processando")
            if self.state.get("state") not in ("paused","paused_recovery","held","error"):raise ValueError("checkpoint não pausado")
            if self.state.get("mode")=="series-r24":raise ValueError("série interrompida: nova semente e autorização")
            # Preserve completed task IDs; resumed task methods idempotent.
            self.pause_flag.clear();self._update(state="running",lease=uuid.uuid4().hex)
            self.worker=threading.Thread(target=self._run,daemon=True);self.worker.start();return self.status()
    def _resource(self):
        while not self.pause_flag.is_set():
            try:
                if self.state.get("source")=="bim" and self.state.get("mode")!="auditado" and time.time()>=self.campaign.data["deadline"]:raise TimeoutError("orçamento de campanha expirado")
                guard()
                if self.pause_flag.is_set():return False
                self._update(state="running");return True
            except ValueError as exc:
                self._update(state="waiting_resources",reason=str(exc)[:180])
                self.pause_flag.wait(5)
        return False
    def _mark(self,id,result):
        with self.lock:
            self.state["completed"].append({"id":id,"result":result});self._save()
    def _triage_one(self,row):
        q=self.serial.fila;sid=row["id"];m=row["metadata"];rec=m["receipt_sha256"]
        if q.current(sid)=="descoberto":q.transition(sid,"selecionado",{"receipt_sha256":rec,"reason":"seleção automática por prioridade"})
        if q.current(sid)=="selecionado":
            q.transition(sid,"hold",{"receipt_sha256":rec,"reason":"metadado consultivo sem contrato e prova verificados; revisão de proveniência necessária"})
        return {"state":q.current(sid),"motor_created":False}
    def _drift(self):
        src=self.serial.bundle/"motores"/DRIFT/"0.1.0";dst=self.serial.root/"motores"/DRIFT/"0.1.0"
        for n,h in DRIFT_HASHES.items():
            p=src/n
            if not p.is_file() or p.resolve()!=p or sha(p)!=h:raise ValueError("hash drift")
        report=self.serial.bundle.parent/"proof-deriva.json"
        if not report.is_file() or sha(report)!=DRIFT_REPORT_SHA or json.loads(report.read_text("utf8")).get("frozen_executor") is not True:raise ValueError("recibo drift")
        rows=self.fab.b.q("SELECT versao FROM versoes WHERE slug=?",(DRIFT,))
        if rows:
            if not any(x["versao"]=="0.1.0" for x in rows) or sha(dst/"motor.py")!=DRIFT_HASHES["motor.py"]:raise ValueError("conflito drift")
            if not self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(DRIFT,"0.1.0")):raise ValueError("sem prova")
            return {"state":"already_registered","activated":False}
        prior=False
        if dst.exists():
            hist=dst/"prova_de_fabrica_origem_publica.json"
            if not hist.is_file() or sha(hist)!=DRIFT_HASHES["prova_de_fabrica.json"] or any(not (dst/n).is_file() or sha(dst/n)!=h for n,h in DRIFT_HASHES.items() if n!="prova_de_fabrica.json"):raise ValueError("pasta órfã drift divergente")
            prior=True
        q=P.rodar_provas(str(src))
        if not q.get("aprovado"):raise ValueError("prova drift recusada")
        if not prior:
            shutil.copytree(src,dst);shutil.copy2(dst/"prova_de_fabrica.json",dst/"prova_de_fabrica_origem_publica.json")
        (dst/"prova_de_fabrica.json").write_text(json.dumps(dict(q,estado_distribuicao="candidata"),ensure_ascii=False,indent=2),encoding="utf8")
        prev=self.fab.cfg
        try:
            self.fab.cfg=dict(prev,motores_embarcados_autorizados=[{"slug":DRIFT,"versao":"0.1.0"}])
            if self.fab.registrar_embarcados()!=[DRIFT]:raise ValueError("registro drift incompleto")
        finally:self.fab.cfg=prev
        ident=digest(DRIFT_HASHES);rec=DRIFT_HASHES["prova_de_fabrica.json"];queue=self.serial.fila
        queue.ingest({"schema":"motriz-experience-inbox/1","records":[{"sha256":ident,"receipt_sha256":rec,"kind":"contract","label":DRIFT,"category":"validacao","origin":"proprio","authorized":True,"protected":False,"priority":90,"source_status":"generated"}]})
        order=["descoberto","selecionado","melhorado","testado","aprovado","registrado","publicado"]
        for st,ev in [("selecionado",{"receipt_sha256":rec}),("melhorado",{"receipt_sha256":rec}),("testado",{"receipt_sha256":digest(q),"factory_verified":True}),("aprovado",{"receipt_sha256":digest(q),"factory_verified":True,"runtime_verified":True,"runtime_receipt_sha256":DRIFT_REPORT_SHA}),("registrado",{"receipt_sha256":digest(q),"slug":DRIFT,"version":"0.1.0"})]:
            prevstate=queue.current(ident)
            if prevstate!="hold" and order.index(prevstate)<order.index(st):queue.transition(ident,st,ev)
        return {"state":"candidate_registered","slug":DRIFT,"factory_gates":len(q["provas"]),"publication":"external_verification_required","activated":False}
    def _series(self):
        if self.gerador is None:raise ValueError("CAIN R24 indisponível")
        # Keep neural and generated recipes in separate candidate workspace; never overwrite existing user R24 weights.
        from .geracao_r24 import Gerador
        g=Gerador(self.gerador.creative);g.root=self.root/"series-r24-candidate-workspace"
        res=g.generate({"mode":"robusto","seed":self.state.get("seed"),"confirmed":True})
        # Native generator uses pinned parents and verifies independent synthetic oracles.
        # Extend only fixture-approved packages with factory examples from another independent input set.
        from .geracao_r24 import oracle
        import re
        reports=[]
        approved=[x for x in res.get("results",[]) if x.get("status")=="approved_fixture"]
        known=set()
        for row in self.fab.b.q("SELECT slug FROM motores WHERE slug LIKE ?",("cain-r24-%",)):
            src=self.serial.root/"motores"/row["slug"]/"0.1.0"/"prova_cain_fixture.json"
            if src.is_file():known.add(tuple(json.loads(src.read_text("utf8"))["recipe"]["path"]))
        attempts=0
        for x in approved:
            if attempts>=self.state["batch_size"]:break
            if self.pause_flag.is_set():break
            guard();rid=x.get("recipe_sha")
            if not isinstance(rid,str) or not re.fullmatch(r"[a-f0-9]{64}",rid):raise ValueError("receita inválida")
            pkg=g.package(rid);source=pkg.parent;slug="cain-r24-"+rid
            proof=json.loads((source/"proof.json").read_text("utf8"));recipe=proof["recipe"]
            if tuple(recipe["path"]) in known:
                reports.append({"id":rid,"state":"held_semantic_variant"});continue
            stage=g.root/"full-proof"/rid
            if stage.exists():
                reports.append({"id":rid,"state":"existing_full_proof_workspace"});continue
            attempts+=1
            stage.mkdir(parents=True);shutil.copy2(source/"motor.py",stage/"motor.py");shutil.copy2(source/"proof.json",stage/"prova_cain_fixture.json")
            c=json.loads((source/"motor.json").read_text("utf8"))
            inputs=[[2,4,6,8],[1,1,9,1,1],[-8,3,11,-2,7],[0.125,0.25,0.375,9.0]]
            c.update(estado_registro="candidata",dependencias=["python>=3.10"],limites={"ms_por_chamada":500,"memoria_mb":128,"rede":False},exemplos=[{"entrada":{"valores":v},"esperado":oracle(v,recipe["path"],recipe["params"])} for v in inputs])
            (stage/"motor.json").write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding="utf8")
            if C.validar(c):raise ValueError("contrato estendido inválido")
            full=P.rodar_provas(str(stage));(stage/"prova_de_fabrica.json").write_text(json.dumps(full,ensure_ascii=False,indent=2),encoding="utf8")
            ident=digest({"source":sha(stage/"motor.py"),"contract":sha(stage/"motor.json")});rec=sha(stage/"prova_de_fabrica.json")
            q=self.serial.fila;q.ingest({"schema":"motriz-experience-inbox/1","records":[{"sha256":ident,"receipt_sha256":rec,"kind":"contract","label":slug,"category":"series","origin":"proprio","authorized":True,"protected":False,"priority":90,"source_status":"generated"}]})
            q.transition(ident,"selecionado",{"receipt_sha256":x["receipt"]});q.transition(ident,"melhorado",{"receipt_sha256":x["receipt"],"reason":"série sintetizada por CAIN e exemplos independentes"})
            if not full.get("aprovado"):
                q.transition(ident,"hold",{"receipt_sha256":rec,"reason":"prova de fábrica recusada"});reports.append({"id":rid,"state":"held_factory"});continue
            q.transition(ident,"testado",{"receipt_sha256":rec,"factory_verified":True})
            if not getattr(sys,"frozen",False):
                reports.append({"id":rid,"state":"factory_source_pass_pending_frozen_runtime"});continue
            q.transition(ident,"aprovado",{"receipt_sha256":rec,"factory_verified":True,"runtime_verified":True})
            dst=self.serial.root/"motores"/slug/"0.1.0"
            if dst.exists() or self.fab.b.q("SELECT 1 FROM motores WHERE slug=?",(slug,)):raise ValueError("receita já existe; não sobrescrever")
            shutil.copytree(stage,dst);(dst/"prova_de_fabrica.json").write_text(json.dumps(dict(full,estado_distribuicao="candidata"),ensure_ascii=False,indent=2),encoding="utf8")
            prev=self.fab.cfg
            try:
                self.fab.cfg=dict(prev,motores_embarcados_autorizados=[{"slug":slug,"versao":"0.1.0"}])
                if self.fab.registrar_embarcados()!=[slug]:raise ValueError("registro CAIN incompleto")
            finally:self.fab.cfg=prev
            q.transition(ident,"registrado",{"receipt_sha256":rec,"slug":slug,"version":"0.1.0"})
            known.add(tuple(recipe["path"]))
            reports.append({"id":rid,"state":"candidate_registered","slug":slug,"publication":"external_verification_required"})
        return {"state":"series_generation","generated":len(res.get("results",[])),"approved_fixture":len(approved),"full_reports":reports,"publication":"external_verification_required","activated":False}
    def _prepare_once(self):
        if all(self.serial._rows(s) and self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(s,"0.1.0")) for s in [*STAGES,SUPER]) and self.fab.b.q("SELECT 1 FROM nos WHERE tipo=? AND nome=?",("receita_publica","supermotor-proveniencia-r1")):
            return {"state":"already_prepared","activated":False}
        return self.serial.prepare({"confirmed":True,"stages":STAGES})
    def _run(self):
        try:
            mode=self.state["mode"];limit=self.state["batch_size"]
            done={x["id"] for x in self.state["completed"]};tasks=[]
            if mode=="auditado":tasks=self._audit_tasks()
            elif mode=="triagem":tasks=[(x["id"],lambda x=x:self._triage_one(x)) for x in self.serial.fila.pending_metadata(limit)]
            else:tasks=[("series-r24",self._series)]
            for id,fn in [(i,f) for i,f in tasks if i not in done][:limit]:
                if not self._resource():break
                self._update(current=id);result=fn();self._mark(id,result)
                if self.pause_flag.is_set():break
            if self.state.get("source")=="bim" and mode!="auditado":
                success=not self.pause_flag.is_set() and (mode=="triagem" or any(r.get("state")=="candidate_registered" for task in self.state["completed"] for r in task["result"].get("full_reports",[])))
                self.campaign.finish(success,self._metadata_pending(),"sem novo motor aprovado" if not success else None)
            self._update(state="paused" if self.pause_flag.is_set() else "completed",current=None,lease=None)
        except (ValueError,OSError,RuntimeError) as exc:
            self.campaign.finish(False,self._metadata_pending(),str(exc));self._update(state="held",reason=str(exc)[:220],lease=None)
        except Exception as exc:
            self.campaign.finish(False,self._metadata_pending(),str(exc));self._update(state="error",reason=type(exc).__name__+": "+str(exc)[:180],lease=None)
