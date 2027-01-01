"""Servidor local do Studio MOTRIZ (só 127.0.0.1)."""
import json, os, mimetypes, traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote
from .servico import Fabrica
from . import design as D, janela
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
def criar(fab, federacao_qa=None, contract_review_profile=None, structural_idea_profile=None):
    if federacao_qa is not None:
        from .federacao_r24 import FederacaoQA
        if type(federacao_qa) is not FederacaoQA:raise ValueError('perfil Federação QA explícito')
        federacao_qa.assert_runtime(fab)
    from .criativo import Criativo
    creative = Criativo(fab)
    from .geracao_r24 import Gerador
    gerador = Gerador(creative)
    from .supermotor_serial import Workshop
    serial = Workshop(fab)
    from .processador_fila import Processor
    processor = Processor(serial,gerador)
    if contract_review_profile is not None:
        from .contract_review_service import HostProfile
        if type(contract_review_profile) is not HostProfile:raise ValueError("perfil de revisão nativo explícito")
        processor.bind_contract_review(contract_review_profile.build(serial.fila,fab))
    from .idea_service import IdeaHostProfile
    if structural_idea_profile is None:structural_idea_profile=IdeaHostProfile.from_native_registry(fab)
    if structural_idea_profile is not None:
        if type(structural_idea_profile) is not IdeaHostProfile:raise ValueError("perfil de ideia estrutural explícito")
        processor.bind_structural_idea(structural_idea_profile.build(serial.fila,fab,creative))
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _env(self, obj, cod=200):
            b = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(cod); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def _host_ok(self):
            h = (self.headers.get("Host") or "").split(":")[0]
            return h in ("127.0.0.1", "localhost")
        def do_GET(self):
            if not self._host_ok(): return self._env({"erro": "host não permitido"}, 403)
            u = urlparse(self.path); p = unquote(u.path)
            try:
                if p in ("/api/fusao/status", "/api/fusao/catalog"):
                    from .fusao_unificada import CatalogoUnificado
                    view = CatalogoUnificado(fab.dir_dados, os.path.join(WEB, "fusao-public-catalog.json"))
                    try: return self._env(view.handle(p, u.query))
                    except ValueError: return self._env({"erro": "consulta de federacao invalida"}, 400)
                if p == "/api/supermotor/processor/status": return self._env(processor.status() | {"token":creative.token})
                if p == "/api/supermotor/status": return self._env(serial.status() | {"token":creative.token,"processor":processor.status()["processor"],"bim_authorized":processor.bim_authorized()})
                if p == "/api/cain/status": return self._env(creative.status())
                if p == "/api/cain/geracao-pacote":
                    from urllib.parse import parse_qs
                    name=(parse_qs(u.query).get("id") or [""])[0]; arq=gerador.package(name)
                    b=arq.read_bytes();self.send_response(200);self.send_header("Content-Type","application/octet-stream");self.send_header("Content-Disposition",f'attachment; filename="{name}.motor"');self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b);return
                if p == "/api/cain/pacote":
                    from urllib.parse import parse_qs
                    name = (parse_qs(u.query).get("id") or [""])[0]; arq = creative.package(name)
                    b = arq.read_bytes(); self.send_response(200)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Disposition", "attachment; filename="+arq.name)
                    self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
                if p == "/api/motores": return self._env(fab.motores())
                if p == "/api/resumo-catalogo": return self._env(fab.resumo_catalogo())
                if p.startswith("/api/motor/"): return self._env(fab.detalhe(p.split("/")[-1]))
                if p == "/api/trabalhos": return self._env(list(fab.trabalhos.values())[-30:])
                if p.startswith("/api/trabalho/"): return self._env(fab.trabalhos.get(p.split("/")[-1], {"erro": "não existe"}))
                if p == "/api/programas": return self._env(fab.programas())
                if p == "/api/grafo": return self._env(fab.grafo())
                if p == "/api/conexoes": return self._env(fab.conexoes())
                if p == "/api/design": return self._env({"cores": D.CORES, "conceitos": D.CONCEITOS, "regras": D.REGRAS})
                if p == "/api/retornos": return self._env(fab.b.q("SELECT * FROM retorno ORDER BY id DESC LIMIT 20"))
                if p == "/api/config": return self._env(fab.cfg | {"raizes": fab.raizes(), "raizes_publicas": fab.raizes_publicas(), "privados": len(fab.privados())})
                if p == "/api/ultima_extracao": return self._env(fab.ultima_extracao())
                if p == "/api/ultima_ativacao":
                    f_ = os.path.join(fab.dir_dados, "ultima_ativacao.json"); return self._env(json.load(open(f_, encoding="utf-8")) if os.path.exists(f_) else None)
                if p == "/api/baixar":  # só arquivos gerados pela fábrica em dados/exportados
                    from urllib.parse import parse_qs
                    nome = (parse_qs(u.query).get("arquivo") or [""])[0]; base = os.path.join(fab.dir_dados, "exportados")
                    arq = os.path.normpath(os.path.join(base, nome))
                    if not arq.startswith(os.path.normpath(base) + os.sep) or not os.path.isfile(arq): return self._env({"erro": "arquivo não encontrado"}, 404)
                    b = open(arq, "rb").read(); self.send_response(200)
                    self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document" if arq.endswith(".docx") else "application/octet-stream")
                    from urllib.parse import quote
                    self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(os.path.basename(arq))}")
                    self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
            except Exception as e:
                traceback.print_exc(); return self._env({"erro": f"{type(e).__name__}: {e}"}, 400)
            arq = os.path.normpath(os.path.join(WEB, p.lstrip("/") or "index.html"))
            if not arq.startswith(WEB) or not os.path.isfile(arq): arq = os.path.join(WEB, "index.html")
            b = open(arq, "rb").read(); self.send_response(200)
            self.send_header("Content-Type", (mimetypes.guess_type(arq)[0] or "text/plain") + ("; charset=utf-8" if arq.endswith((".html", ".js", ".css")) else ""))
            self.send_header("Cache-Control", "no-cache")  # depois de atualizar o MOTRIZ a tela nova aparece sem precisar limpar o cache
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_POST(self):
            if not self._host_ok(): return self._env({"erro": "host não permitido"}, 403)
            p = urlparse(self.path).path; n = int(self.headers.get("Content-Length") or 0)
            if p == "/api/fusao/eco-fixture":
                origem = "http://"+self.headers.get("Host", "")
                if self.headers.get("Origin") != origem or self.headers.get("X-CAIN-CSRF") != creative.token:
                    return self._env({"erro":"origem/token inválidos"},403)
                if not 0 < n <= 64: return self._env({"erro":"entrada limitada"},400)
                try:
                    if json.loads(self.rfile.read(n)) != {"confirmed":True}: return self._env({"erro":"confirmação explícita exigida"},400)
                    from .fusao_unificada import eco_fixture
                    return self._env(eco_fixture(fab.raiz))
                except Exception: return self._env({"erro":"prova pública ECO indisponível ou divergente"},409)
            if p.startswith("/api/fusao/"): return self._env({"erro":"federacao somente leitura"}, 405)
            if p.startswith("/api/supermotor/"):
                origem = "http://"+self.headers.get("Host", "")
                if self.headers.get("Origin") != origem or self.headers.get("X-CAIN-CSRF") != creative.token:return self._env({"erro":"origem/token inválidos"},403)
                if not 0<n<=2000000:return self._env({"erro":"limite de entrada"},400)
                try:
                    d=json.loads(self.rfile.read(n))
                    if p=="/api/supermotor/processor/start":return self._env(processor.start(d))
                    if p=="/api/supermotor/processor/pause":return self._env(processor.pause(d))
                    if p=="/api/supermotor/processor/resume":return self._env(processor.resume(d))
                    if p=="/api/supermotor/processor/bim-authorize":return self._env(processor.authorize_bim(d))
                    if p=="/api/supermotor/processor/campaign-authorize":return self._env(processor.authorize_campaign(d))
                    if p=="/api/supermotor/processor/revisar-contrato":return self._env(processor.review_contract(d))
                    if p=="/api/supermotor/processor/recibo-revisao-contrato":return self._env(processor.contract_review_receipt(d))
                    if p=="/api/supermotor/processor/propor-ideia-estrutural":return self._env(processor.propose_structural_idea(d))
                    if p=="/api/supermotor/processor/recibo-ideia-estrutural":return self._env(processor.structural_idea_receipt(d))
                    if p=="/api/supermotor/processor/planejar-ideia-estrutural":return self._env(processor.plan_structural_idea(d))
                    if p=="/api/supermotor/processor/importar-grafo":return self._env(processor.import_consultive_graph(d))
                    if p=="/api/supermotor/preparar":return self._env(serial.prepare(d))
                    if p=="/api/supermotor/analisar":return self._env(serial.analyze(d))
                    if p=="/api/supermotor/importar-fila" and d=={"confirmed":True}:return self._env(serial.fila.ingest_local())
                    if p=="/api/supermotor/selecionar-p0" and d=={"confirmed":True}:return self._env(serial.fila.select_priority(True))
                    return self._env({"erro":"rota/confirmação inválida"},404)
                except (ValueError,OSError,RuntimeError) as e:return self._env({"erro":str(e)},409)
            if p.startswith("/api/cain/"):
                origem = "http://"+self.headers.get("Host", "")
                if self.headers.get("Origin") != origem or self.headers.get("X-CAIN-CSRF") != creative.token: return self._env({"erro":"origem/token inválidos"},403)
                if not 0 < n <= 4096: return self._env({"erro":"entrada limitada"},400)
                try:
                    d=json.loads(self.rfile.read(n)); routes={"/api/cain/sugerir":creative.suggest,"/api/cain/construir":creative.build,"/api/cain/feedback":creative.feedback,"/api/cain/gerar-r24":gerador.generate,"/api/cain/feedback-r24":gerador.feedback}
                    if p not in routes: return self._env({"erro":"rota CAIN desconhecida"},404)
                    return self._env(routes[p](d))
                except Exception as e:return self._env({"erro":str(e)[:200]},400)

            try: d = json.loads(self.rfile.read(n) or b"{}")
            except Exception: return self._env({"erro": "JSON inválido"}, 400)
            R = {"/api/provar": lambda: fab.provar(d["slug"], d.get("versao")),
                 "/api/treinar": lambda: fab.treinar(d["slug"], int(d.get("epocas", 30)), int(d.get("semente", 2026))),
                 "/api/parar": lambda: (fab.trabalhos[d["id"]].__setitem__("parar", True), {"ok": True})[1],
                 "/api/melhorar": lambda: fab.melhorar(d["slug"]),
                 "/api/aplicar": lambda: fab.aplicar_proposta(d["slug"], d["parametros"], d.get("nota", "melhoria aplicada")),
                 "/api/parametros": lambda: fab.salvar_parametros(d["slug"], d["valores"]),
                 "/api/codigo": lambda: fab.salvar_codigo(d["slug"], d["codigo"]),
                 "/api/ativar": lambda: fab.ativar(d["slug"], d["versao"]),
                 "/api/alternar": lambda: fab.alternar(d["programa"], d["slug"], d["versao"]),
                 "/api/voltar": lambda: fab.voltar(int(d["id"])),
                 "/api/planejar": lambda: fab.planejar(d.get("descricao", ""), d.get("fluxograma")),
                 "/api/construir": lambda: fab.construir(d.get("descricao", ""), d.get("fluxograma"), d.get("nome")),
                 "/api/clonar": lambda: fab.clonar(d["slug"], d["nome"], d.get("foco", ""), bool(d.get("levar_dados"))),
                 "/api/casar": lambda: fab.casar(d["a"], d["b"]),
                 "/api/fundir": lambda: fab.fundir(d["a"], d["b"], d["nome"]),
                 "/api/varrer": lambda: fab.varrer(d["programa"]),
                 "/api/extrair": lambda: fab.extrair(d["programa"], d.get("arquivos")),
                 "/api/extrair_todos": lambda: fab.extrair_todos(),
                 "/api/adaptar": lambda: fab.adaptar(d["slug"], d.get("versao")),
                 "/api/importar_codigo": lambda: fab.importar_codigo(d["slug"], d["pasta"], d.get("fonte") or d["pasta"], d.get("versao"), d.get("nome"), d.get("categoria"), d.get("descricao"), d.get("rodar_suite", True)),
                 "/api/exportar": lambda: fab.exportar(d["slug"]),
                 "/api/documentar": lambda: fab.documentar(d["slug"], d.get("versao")),
                 "/api/exportar_base": lambda: fab.exportar_base(os.path.join(fab.dir_dados, "base_aprendida.json"), d.get("so_publico", True)),
                 "/api/separar_privados": lambda: fab.separar_privados(),
                 "/api/ativar_lote": lambda: fab.ativar_lote(bool(d.get("ativar", True))),
                 "/api/documentar_todos": lambda: fab.documentar_todos(bool(d.get("so_com_codigo", False))),
                 "/api/mostrar_janela": lambda: {"mesma": True, "ok": janela.trazer_para_frente()} if _mesma(d.get("raiz"), fab.raiz) else {"mesma": False},
                 "/api/config": lambda: fab.salvar_config(d)}
            if p not in R: return self._env({"erro": "rota desconhecida"}, 404)
            try: return self._env(R[p]())
            except Exception as e:
                traceback.print_exc(); return self._env({"erro": f"{e}"}, 400)
    if federacao_qa is not None:
        from .federacao_r24 import attach
        return attach(H, federacao_qa, WEB)
    H.contract_review_enabled = getattr(processor,"contract_review_service",None) is not None
    return H
