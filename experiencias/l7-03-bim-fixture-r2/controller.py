"""Local-only, closed fixture controller; no BIM/desktop access or arbitrary execution."""
import pathlib,sys,json,hashlib,threading,time,urllib.request,urllib.error,os,re
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse
ROOT=pathlib.Path(__file__).resolve().parent
FIXTURE_ID="details-sync-v2"
STEPS=["identificar","isolar","observar","sincronizar_estado","verificar","registrar"]
OP="fixture.details.plan.v2"
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def atomic(path,data):
    t=path.with_suffix(".tmp");t.write_bytes(data);os.replace(t,path)
class Refused(Exception):pass
class Workshop:
    def __init__(self,stage,source,provenance):
        self.stage=pathlib.Path(stage).resolve();self.stage.mkdir(exist_ok=False)
        self.source=pathlib.Path(source).resolve()
        self.provenance=json.loads(pathlib.Path(provenance).read_text(encoding="utf8"))
        for r in self.provenance:
            name="new_api_server.py" if r["role"]=="api" else pathlib.Path(r["source"]).name
            f=self.source/r["role"]/name
            if sha(f.read_bytes())!=r["sha256"]:raise ValueError("Pin incorreto "+name)
        for part in ("rules","recipe","meta","api"):sys.path.insert(0,str(self.source/part))
        from mre import MotorRegras,Regra,Observacao
        from cognicao31 import plan
        from receitas_v32 import replanejar
        from new_api_server import LocalServer,Operation,object_schema
        self.before=(ROOT/"fixture-base.html").read_bytes()
        if self.before.count(b'<button id="details">')!=1 or self.before.count(b'panel.hidden=!panel.hidden;')!=1:raise ValueError("Fixture base incorreta")
        self.after=self.before.replace(b'<button id="details">',b'<button id="details" aria-controls="details-panel" aria-expanded="false">').replace(b'panel.hidden=!panel.hidden;',b'panel.hidden=!panel.hidden;btn.setAttribute("aria-expanded",String(!panel.hidden));')
        self.before_sha=sha(self.before);self.after_sha=sha(self.after);self.f=self.stage/"fixture.html";self.f.write_bytes(self.before)
        self.lock=threading.RLock();self.events=[];self.plan=None;self.receipt=None;self.phase="initial"
        def operation(payload,ctx):
            native=MotorRegras()
            allow=Regra("fixture-scope",((("fixture",True),("missing_sync",True)),),"permitir:editar",2,"validado")
            deny=Regra("outside",((("fixture",False),),),"proibir:editar",1,"validado")
            for rule in (allow,deny):native.autorizar(rule)
            obs=[Observacao("fixture",payload["fixture_scope"],"fixture evidence"),Observacao("missing_sync",payload["missing_sync"],"DOM evidence")]
            if payload["conflict"]:obs.append(Observacao("fixture",not payload["fixture_scope"],"contradiction"))
            decision=native.decidir([allow,deny],obs,"editar")
            if decision!="permitido":return {"decision":decision,"steps":[],"native_rules":True}
            m=plan(goal="candidato",limited=True,budget=128)
            if m["estado"]!="plano_simbolico" or "extrair_limitado" not in m["passos"]:return {"decision":"abster","steps":[]}
            actions=[{"nome":s,"requer":[STEPS[i-1]] if i else [],"impede":[],"acrescenta":[s],"remove":[],"custo":1} for i,s in enumerate(STEPS)]
            rec=replanejar({"fatos":STEPS,"atual":dict.fromkeys(STEPS,False),"objetivo":{"registrar":True},"acoes":actions,"bloqueadas":["sincronizar_estado"] if payload["block_edit"] else [],"max_expansoes":32})
            if rec["estado"]!="plano_encontrado":return {"decision":"abster","steps":[],"native_rules":True,"metacognition":m,"recipe":rec}
            return {"decision":"permitido","steps":rec["passos"],"native_rules":True,"metacognition":m,"recipe":rec}
        schema=object_schema({"fixture":{"type":"string","enum":[FIXTURE_ID]},"fixture_scope":{"type":"boolean"},"missing_sync":{"type":"boolean"},"conflict":{"type":"boolean"},"block_edit":{"type":"boolean"}})
        self.api=LocalServer(0,operations=[Operation(OP,"Plan fixed ARIA state synchronization in authorial fixture",schema,operation,False,"pinned rules, metacognition and recipe, no desktop access")],scope=[OP])
        self.api_thread=threading.Thread(target=self.api.serve_forever,daemon=True);self.api_thread.start()
    def api_req(self,path,data=None,authorized=True):
        hdr={"Authorization":"Bearer "+self.api.token} if authorized else {}
        if data is not None:hdr["Content-Type"]="application/json"
        try:
            with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:"+str(self.api.server_port)+path,data=None if data is None else canonical(data),headers=hdr),timeout=5) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def job(self,payload):
        code,j=self.api_req("/api/jobs",{"operation":OP,"input":payload})
        if code!=202:return code,j
        for _ in range(200):
            s,b=self.api_req("/api/jobs/"+j["id"])
            if b.get("status") not in ("queued","running"):return s,b
            time.sleep(.03)
        raise Refused("New API timeout")
    def event(self,kind):
        self.events.append({"seq":len(self.events)+1,"event":kind,"phase":self.phase,"fixture_sha":self.current_sha(),"plan_sha":self.plan["sha"] if self.plan else None})
        atomic(self.stage/"trace.json",canonical(self.events))
    def current_sha(self):return sha(self.f.read_bytes())
    def state(self):return {"phase":self.phase,"plan":self.plan,"receipt":self.receipt,"fixture_sha":self.current_sha()}
    def receipt_for(self,kind,**kw):
        data={"schema":"l7-03.fixture-receipt.v2","kind":kind,"plan_sha":self.plan["sha"],"before_sha":self.before_sha,"candidate_sha":self.after_sha,"current_sha":self.current_sha(),"desktop_access":False,**kw}
        self.receipt={**data,"receipt_sha":sha(canonical(data))}
        self.event(kind)
    def reject(self,reason,phase=None):
        if phase:self.phase=phase
        self.event("refused")
        return 409,{**self.state(),"error":reason}
    def route(self,path,data):
        with self.lock:
            if type(data) is not dict:return 422,{"error":"Contrato inválido"}
            if path=="/api/plan":
                if set(data)!={"observation"} or type(data["observation"]) is not dict:return 422,{"error":"Contrato inválido"}
                o=data["observation"]
                if self.current_sha()!=self.before_sha or self.phase=="applied-pending":return self.reject("Fixture fora da revisão inicial")
                if set(o)!={"sha","controls","expanded","hidden","label","box"} or o["sha"]!=self.before_sha or o["controls"] is not None or o["expanded"] is not None or o["hidden"] is not True or o["label"]!="Ver detalhes" or not isinstance(o["box"],list) or len(o["box"])!=4 or not all(type(v) in (float,int) and 0<=v<2000 for v in o["box"]) or min(o["box"][2:])<=0:
                    return self.reject("Observação conflitante ou fora do fixture")
                code,b=self.job({"fixture":FIXTURE_ID,"fixture_scope":True,"missing_sync":True,"conflict":False,"block_edit":False})
                r=b.get("result",{})
                if code!=200 or b.get("status")!="completed" or r.get("decision")!="permitido" or r.get("steps")!=STEPS:return self.reject("Plano não comprovado")
                p={"fixture":FIXTURE_ID,"why":"O botão muda a visibilidade mas não informa o estado expandido às tecnologias assistivas.","target":"#details ↔ #details-panel","steps":r["steps"],"meta_steps":r["metacognition"]["passos"],"before_sha":self.before_sha,"after_sha":self.after_sha,"observation_sha":sha(canonical(o)),"box":o["box"],"job_id":b["id"],"change":["aria-controls=details-panel","aria-expanded=false no início","sincronizar aria-expanded após alternar painel"],"scope":"somente fixture próprio; reversível"}
                self.plan={**p,"sha":sha(canonical(p))};self.receipt=None;self.phase="planned";self.event("planned");return 200,self.state()
            if path not in ("/api/apply","/api/verify","/api/rollback"):return 404,{"error":"Operação inexistente"}
            expected={"plan_sha","post"} if path=="/api/verify" else {"plan_sha","confirmed"}
            if set(data)!=expected or (path!="/api/verify" and data["confirmed"] is not True):return 422,{"error":"Confirmação/contrato inválido"}
            if not self.plan or data["plan_sha"]!=self.plan["sha"]:return self.reject("Hash do plano não corresponde")
            if path=="/api/apply":
                if self.phase!="planned":return self.reject("Plano não está pronto")
                if self.current_sha()!=self.before_sha:return self.reject("Pré-condição falhou: bytes alterados, não sobrescritos","conflict-before")
                atomic(self.f,self.after)
                if self.current_sha()!=self.after_sha:return self.reject("Pós-condição de bytes falhou","conflict-after")
                self.phase="applied-pending";self.receipt_for("applied-pending",verified=False);return 200,self.state()
            if path=="/api/verify":
                if self.phase!="applied-pending":return self.reject("Candidato não aguardava verificação")
                if self.current_sha()!=self.after_sha:return self.reject("Arquivo mudou externamente; preservado","conflict-after")
                snap={"controls":"details-panel","expanded":"false","hidden":True,"label":"Ver detalhes","box":self.plan["box"]}
                opened={**snap,"expanded":"true","hidden":False}
                good={"sha":self.after_sha,"initial":snap,"open":opened,"closed":snap}
                if data["post"]!=good:
                    atomic(self.f,self.before);self.phase="rolled-back-failed-post"
                    self.receipt_for("automatic-rollback",verified=False,restored_exact=self.current_sha()==self.before_sha)
                    return 409,{**self.state(),"error":"Pós-condição recusada; bytes originais restaurados"}
                self.phase="verified";self.receipt_for("verified",verified=True,geometry_equal=True,state_sync=True);return 200,self.state()
            if path=="/api/rollback":
                if self.phase not in ("verified","applied-pending","conflict-after"):return self.reject("Nada para restaurar")
                if self.current_sha()!=self.after_sha:return self.reject("Conflito após aplicação: não sobrescrito","conflict-after")
                atomic(self.f,self.before);self.phase="rolled-back";self.receipt_for("rollback",verified=True,restored_exact=self.current_sha()==self.before_sha);return 200,self.state()
    def web(self):
        workshop=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def send(self,code,data,mime):
                self.send_response(code);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-src 'self'; frame-ancestors 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'");self.end_headers();self.wfile.write(data)
            def reply(self,code,obj):self.send(code,canonical(obj),"application/json")
            def do_GET(self):
                path=urlparse(self.path).path
                if path=="/api/status":
                    with workshop.lock:return self.reply(200,workshop.state())
                files={"/":ROOT/"index.html","/app.js":ROOT/"app.js","/fixture.html":workshop.f}
                if path not in files:return self.reply(404,{"error":"Rota inexistente"})
                return self.send(200,files[path].read_bytes(),"text/javascript; charset=utf-8" if path=="/app.js" else "text/html; charset=utf-8")
            def do_POST(self):
                path=urlparse(self.path).path;origin="http://127.0.0.1:"+str(self.server.server_port)
                try:n=int(self.headers.get("Content-Length") or 0)
                except ValueError:return self.reply(403,{"error":"Contrato inválido"})
                if self.headers.get("Origin")!=origin or self.headers.get("X-Fixture-UI")!="1" or self.headers.get("Content-Type")!="application/json" or not 1<=n<=8192:return self.reply(403,{"error":"Origem/contrato local inválido"})
                try:data=json.loads(self.rfile.read(n))
                except ValueError:return self.reply(422,{"error":"JSON inválido"})
                try:code,body=workshop.route(path,data);return self.reply(code,body)
                except (ValueError,Refused,KeyError):return self.reply(409,{"error":"Operação não comprovada"})
        self.http=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.http_thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.http_thread.start();return "http://127.0.0.1:"+str(self.http.server_port)
    def close(self):
        if hasattr(self,"http"):self.http.shutdown();self.http.server_close();self.http_thread.join(3)
        self.api.shutdown();self.api.server_close();self.api_thread.join(3)
