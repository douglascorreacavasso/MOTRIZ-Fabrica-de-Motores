"""Federacao de consulta: o runtime unificado nunca funde ou ativa registros historicos."""
import contextlib
import hashlib
import json
import pathlib
import re
import sqlite3
from urllib.parse import parse_qs

PUBLIC_PIN = "4a75dd73155839c9660aa509acb034de681b7655"
SLUG = re.compile(r"[a-z0-9_-]{1,80}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
SOURCES = ("atual", "historico", "publico")
SENSITIVE = re.compile(r"nerael|arch.neural|missil|missile|municao|weapon|fire.control|targeting|armamento|loteria|mega.sena", re.I)

def safe_child(root, relative):
    root = pathlib.Path(root).resolve(strict=True)
    target = root.joinpath(*relative.split("/"))
    if target.resolve(strict=False) != target:
        raise ValueError("arquivo redirecionado")
    if not target.is_relative_to(root):
        raise ValueError("fora do diretorio da fabrica")
    return target

class CatalogoUnificado:
    def __init__(self, dados, manifest):
        self.dados = pathlib.Path(dados).resolve(strict=True)
        m = json.loads(pathlib.Path(manifest).read_text(encoding="utf-8"))
        if m.get("schema") != 1 or m.get("source_commit") != PUBLIC_PIN:
            raise ValueError("manifesto publico sem procedencia")
        self.records = {}
        for r in m["records"]:
            s, v, blob = r["slug"], r["versao"], r["blob"]
            if not SLUG.fullmatch(s) or not VERSION.fullmatch(v) or SENSITIVE.search(s) or not re.fullmatch(r"[0-9a-f]{40}", blob):
                raise ValueError("entrada publica invalida")
            if (s,v) in self.records:
                raise ValueError("identidade repetida")
            self.records[s,v] = blob
        self.allowed = {s for s,_ in self.records}
    def _db(self, source):
        if source not in ("atual","historico"):
            raise ValueError("origem invalida")
        return safe_child(self.dados, "motriz.db" if source=="atual" else "federacao/registro-042.sqlite")
    def _rows(self, source, slug=None):
        db = self._db(source)
        if not db.is_file():
            return [],False
        sql = "SELECT slug,versao,estado,contrato FROM versoes WHERE slug IN ("+",".join("?" for _ in self.allowed)+")"
        args = sorted(self.allowed)
        if slug:
            sql += " AND slug=?";args.append(slug)
        sql += " ORDER BY slug,versao LIMIT 10000"
        uri = db.as_uri()+"?mode=ro" + ("&immutable=1" if source=="historico" else "")
        with contextlib.closing(sqlite3.connect(uri,uri=True,timeout=3)) as c:
            c.execute("PRAGMA query_only=ON")
            data = c.execute(sql,args).fetchall()
        return [{"slug":s,"versao":v,"estado":e if e in ("ativa","candidata","reprovada","arquivada") else "registrada",
                 "hash":hashlib.sha256(str(ct).encode("utf-8")).hexdigest(),"hash_tipo":"SHA256 registro","fonte":source}
                for s,v,e,ct in data if (s,v) in self.records],True
    def status(self):
        a, a_ok = self._rows("atual")
        h, h_ok = self._rows("historico")
        return {"versao":"0.5.1","modo":"consulta sem ativacao",
                "publico":{"motores":len(self.allowed),"versoes":len(self.records),"disponivel":True},
                "atual":{"motores":len({r["slug"] for r in a}),"versoes":len(a),"disponivel":a_ok},
                "historico":{"motores":len({r["slug"] for r in h}),"versoes":len(h),"disponivel":h_ok},
                "bases_separadas":True,"selecao_e_apenas_visual":True,"pin":PUBLIC_PIN}
    def catalog(self, source, slug=""):
        if source not in SOURCES or (slug and (not SLUG.fullmatch(slug) or slug not in self.allowed)):
            raise ValueError("origem ou motor fora do catalogo publico")
        if source=="publico":
            rows=[{"slug":s,"versao":v,"estado":"publicada","hash":b,"hash_tipo":"Git blob SHA1","fonte":"publico"}
                  for (s,v),b in sorted(self.records.items()) if not slug or s==slug]
            available=True
        else:
            rows,available=self._rows(source,slug or None)
        return {"fonte":source,"disponivel":available,"versoes":rows,"total":len(rows),"somente_leitura":True}
    def handle(self, path, query):
        q=parse_qs(query,keep_blank_values=True)
        if path=="/api/fusao/status" and not q:
            return self.status()
        if path=="/api/fusao/catalog" and set(q)<= {"fonte","slug"} and all(len(v)==1 for v in q.values()):
            return self.catalog(q.get("fonte",["publico"])[0],q.get("slug",[""])[0])
        raise ValueError("consulta de federacao invalida")


ECO_BLOBS = {"motor.json":"2079dd698b132591dea733f5e3fdfe3b12e5c64e",
             "motor.py":"f1b0f07e4ced9f7cc4611a1313f985955397bcca"}

def _blob(b):
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def eco_fixture(raiz):
    """Prova opt-in da fixture pública ECO, sem dados reais ou alterações de registro."""
    import tempfile
    from . import contrato as C, provas
    pasta = safe_child(pathlib.Path(raiz), "motores/eco/0.1.0")
    with tempfile.TemporaryDirectory(prefix="motriz-eco-") as tmp:
        for nome, pin in ECO_BLOBS.items():
            p = safe_child(pasta, nome)
            b = p.read_bytes()
            if _blob(b) != pin and _blob(b.replace(b"\r\n", b"\n")) != pin:
                raise ValueError("ECO não corresponde à versão pública fixa")
            pathlib.Path(tmp,nome).write_bytes(b)
        c = C.ler(tmp)
        exemplos = c.get("exemplos", [])
        if not exemplos:
            raise ValueError("fixture ECO ausente")
        e = exemplos[0]
        r = C.rodar(tmp, [{"entrada":e["entrada"],"parametros":e.get("parametros", e.get("parametro",{}))}], limite_s=25)
        result = r.get("resultados", [])
        ok = bool(result and result[0].get("ok") and "esperado" in e and provas.nota(result[0]["saida"],e["esperado"]) == 1)
        return {"motor":"eco","versao":"0.1.0","fixture_publica":True,
                "passou":ok,"executado":bool(result),"registro_alterado":False}