def subir(raiz, porta=8765, raiz_programas=None, *, contract_review_profile=None):
    """Sobe o servidor local (só 127.0.0.1) numa thread e devolve (servidor, url, fabrica)."""
    import threading
    fab = Fabrica(raiz, raiz_programas); handler=criar(fab,contract_review_profile=contract_review_profile); srv = ThreadingHTTPServer(("127.0.0.1", porta), handler); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    qdir=os.path.join(fab.dir_dados,"fila_experiencias");os.makedirs(qdir,exist_ok=True)
    cap={"schema":"motriz-supermotor-processor/1","host":"127.0.0.1","port":srv.server_address[1],"pid":os.getpid(),"processor_available":True,"candidate":"r4","campaign_schema":"motriz-campaign/1","contract_review_enabled":handler.contract_review_enabled}
    tmp=os.path.join(qdir,"runtime-capability.tmp")
    with open(tmp,"w",encoding="utf8") as h:json.dump(cap,h,ensure_ascii=False)
    os.replace(tmp,os.path.join(qdir,"runtime-capability.json"))
    return srv, f"http://127.0.0.1:{porta}/", fab
def _ocupada(porta):
    import socket
    with socket.socket() as c:
        c.settimeout(.3); return c.connect_ex(("127.0.0.1", porta)) == 0
