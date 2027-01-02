"""Native HTTP and append-only SQLite regression tests."""
import json
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from motriz.servico import Fabrica
from motriz.reconciliacao_publica import preview, register
from motriz.servidor import subir

VERSION = "1.0.0"

def rows(slug, origin="proprio"):
    c = {"nome": slug.upper(), "versao": VERSION, "origem": origin,
         "categoria": "dados", "descricao": "fixture", "entradas": [],
         "saidas": [], "parametros": []}
    m = dict(slug=slug, nome=c["nome"], categoria="dados", descricao="fixture",
             origem=origin, pais="[]", versao_ativa=VERSION, icone_svg="", paleta="{}",
             estado="ok", programa=None, criado=1.0, atualizado=1.0)
    v = dict(slug=slug, versao=VERSION, estado="ativa", pasta=f"motores/{slug}/{VERSION}",
             contrato=json.dumps(c), parametros="{}", nota="", criado=1.0)
    return m, v, c

def fixture(root, entries):
    data = {"motores": [], "versoes": [], "nos": [], "arestas": [], "provas": [],
            "treinos": [], "programas": [], "consumo": []}
    for slug, origin in entries:
        m, v, c = rows(slug, origin)
        data["motores"].append(m)
        data["versoes"].append(v)
        folder = root / v["pasta"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder/"motor.json").write_text(json.dumps(c), encoding="utf8")
        (folder/"motor.py").write_text("raise RuntimeError('MUST NOT EXECUTE')\n", encoding="utf8")
        (folder/"prova_de_fabrica.json").write_text('{"aprovado":true}', encoding="utf8")
    return data

def snapshot(fab):
    return {t: fab.b.q("SELECT * FROM " + t) for t in
            ("motores", "versoes", "provas", "treinos", "nos", "arestas",
             "programas", "consumo", "retorno", "diario")}

