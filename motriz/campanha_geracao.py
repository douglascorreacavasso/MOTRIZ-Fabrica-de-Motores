"""Budgeted native campaign gate. No process creation, DB or network access."""
import pathlib,json,os,time,threading,hashlib,secrets
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
class Campaign:
    def __init__(self,root):
        self.root=pathlib.Path(root);self.path=self.root/"bim-campaign.json";self.seedpath=self.root/"used-seeds.json";self.lock=threading.RLock()
        self.data={"enabled":False,"status":"disabled","mode":None,"batch_size":0,"max_batches":0,"used_batches":0,"deadline":0,"seeds":[],"consumed":[],"manual_paused":False,"events":[]}
        self.seeds={}
        for file,field in [(self.path,"data"),(self.seedpath,"seeds")]:
            if file.exists():
                d=json.loads(file.read_text("utf8"))
                if d.get("schema")!=1 or d.get("sha256")!=digest(d.get("data")):raise ValueError("checkpoint de campanha inválido")
                setattr(self,field,d["data"])
    def _save(self,path,data):
        self.root.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(".tmp")
        with tmp.open("w",encoding="utf8") as f:json.dump({"schema":1,"data":data,"sha256":digest(data)},f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    def reserve_seed(self,seed,origin):
        with self.lock:
            if seed is None:
                for _ in range(100):
                    seed=secrets.randbelow(2**31)
                    if str(seed) not in self.seeds:break
            if type(seed) is not int or not 0<=seed<=2**31-1 or str(seed) in self.seeds:raise ValueError("semente repetida ou inválida")
            self.seeds[str(seed)]={"source":origin,"at":time.time(),"state":"reservada_antes_de_execucao"};self._save(self.seedpath,self.seeds);return seed
    def authorize(self,d):
        if not isinstance(d,dict) or d.get("confirmed") is not True or type(d.get("enabled")) is not bool:raise ValueError("confirmação campanha")
        with self.lock:
            if not d["enabled"]:
                self.data.update(enabled=False,status="disabled",manual_paused=True);self._save(self.path,self.data);return self.status(False)
            if set(d)!={"confirmed","enabled","mode","batch_size","max_batches","max_minutes","seeds"} or d["mode"] not in ("triagem","series-r24"):raise ValueError("escopo campanha")
            b,n,m=d["batch_size"],d["max_batches"],d["max_minutes"];ss=d["seeds"]
            if any(type(k) is not int for k in (b,n,m)) or not 1<=b<=3 or not 1<=n<=10 or not 1<=m<=60 or not isinstance(ss,list):raise ValueError("orçamento")
            if d["mode"]=="series-r24":
                if b!=1 or not 1<=len(ss)<=n or any(type(s) is not int or not 0<=s<=2**31-1 or str(s) in self.seeds for s in ss) or len(set(ss))!=len(ss):raise ValueError("sementes exclusivas")
            elif ss:raise ValueError("triagem não usa seeds")
            if self.data.get("enabled") and self.data.get("status")=="running":raise ValueError("campanha em execução")
            self.data={"enabled":True,"status":"ready","mode":d["mode"],"batch_size":b,"max_batches":min(n,len(ss)) if ss else n,"used_batches":0,"deadline":time.time()+m*60,"seeds":ss,"consumed":[],"manual_paused":False,"events":[]}
            self._save(self.path,self.data);return self.status(True)
    def status(self,has_metadata):
        with self.lock:
            d=dict(self.data);remaining=max(0,d["max_batches"]-d["used_batches"])
            expired=time.time()>=d["deadline"];eligible=d["enabled"] and d["status"]=="ready" and not d["manual_paused"] and remaining and not expired
            next_seed=next((s for s in d["seeds"] if s not in d["consumed"] and str(s) not in self.seeds),None)
            pending=bool(eligible and (has_metadata if d["mode"]=="triagem" else next_seed is not None))
            return {"enabled":d["enabled"],"mode":d["mode"],"status":"expired" if d["enabled"] and expired else d["status"],"remaining":remaining,"next_seed":next_seed if d["mode"]=="series-r24" else None,"batch_size":d["batch_size"],"manual_paused":d["manual_paused"],"pending":pending,"used_seed_count":len(self.seeds),"deadline":d["deadline"]}
    def reserve_batch(self,mode,batch,seed,has_metadata):
        with self.lock:
            st=self.status(has_metadata)
            if not st["pending"] or mode!=st["mode"] or batch!=st["batch_size"] or (mode=="series-r24" and seed!=st["next_seed"]):raise ValueError("campanha não elegível")
            if mode=="series-r24":self.reserve_seed(seed,"bim-campanha");self.data["consumed"].append(seed)
            self.data["used_batches"]+=1;self.data["status"]="running";self.data["events"].append({"event":"reserved","seed":seed,"at":time.time()});self._save(self.path,self.data)
    def finish(self,success,has_metadata,reason=None):
        with self.lock:
            if self.data["status"]!="running":return
            self.data["events"].append({"event":"result","ok":bool(success),"reason":str(reason or "")[:120],"at":time.time()})
            self.data["status"]="ready" if success else "held"
            if success and self.data["mode"]=="triagem" and not has_metadata:self.data["status"]="completed"
            if self.data["used_batches"]>=self.data["max_batches"]:self.data["status"]="completed" if success else "held"
            self._save(self.path,self.data)
    def manual_pause(self):
        with self.lock:
            self.data["manual_paused"]=True;self.data["status"]="held";self._save(self.path,self.data)
    def recovery(self,mode):
        # A consumed series seed is never regenerated after reboot; held for review.
        with self.lock:
            if self.data["status"]=="running" and mode=="series-r24":
                self.data["status"]="held";self.data["events"].append({"event":"interrupted_series_no_repeat","at":time.time()});self._save(self.path,self.data)