def ja_no_ar(porta):
    import urllib.request
    if not _ocupada(porta): return False
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/config", timeout=1.5) as r: return r.status == 200
    except Exception: return False
def _mesma(a, b): return os.path.normcase(os.path.abspath(a or "")) == os.path.normcase(os.path.abspath(b or ""))
def _mostrar_aberta(porta, raiz):
    """Pede ao MOTRIZ desta porta para mostrar a janela dele. True = mostrou; False = é este MOTRIZ, mas sem janela; None = é outro (outra pasta ou versão antiga)."""
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{porta}/api/mostrar_janela", data=json.dumps({"raiz": raiz}).encode("utf-8")), timeout=12) as r: d = json.loads(r.read())
        return bool(d.get("ok")) if d.get("mesma") else None
    except Exception: return None
def iniciar(raiz, porta=8765, abrir=True, raiz_programas=None, so_servidor=False, *, contract_review_profile=None):
    """Abre o MOTRIZ como programa local: servidor interno + janela própria. Fechou a janela, o programa termina.
    Se ESTE MOTRIZ (mesma pasta) já estiver aberto, só traz a janela dele para a frente. Porta ocupada por outro: usa a próxima livre."""
    import time
    dados = os.path.join(raiz, "dados"); portas = range(porta, porta + 10); primeiro = janela.unico(raiz)
    fim = time.time() + (30 if primeiro is False else 0)  # a outra abertura pode ainda estar subindo
    while True:
        for p in ([porta] if primeiro else portas):
            if not ja_no_ar(p): continue
            r = _mostrar_aberta(p, raiz)
            if r is False: janela.abrir(f"http://127.0.0.1:{p}/", pasta_dados=dados)
            if r is not None: return
        if time.time() >= fim: break
        time.sleep(.5)
    porta = next((p for p in portas if not _ocupada(p)), porta)
    try: srv, url, fab = subir(raiz, porta, raiz_programas,contract_review_profile=contract_review_profile)
    except OSError as e: return janela.avisar(f"Não consegui iniciar o MOTRIZ: a porta {porta} está em uso por outro programa.\n\n{e}")
    print(f"MOTRIZ · Fábrica de Motores rodando em {url}")
    try:
        if so_servidor or not abrir:
            print("(modo só servidor: Ctrl+C para fechar)")
            import time
            while True: time.sleep(3600)
        janela.abrir(url, pasta_dados=dados)
    except KeyboardInterrupt: pass
    finally: srv.shutdown()
