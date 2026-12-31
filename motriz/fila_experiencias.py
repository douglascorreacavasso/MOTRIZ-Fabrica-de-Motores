"""Append-only hash-linked candidate workflow; metadata only, never executes content."""
import json, hashlib, pathlib, os, re, threading, heapq
STATES=("descoberto","selecionado","melhorado","testado","aprovado","registrado","publicado")
HASH=re.compile(r"[a-f0-9]{64}\Z")
LABEL=re.compile(r"[a-zA-Z0-9_-]{1,80}\Z")
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def hashok(x):return isinstance(x,str) and HASH.fullmatch(x) is not None
class Fila:
    def __init__(self,basedir):
        self.root=pathlib.Path(basedir).resolve()/"fila_experiencias"
        self.lock=threading.RLock()
        self.ledger=self.root/"ledger.json"
    def _read_replayed(self):
        if not self.ledger.exists():return {"schema":1,"events":[]},{}
        d=json.loads(self.ledger.read_text("utf8"))
        if d.get("schema")!=1 or not isinstance(d.get("events"),list):raise ValueError("fila inválida")
        return d,self._replay(d)
    def _read(self):
        return self._read_replayed()[0]
    def _replay(self,d):
        rows={};prev="0"*64;seen=set()
        for e in d["events"]:
            raw={k:v for k,v in e.items() if k!="event_sha256"}
            if e.get("prev")!=prev or e.get("event_sha256")!=digest(raw) or e["event_sha256"] in seen:raise ValueError("cadeia de eventos divergente")
            sid=e["id"];st=e["state"]
            if not hashok(sid):raise ValueError("id")
            old=rows.get(sid)
            if st=="descoberto":
                if old:raise ValueError("duplicado")
                rows[sid]={"id":sid,"state":st,"metadata":e["evidence"],"last_evidence":e["evidence"]}
            elif st=="hold":
                if not old or old["state"]=="hold":raise ValueError("transição hold")
                rows[sid]=dict(old,state=st,last_evidence=e["evidence"],resume_state=old["state"])
            elif st in STATES:
                if not old:raise ValueError("transição inválida")
                if old["state"]=="hold":
                    if st!=old.get("resume_state") or e["evidence"].get("resume_confirmed") is not True:raise ValueError("retomada inválida")
                elif STATES.index(st)!=STATES.index(old["state"])+1:
                    # A contract-only review may test the supplied candidate without
                    # falsely claiming an improvement occurred.
                    ev=e["evidence"]; receipt=ev.get("review_receipt")
                    if not (old["state"]=="selecionado" and st=="testado" and
                            old["metadata"].get("kind")=="contract" and ev.get("review_only") is True and
                            ev.get("factory_verified") is True and ev.get("fixture_only") is True and hashok(ev.get("receipt_sha256")) and
                            isinstance(receipt,dict) and digest(receipt)==ev["receipt_sha256"] and receipt.get("candidate_id")==sid and
                            receipt.get("registered") is False and receipt.get("activated") is False and receipt.get("published") is False and
                            type(ev.get("checks")) is int and type(ev.get("passed_checks")) is int and 0<ev["checks"]==ev["passed_checks"]<=100):
                        raise ValueError("transição inválida")
                rows[sid]=dict(old,state=st,last_evidence=e["evidence"])
            else:raise ValueError("estado")
            seen.add(e["event_sha256"]);prev=e["event_sha256"]
        return rows
    def _append(self,d,sid,state,evidence):
        prev=d["events"][-1]["event_sha256"] if d["events"] else "0"*64
        e={"id":sid,"state":state,"evidence":evidence,"prev":prev};e["event_sha256"]=digest(e);d["events"].append(e)
    def _save(self,d):
        self._replay(d);self.root.mkdir(parents=True,exist_ok=True)
        temp=self.ledger.with_name("ledger.tmp")
        with temp.open("w",encoding="utf8") as h:
            json.dump(d,h,ensure_ascii=False,separators=(",",":"));h.flush();os.fsync(h.fileno())
        os.replace(temp,self.ledger)
    def ingest(self,payload):
        if not isinstance(payload,dict) or payload.get("schema")!="motriz-experience-inbox/1" or not isinstance(payload.get("records"),list) or len(payload["records"])>10000:raise ValueError("inbox")
        with self.lock:
            d=self._read();known=self._replay(d);added=duplicates=held=0
            allowed={"sha256","receipt_sha256","kind","label","category","origin","authorized","protected","priority","source_status"}
            for e in payload["records"]:
                if not isinstance(e,dict) or set(e)!=allowed or not all(hashok(e.get(k)) for k in ("sha256","receipt_sha256")):raise ValueError("metadados incompletos")
                if e.get("authorized") is not True or e.get("protected") is not False or e.get("origin") not in ("proprio","publico"):held+=1;continue
                if e.get("kind") not in ("metadata","contract","proof") or e.get("source_status") not in ("extracted","duplicate_extracted_reference","generated") or not all(isinstance(e.get(k),str) and LABEL.fullmatch(e[k]) for k in ("label","category")) or type(e.get("priority")) is not int or not 0<=e["priority"]<=100:raise ValueError("metadado restrito")
                sid=e["sha256"]
                if sid in known:duplicates+=1;continue
                self._append(d,sid,"descoberto",e);known[sid]={"state":"descoberto"};added+=1
            if added:self._save(d)
            return {"added":added,"duplicates":duplicates,"held_outside_scope":held,"count":len(known)}
    def ingest_local(self):
        files=sorted(self.root.glob("inbox*.json"))
        if not files or len(files)>64:raise ValueError("inbox local ausente ou limite")
        totals={"added":0,"duplicates":0,"held_outside_scope":0,"count":0}
        for p in files:
            if not p.is_file() or p.resolve()!=p or p.stat().st_size>10000000:raise ValueError("inbox local inválido")
            x=self.ingest(json.loads(p.read_text("utf-8-sig")))
            for k in ("added","duplicates","held_outside_scope"):totals[k]+=x[k]
            totals["count"]=x["count"]
        return totals
    def transition(self,sid,state,evidence):
        # Workflow evidence is not a proof gate; callers must be audited native pipeline.
        if not hashok(sid) or not isinstance(evidence,dict) or not hashok(evidence.get("receipt_sha256")):raise ValueError("recibo obrigatório")
        if state in ("testado","aprovado") and evidence.get("factory_verified") is not True:raise ValueError("prova nativa obrigatória")
        if state=="aprovado" and evidence.get("runtime_verified") is not True:raise ValueError("runtime obrigatório")
        if state=="registrado" and not (LABEL.fullmatch(str(evidence.get("slug",""))) and re.fullmatch(r"\d+\.\d+\.\d+",str(evidence.get("version","")))):raise ValueError("identidade do catálogo")
        if state=="publicado" and not re.fullmatch(r"[a-f0-9]{40}",str(evidence.get("git_commit",""))):raise ValueError("commit Git")
        if state=="hold" and not isinstance(evidence.get("reason"),str):raise ValueError("motivo")
        with self.lock:
            d=self._read();rows=self._replay(d)
            if sid not in rows:raise ValueError("desconhecido")
            if rows[sid]["state"]==state and rows[sid]["last_evidence"]==evidence:return {"added":0}
            self._append(d,sid,state,evidence);self._save(d);return {"added":1,"state":state}
    def commit_contract_review(self,sid,expected_head,expected_receipt,selection,result):
        """Atomic selected+tested or selected+hold; no registration/activation.
        Only called by the pinned contract-review processor, never by raw POST."""
        if not all(hashok(x) for x in (sid,expected_head,expected_receipt)) or not isinstance(selection,dict) or not isinstance(result,dict):
            raise ValueError("identidade de revisão")
        if selection.get("receipt_sha256")!=expected_receipt or selection.get("review_only") is not True or not hashok(selection.get("authorization_sha256")):
            raise ValueError("seleção não autorizada")
        if result.get("review_only") is not True or not hashok(result.get("receipt_sha256")) or result.get("fixture_only") is not True:
            raise ValueError("prova de revisão")
        receipt=result.get("review_receipt")
        if not isinstance(receipt,dict) or digest(receipt)!=result["receipt_sha256"] or receipt.get("candidate_id")!=sid or receipt.get("registered") is not False or receipt.get("activated") is not False or receipt.get("published") is not False:raise ValueError("recibo durável divergente")
        passed=result.get("factory_verified") is True and type(result.get("checks")) is int and type(result.get("passed_checks")) is int and 0<result["checks"]<=100 and result.get("passed_checks")==result["checks"]
        if not passed and not isinstance(result.get("reason"),str):raise ValueError("revisão não comprovada")
        with self.lock:
            d=self._read();rows=self._replay(d);head=d["events"][-1]["event_sha256"] if d["events"] else "0"*64
            row=rows.get(sid)
            if head!=expected_head or not row or row["state"] not in ("descoberto","selecionado") or row["metadata"].get("kind")!="contract" or row["metadata"].get("receipt_sha256")!=expected_receipt:
                raise ValueError("fila alterada ou revisão já iniciada")
            if row["state"]=="descoberto":self._append(d,sid,"selecionado",selection)
            self._append(d,sid,"testado" if passed else "hold",result)
            # One replay validation and one atomic replace, no partial selection.
            self._save(d)
            return {"state":"testado" if passed else "hold","id":sid,"receipt_sha256":d["events"][-1]["event_sha256"],"registered":False,"activated":False,"published":False}
    def pending_contract_count(self):
        with self.lock:
            return sum(x["state"] in ("descoberto","selecionado") and x["metadata"].get("kind")=="contract" for x in self._replay(self._read()).values())
    def pending_metadata(self,limit=3):
        with self.lock:
            rows=self._replay(self._read())
            pending=[x for x in rows.values() if x['state'] in ('descoberto','selecionado') and x['metadata']['kind']=='metadata']
            return sorted(pending,key=lambda x:(-x['metadata']['priority'],x['id']))[:limit]
    def current(self,sid):
        with self.lock:
            x=self._replay(self._read()).get(sid)
            return x['state'] if x else None
    def select_priority(self,confirmed):
        if confirmed is not True:raise ValueError("confirmação")
        with self.lock:
            d=self._read();rows=self._replay(d);selected=[]
            for sid,x in sorted(rows.items()):
                if x["state"]=="descoberto" and x["metadata"]["priority"]>=100:
                    e={"receipt_sha256":x["metadata"]["receipt_sha256"],"reason":"prioridade_levantamento_P0_sem_motor_inventado"}
                    self._append(d,sid,"selecionado",e);selected.append(sid)
            if selected:self._save(d)
            return {"selected":len(selected),"ids":selected}

    def status_bundle(self):
        """One fresh hash-chain validation, no cache. Consistent counts from one ledger revision."""
        with self.lock:
            d,rows=self._read_replayed();counts={s:0 for s in (*STATES,"hold")}
            metadata_pending=False;contract_pending=0
            for x in rows.values():
                counts[x["state"]]+=1
                if x["state"] in ("descoberto","selecionado"):
                    kind=x["metadata"]["kind"]
                    metadata_pending=metadata_pending or kind=="metadata"
                    contract_pending+=kind=="contract"
            sample=heapq.nsmallest(30,rows.values(),key=lambda x:(-x["metadata"]["priority"],x["id"]))
            status={"counts":counts,"total":len(rows),"event_count":len(d["events"]),"head":d["events"][-1]["event_sha256"] if d["events"] else None,"sample":[{"id":x["id"],"state":x["state"],"label":x["metadata"]["label"],"kind":x["metadata"]["kind"],"priority":x["metadata"]["priority"],"reason":x["last_evidence"].get("reason")} for x in sample]}
            return status,metadata_pending,contract_pending
    def status(self):
        return self.status_bundle()[0]
