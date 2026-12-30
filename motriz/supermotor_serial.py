"""Native typed serial workshop; one audited profile, extensible only by explicit code/manifest."""
import hashlib,json,pathlib,shutil,threading
from . import contrato as C, provas as P
from .criativo import guard
from .fila_experiencias import Fila,digest
MANIFEST = {
  "detector-necessidade-inventario": {
    "motor.json": "b58af254ce944203aeabce073f9ce3cc333b7ab74c447352723d75f20584d18b",
    "motor.py": "715e0b2bfc7f0c25424f3b569257b2900128ee4f11df34bb1a04b7f020eab1ef",
    "prova_de_fabrica.json": "b039751c4f645def5d0b675772c7ad7252dbd6d0899d45ea8e1c2f1538f6fd88"
  },
  "qualificacao-evidencia-candidato": {
    "motor.json": "442f8c0865415865b743add82005b62bfeb14a3b414caacc18b8e570f405a157",
    "motor.py": "e45ccd54fa2d59d19dc42caa556d2327c3f520a77f7ceb9e75cf282630b0b257",
    "prova_de_fabrica.json": "b66af844f784b2c2d42d41df467199c37385b7c7b1df77759f0bc487dca5a087"
  },
  "supermotor-proveniencia-serial": {
    "estagio_detector.py": "715e0b2bfc7f0c25424f3b569257b2900128ee4f11df34bb1a04b7f020eab1ef",
    "estagio_qualificacao.py": "e45ccd54fa2d59d19dc42caa556d2327c3f520a77f7ceb9e75cf282630b0b257",
    "estagio_reconciliacao.py": "0322132187bdec64ddf28f532481f7402276f57594864c7a1c6ef1ca4c15c048",
    "motor.json": "bcea76309680d0b61afd82e031318fb3e8a999e5c129b5abe0a9d2c99db5ae07",
    "motor.py": "1a98c5c2e2f9d8c594f6562f5a2af9d5c78a8d7e7a407da84052160af0f402e8",
    "prova_de_fabrica.json": "0cf48cabde0999d4fd9201a28ba9b99bd1c4791f3ab466b93e3ac09ce2857058"
  },
  "catalogo-reconciliacao-proveniencia": {
    "motor.json": "f6f57a0b478eb7e9f07452faed6f2e897f8a1783510c2fe305338694630fa22a",
    "motor.py": "0322132187bdec64ddf28f532481f7402276f57594864c7a1c6ef1ca4c15c048",
    "prova_de_fabrica.json": "72d148781a275fdb96ab419df05abe750a5be5bd6519d3e0bda333d4bcba08d6"
  }
}
STAGES=["detector-necessidade-inventario","catalogo-reconciliacao-proveniencia","qualificacao-evidencia-candidato"]
SUPER="supermotor-proveniencia-serial"
REPORTS={"proof-supermotor.json":"7946038b8c6c08b59aacbb78cc51ee3f9335bad4e097b92f78910ea65e98288d","proof-reconciliacao.json":"924ca6e81e7909421a98654cb0ec7cfdad0a19c41922e24b03b02a410a43c970","proof-neural-negative.json":"99f09547ab9bea553165ac7db0f03aecdafcfaeaabfb9368ec84e8b5d9e8a3f2"}
TYPES=["inventario.contexto/v1","inventario.triplo/v1","inventario.reconciliado/v1","inventario.qualificacao/v1"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Workshop:
    def __init__(self,fab):
        self.fab=fab;self.root=pathlib.Path(fab.raiz).resolve();self.bundle=self.root/"experiencias"/"supermotor-r1"/"bundle";self.lock=threading.RLock();self.fila=Fila(fab.dir_dados)
    def _folder(self,root,slug):return root/"motores"/slug/"0.1.0"
    def _verify(self,folder,slug,proof_required=True):
        if not folder.is_dir() or folder.resolve()!=folder:raise ValueError("pacote ausente/redirecionado: "+slug)
        for name,h in MANIFEST[slug].items():
            if name=="prova_de_fabrica.json" and not proof_required:continue
            p=folder/name
            if not p.is_file() or p.resolve()!=p or sha(p)!=h:raise ValueError("hash divergente: "+slug+"/"+name)
    def _rows(self,slug):
        return self.fab.b.q("SELECT versao,estado FROM versoes WHERE slug=?",(slug,))
    def status(self):
        stages=[]
        for i,s in enumerate(STAGES):
            try:self._verify(self._folder(self.bundle,s),s);bundle=True;bundle_error=None
            except (ValueError,OSError) as e:bundle=False;bundle_error=str(e)
            rows=self._rows(s);stages.append({"slug":s,"version":"0.1.0","input":TYPES[i],"output":TYPES[i+1],"bundle_verified":bundle,"bundle_error":bundle_error,"registered":any(x["versao"]=="0.1.0" for x in rows),"proved":bool(self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(s,"0.1.0")))})
        return {"profile":"proveniencia-r1","stages":stages,"candidate":SUPER,"registered":bool(self._rows(SUPER)),"queue":self.fila.status(),"limits":{"min_stages":3,"max_stages":3,"activation":False,"network":False,"profile_scope":"single audited R1; future profiles require explicit contracts"}}
    def _check_order(self,stages):
        if stages!=STAGES:raise ValueError("três estágios tipados em ordem compatível obrigatórios")
    def prepare(self,d):
        if not isinstance(d,dict) or set(d)!={"confirmed","stages"} or d["confirmed"] is not True:raise ValueError("confirmação")
        self._check_order(d["stages"])
        with self.lock:
            for name,h in REPORTS.items():
                p=self.bundle.parent/name
                if not p.is_file() or p.resolve()!=p or sha(p)!=h:raise ValueError("recibo externo ausente ou divergente")
            runtime_super=json.loads((self.bundle.parent/"proof-supermotor.json").read_text("utf8"))
            runtime_recon=json.loads((self.bundle.parent/"proof-reconciliacao.json").read_text("utf8"))
            if runtime_recon.get("frozen_executor") is not True or not all(x.get("frozen_example") is True for x in runtime_super.get("motors",{}).values()):raise ValueError("recibo de runtime não aprovado")
            # preflight all packages before modifications
            for s in [*STAGES,SUPER]:
                self._verify(self._folder(self.bundle,s),s)
                existing=self._rows(s);dst=self._folder(self.root,s)
                if existing:
                    if not any(x["versao"]=="0.1.0" for x in existing):raise ValueError("versão existente diferente")
                    self._verify(dst,s,False)
                    if not self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(s,"0.1.0")):raise ValueError("pai sem prova")
                elif dst.exists():
                    self._verify(dst,s,False)
                    hist=dst/"prova_de_fabrica_origem_publica.json"
                    if hist.exists():
                        if hist.resolve()!=hist or sha(hist)!=MANIFEST[s]["prova_de_fabrica.json"]:raise ValueError("recuperação parcial divergente")
                    else:self._verify(dst,s)
            # independent native proof on bundled code before saving any candidate.
            proofs={}
            for s in [*STAGES,SUPER]:
                guard();p=self._folder(self.bundle,s);q=P.rodar_provas(str(p))
                if q.get("aprovado") is not True or not all(x.get("ok") is True for x in q.get("provas",[])):raise ValueError("prova nativa recusada: "+s)
                proofs[s]=q
            new=[]
            for s in [*STAGES,SUPER]:
                if self._rows(s):continue
                src=self._folder(self.bundle,s);dst=self._folder(self.root,s)
                if not dst.exists():shutil.copytree(src,dst)
                original=dst/"prova_de_fabrica.json";hist=dst/"prova_de_fabrica_origem_publica.json"
                if hist.exists():
                    if sha(hist)!=MANIFEST[s]["prova_de_fabrica.json"]:raise ValueError("recibo histórico existente divergente")
                else:shutil.copy2(original,hist)
                proof=dict(proofs[s],estado_distribuicao="candidata")
                original.write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf8")
                new.append(s)
            prev=self.fab.cfg
            try:
                self.fab.cfg=dict(prev,motores_embarcados_autorizados=[{"slug":s,"versao":"0.1.0"} for s in new])
                got=self.fab.registrar_embarcados()
                if set(got)!=set(new):raise ValueError("registro incompleto")
            finally:self.fab.cfg=prev
            # Only real recipe/parent/proof relations, additions are idempotent.
            recipe={"profile":"proveniencia-r1","stages":STAGES,"types":TYPES,"source_sha256":MANIFEST,"activated":False,"training":False}
            name="supermotor-proveniencia-r1";b=self.fab.b
            def node(kind,label,data):
                rows=b.q("SELECT id,dados FROM nos WHERE tipo=? AND nome=?",(kind,label))
                if rows:
                    if json.loads(rows[0]["dados"])!=data:raise ValueError("conflito de grafo")
                    return rows[0]["id"]
                return b.no(kind,label,data)
            def edge(x,y,k):
                if not b.q("SELECT 1 FROM arestas WHERE origem=? AND destino=? AND tipo=?",(x,y,k)):b.liga(x,y,k,1)
            n=node("receita_publica",name,recipe)
            for s in STAGES:
                j=node("estagio_publico",s+"@0.1.0",{"sha256":MANIFEST[s]["motor.py"],"version":"0.1.0"});edge(n,j,"usa_estagio")
            j=node("supermotor_publico",SUPER+"@0.1.0",{"sha256":MANIFEST[SUPER]["motor.py"],"version":"0.1.0"});edge(n,j,"produziu_candidato")
            reject=node("evidencia_neural_publica","supermotor-r1-holdout-negativo",{"training":100,"holdout":40,"neural_correct":25,"deterministic_correct":40,"false_positives":15,"accepted_for_deployment":False,"fallback":"deterministico","receipt_sha256":REPORTS["proof-neural-negative.json"]});edge(n,reject,"validacao_neural_negativa")
            # Persist native lifecycle for the actual generated/registered packages. Never invent Git publication.
            for s in [*STAGES,SUPER]:
                ident=digest(MANIFEST[s]);rec=MANIFEST[s]["prova_de_fabrica.json"]
                self.fila.ingest({"schema":"motriz-experience-inbox/1","records":[{"sha256":ident,"receipt_sha256":rec,"kind":"contract","label":s,"category":"validacao","origin":"proprio","authorized":True,"protected":False,"priority":90,"source_status":"generated"}]})
                chain=[
                  ("selecionado",{"receipt_sha256":rec,"reason":"perfil_serial_tipado"}),
                  ("melhorado",{"receipt_sha256":rec,"reason":"contrato_e_proveniencia_fixados"}),
                  ("testado",{"receipt_sha256":digest(proofs[s]),"factory_verified":True}),
                  ("aprovado",{"receipt_sha256":digest(proofs[s]),"factory_verified":True,"runtime_verified":True,"runtime_receipt_sha256":REPORTS["proof-reconciliacao.json" if s==STAGES[1] else "proof-supermotor.json"]}),
                  ("registrado",{"receipt_sha256":digest(proofs[s]),"slug":s,"version":"0.1.0"})]
                order=["descoberto","selecionado","melhorado","testado","aprovado","registrado","publicado"]
                for state,ev in chain:
                    current=self.fila.current(ident)
                    if current=="hold":break
                    if order.index(current)<order.index(state):self.fila.transition(ident,state,ev)
            out=pathlib.Path(self.fab.dir_dados)/"exportados";out.mkdir(parents=True,exist_ok=True)
            receipt={"recipe":recipe,"proofs":proofs,"scope":"native factory reexecution; no automatic activation"}
            (out/"supermotor-proveniencia-r1-evidencias.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf8")
            arq=self.fab.exportar(SUPER)
            return {"state":"candidate","registered":new,"proofs":{s:len(p.get("provas",[])) for s,p in proofs.items()},"package":pathlib.Path(arq["arquivo"]).name,"evidence":"supermotor-proveniencia-r1-evidencias.json","activated":False}
    def analyze(self,d):
        if not isinstance(d,dict) or set(d)!={"stages","dados"}:raise ValueError("entrada tipada")
        self._check_order(d["stages"])
        if not isinstance(d["dados"],dict):raise ValueError("dados")
        guard()
        p=self._folder(self.root,SUPER);self._verify(p,SUPER,False)
        if not self.fab.b.q("SELECT 1 FROM provas WHERE slug=? AND versao=? AND aprovado=1",(SUPER,"0.1.0")):raise ValueError("candidato sem prova")
        out=C.rodar(str(p),[{"entrada":{"dados":d["dados"]},"parametros":{}}],limite_s=20)
        return {"state":"analysis_only","result":out,"activated":False}
