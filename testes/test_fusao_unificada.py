"""Synthetic tests of the unified catalogue and real local HTTP handler."""
import contextlib, hashlib, json, pathlib, sqlite3, tempfile, threading, unittest, os
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from motriz import banco
from motriz.fusao_unificada import CatalogoUnificado, PUBLIC_PIN, eco_fixture

ROOT=pathlib.Path(__file__).resolve().parents[1]
SHA="a"*40

class FusionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="motriz-unificado-")
        self.root=pathlib.Path(self.tmp.name)
        self.dados=self.root/"dados"; self.dados.mkdir()
        (self.dados/"federacao").mkdir()
        self.manifest=self.root/"publico.json"
        self.manifest.write_text(json.dumps({"schema":1,"source_commit":PUBLIC_PIN,"records":[{"slug":"eco","versao":"0.1.0","blob":SHA},{"slug":"janus","versao":"0.1.1","blob":SHA}]}))
        for d,version in [(self.dados/"motriz.db","eco"),(self.dados/"federacao/registro-042.sqlite","janus")]:
            with contextlib.closing(sqlite3.connect(d)) as c:
                c.executescript(banco.ESQUEMA)
                v="0.1.0" if version=="eco" else "0.1.1"
                c.execute("insert into versoes(slug,versao,estado,contrato) values(?,?,?,?)",(version,v,"candidata","{}"))
                c.execute("insert into versoes(slug,versao,estado,contrato) values(?,?,?,?)",("fixture-nao-publica","0.1.0","ativa","segredo-sintetico"))
                c.execute("insert into motores(slug,nome,categoria,descricao,origem,pais,estado) values(?,?,?,?,?,?,?)",(version,version,"teste","fixture","teste","[]","candidata"))
                c.execute("insert into nos(tipo,nome,dados,peso,criado) values('conceito','fixture','{}',1,0)")
                c.commit()
        self.before=self.hashes()
    def hashes(self):
        return [hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.dados/"motriz.db",self.dados/"federacao/registro-042.sqlite")]
    def tearDown(self):
        self.tmp.cleanup()
    def test_sources_are_distinct_and_read_only(self):
        c=CatalogoUnificado(self.dados,self.manifest)
        self.assertEqual(c.status()["publico"]["versoes"],2)
        self.assertEqual(c.status()["atual"]["versoes"],1)
        self.assertEqual(c.status()["historico"]["versoes"],1)
        self.assertEqual(c.catalog("atual")["versoes"][0]["slug"],"eco")
        self.assertEqual(c.catalog("historico")["versoes"][0]["slug"],"janus")
        self.assertEqual(c.catalog("historico","eco")["total"],0)
        self.assertNotIn("segredo-sintetico",json.dumps(c.status())+json.dumps(c.catalog("atual")))
        self.assertEqual(self.before,self.hashes())
    def test_reject_unknown_source_and_slug(self):
        c=CatalogoUnificado(self.dados,self.manifest)
        for f,s in [("../outside","eco"),("atual","fixture-nao-publica"),("publico","../out"),("atual","eco/../janus")]:
            with self.assertRaises(ValueError):c.catalog(f,s)
        for q in ["slug=eco&slug=janus","arquivo=C:/dados","fonte=atual&x=1"]:
            with self.assertRaises(ValueError):c.handle("/api/fusao/catalog",q)
        self.assertEqual(self.before,self.hashes())
    def test_reject_changed_manifest_and_excluded_slug(self):
        t=json.loads(self.manifest.read_text());t["source_commit"]="0"*40; self.manifest.write_text(json.dumps(t))
        with self.assertRaises(ValueError):CatalogoUnificado(self.dados,self.manifest)
        t["source_commit"]=PUBLIC_PIN;t["records"][0]["slug"]="fixture-nerael";self.manifest.write_text(json.dumps(t))
        with self.assertRaises(ValueError):CatalogoUnificado(self.dados,self.manifest)
    def test_native_server_and_guard(self):
        from motriz.servico import Fabrica
        from motriz.servidor import criar
        (self.dados/"config.json").write_text(json.dumps({"raiz_programas":str(self.root/"empty"),"raizes":[str(self.root/"empty")],"motores_embarcados_autorizados":[]}))
        (self.root/"empty").mkdir()
        f=Fabrica(str(self.root),str(self.root/"empty"))
        server=ThreadingHTTPServer(("127.0.0.1",0),criar(f));t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def call(path,method="GET",body=None,host=None,headers=None):
            hd=dict(headers or {})
            if host:hd["Host"]=host
            with contextlib.closing(HTTPConnection("127.0.0.1",server.server_port,timeout=20)) as h:
                h.request(method,path,body=body,headers=hd);r=h.getresponse();return r.status,r.read()
        try:
            self.assertEqual(call("/")[0],200)
            self.assertIn(b"Federa",call("/")[1])
            self.assertEqual(call("/api/motores")[0],200)
            self.assertEqual(call("/fusao-unificada.html")[0],200)
            self.assertEqual(call("/api/fusao/status")[0],200)
            q=json.loads(call("/api/fusao/catalog?fonte=historico&slug=janus")[1])
            self.assertEqual(q["total"],1)
            self.assertEqual(call("/api/fusao/catalog?fonte=../outside")[0],400)
            self.assertEqual(call("/api/fusao/status",host="malicious.invalid")[0],403)
            self.assertEqual(call("/api/fusao/catalog","POST","{}")[0],405)
            self.assertEqual(call("/api/fusao/eco-fixture","POST",'{"confirmed":true}')[0],403)
            try:
                from playwright.sync_api import sync_playwright, expect
            except ImportError:
                return
            # A full checkout supplies these exact public motor files; local sparse QA uses the
            # installed copy, with hashes rechecked by eco_fixture before execution.
            eco_src=pathlib.Path(os.environ.get("MOTRIZ_ECO_FIXTURE_ROOT",str(ROOT)))/"motores/eco/0.1.0"
            eco_dst=self.root/"motores/eco/0.1.0"
            if eco_src.is_dir():
                eco_dst.mkdir(parents=True,exist_ok=True)
                for name in ("motor.json","motor.py"):
                    (eco_dst/name).write_bytes((eco_src/name).read_bytes())
            with sync_playwright() as pw:
                browser=pw.chromium.launch(channel="msedge",headless=True)
                page=browser.new_page(viewport={"width":1280,"height":900})
                page.goto(f"http://127.0.0.1:{server.server_port}/fusao-unificada.html")
                expect(page.locator("#cards .card")).to_have_count(3)
                page.locator("#fonte").select_option("historico")
                expect(page.locator("#rows tr")).to_have_count(1)
                expect(page.locator("#rows")).to_contain_text("janus")
                page.locator("#busca").fill("eco")
                expect(page.locator("#rows tr")).to_have_count(0)
                page.locator("#voltar").click()
                expect(page.locator("#fonte")).to_have_value("publico")
                expect(page.locator("#rows")).to_contain_text("eco")
                if eco_src.is_dir():
                    before_eco=self.hashes()
                    page.locator("#confirma-eco").check()
                    page.locator("#eco").click()
                    expect(page.locator("#eco-result")).to_contain_text("Prova ECO aprovada",timeout=30000)
                    self.assertEqual(before_eco,self.hashes())
                browser.close()
        finally:
            server.shutdown();server.server_close();t.join(3);f.b.con.close()
    def test_real_public_eco_when_available(self):
        src=pathlib.Path(os.environ.get("MOTRIZ_ECO_FIXTURE_ROOT",str(ROOT)))
        if not (src/"motores/eco/0.1.0/motor.py").is_file():
            self.skipTest("full public ECO not in sparse checkout")
        result=eco_fixture(src)
        self.assertTrue(result["executado"])
        self.assertTrue(result["passou"])
        self.assertFalse(result["registro_alterado"])
if __name__=="__main__": unittest.main()