class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        d = self.root/"dados"
        d.mkdir()
        (d/"config.json").write_text('{"motores_embarcados_autorizados":[]}', encoding="utf8")
        self.path = d/"base_aprendida.json"
        self.path.write_text(json.dumps(fixture(self.root, [("local", "proprio")])), encoding="utf8")
        self.f = Fabrica(str(self.root))
        self.new = fixture(self.root, [("local", "proprio"), ("new", "proprio"), ("private", "extraido")])
        self.write()
        self.f.b.x("UPDATE motores SET descricao='aprendizado local' WHERE slug='local'")
        self.f.b.x("INSERT INTO provas(slug,versao,resultado,aprovado) VALUES('local','1.0.0','historico local',1)")
        self.f.b.x("INSERT INTO treinos(slug,versao,resultado) VALUES('local','1.0.0','resultado local')")
        a = self.f.b.no("conceito", "memória local", {"proprio": True}, peso_extra=9)
        b = self.f.b.no("conceito", "outro nó")
        self.f.b.liga(a, b, "prova", 8)
        self.f.b.x("INSERT INTO consumo VALUES('Programa local','local','1.0.0')")
    def tearDown(self):
        self.f.b.con.close()
        self.tmp.cleanup()
    def write(self):
        self.path.write_text(json.dumps(self.new), encoding="utf8")
    def apply(self, p):
        return register(self.f, {"confirmed": True, "plano_sha256": p["plano_sha256"]})
    def test_append_only(self):
        before = snapshot(self.f)
        plan = preview(self.f)
        self.assertEqual(snapshot(self.f), before)
        self.assertEqual(plan["contagens"], {"candidato": 1, "preservado": 1, "revisar": 1})
        result = self.apply(plan)
        self.assertEqual(result["slugs"], ["new"])
        self.assertEqual((result["ativados"], result["provas_importadas"], result["pesos_importados"]), (0,0,0))
        after = snapshot(self.f)
        for t, old in before.items():
            self.assertTrue(all(r in after[t] for r in old), t)
        for t in ("provas","treinos","arestas","consumo","programas","retorno"):
            self.assertEqual(before[t], after[t], t)
        self.assertEqual(self.f.b.q("SELECT versao_ativa FROM motores WHERE slug='new'"), [{"versao_ativa":None}])
        self.assertEqual(self.f.b.q("SELECT estado FROM versoes WHERE slug='new'"), [{"estado":"candidata"}])
        self.assertEqual(self.f.b.q("SELECT peso FROM nos WHERE tipo='evidencia:reconciliacao-publica'"), [{"peso":0.0}])
        self.assertEqual(self.f.detalhe("new")["versao"], VERSION)
        self.assertEqual(preview(self.f)["contagens"]["candidato"], 0)
        with self.assertRaises(ValueError): self.apply(plan)
        self.assertEqual(self.apply(preview(self.f))["registrados"], 0)
        self.assertEqual(snapshot(self.f), after)
    def test_stale_package_and_seed(self):
        p = preview(self.f)
        before = snapshot(self.f)
        (self.root/"motores"/"new"/VERSION/"motor.py").write_text("# mudou\n", encoding="utf8")
        with self.assertRaises(ValueError): self.apply(p)
        self.assertEqual(snapshot(self.f), before)
        p = preview(self.f)
        self.new["motores"][1]["nome"] = "OUTRO"
        self.write()
        with self.assertRaises(ValueError): self.apply(p)
        self.assertEqual(snapshot(self.f), before)
    def test_collision_orphan(self):
        self.new["versoes"][0]["contrato"] = '{"diferente":true}'
        self.write()
        plan = preview(self.f)
        self.assertEqual(next(x for x in plan["itens"] if x["slug"]=="local")["estado"],"revisar")
        _, v, _ = rows("new")
        self.f.b.x("INSERT INTO versoes VALUES(?,?,?,?,?,?,?,?)", tuple(v.values()))
        self.assertEqual(preview(self.f)["contagens"]["candidato"],0)
    def test_invalid_path_and_duplicate(self):
        self.new["versoes"][1]["pasta"] = "motores_locais/privado"
        self.write()
        self.assertEqual(preview(self.f)["contagens"]["candidato"],0)
        self.new["motores"].append(self.new["motores"][1])
        self.write()
        before = snapshot(self.f)
        with self.assertRaises(ValueError): preview(self.f)
        self.assertEqual(snapshot(self.f),before)
    def test_atomic_rollback(self):
        before = snapshot(self.f)
        self.f.b.x("CREATE TRIGGER fail_new BEFORE INSERT ON diario WHEN NEW.slug='new' BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
        with self.assertRaises(Exception): self.apply(preview(self.f))
        self.assertEqual(snapshot(self.f),before)
    def test_native_http(self):
        srv, _, fab = subir(str(self.root),0)
        url = "http://127.0.0.1:"+str(srv.server_address[1])
        try:
            def req(route, body=None, token=None, origin=None):
                h={"Content-Type":"application/json"}
                if origin is not None: h["Origin"]=origin
                if token is not None: h["X-CAIN-CSRF"]=token
                with urlopen(Request(url+route,headers=h,data=json.dumps(body).encode() if body is not None else None),timeout=20) as r:
                    return json.load(r)
            plan=req("/api/base-reconciliacao")
            token=req("/api/cain/status")["token"]
            body={"confirmed":True,"plano_sha256":plan["plano_sha256"]}
            before=snapshot(fab)
            for t,o in ((None,url),(token,"http://other.invalid")):
                with self.assertRaises(HTTPError) as e: req("/api/base-reconciliacao",body,t,o)
                self.assertEqual(e.exception.code,403)
            with self.assertRaises(HTTPError) as e: req("/api/base-reconciliacao",dict(body,confirmed=False),token,url)
            self.assertEqual(e.exception.code,409)
            self.assertEqual(snapshot(fab),before)
            self.assertEqual(req("/api/base-reconciliacao",body,token,url)["registrados"],1)
            self.assertEqual(req("/api/motor/new")["motor"]["versao_ativa"],None)
        finally:
            srv.shutdown()
            srv.server_close()
            fab.b.con.close()

    def test_native_configuration_browser(self):
        import os
        if os.environ.get("MOTRIZ_BROWSER_QA") != "1":
            self.skipTest("QA de Chromium requer MOTRIZ_BROWSER_QA=1")
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright ausente")
        srv, _, fab = subir(str(self.root),0)
        url="http://127.0.0.1:"+str(srv.server_address[1])
        try:
            with sync_playwright() as pw:
                opts={"headless":True}
                if os.environ.get("MOTRIZ_CHROMIUM"): opts["executable_path"]=os.environ["MOTRIZ_CHROMIUM"]
                browser=pw.chromium.launch(**opts)
                try:
                    page=browser.new_page()
                    page.on("dialog",lambda dialog:dialog.accept())
                    before=snapshot(fab)
                    page.goto(url+"/#config")
                    page.locator("#base-preview").click()
                    page.wait_for_function("document.querySelector('#base-status').textContent.includes('1 novos candidatos')")
                    self.assertEqual(snapshot(fab),before)
                    page.locator("#base-register").click()
                    page.wait_for_function("document.querySelector('#base-status').textContent.includes('1 candidatos registrados')")
                    self.assertEqual(fab.b.q("SELECT versao_ativa FROM motores WHERE slug='new'"),[{"versao_ativa":None}])
                    self.assertEqual(fab.b.q("SELECT estado FROM versoes WHERE slug='new'"),[{"estado":"candidata"}])
                finally: browser.close()
        finally:
            srv.shutdown()
            srv.server_close()
            fab.b.con.close()

if __name__=="__main__": unittest.main()

