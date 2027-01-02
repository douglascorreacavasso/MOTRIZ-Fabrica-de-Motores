"""Banco local do MOTRIZ (SQLite). Guarda motores, versões, provas, treinos, grafo de conhecimento e diário."""
import sqlite3, json, os, time, threading
ESQUEMA = """
CREATE TABLE IF NOT EXISTS motores(slug TEXT PRIMARY KEY, nome TEXT, categoria TEXT, descricao TEXT, origem TEXT,
  pais TEXT, versao_ativa TEXT, icone_svg TEXT, paleta TEXT, estado TEXT, programa TEXT, criado REAL, atualizado REAL);
CREATE TABLE IF NOT EXISTS versoes(slug TEXT, versao TEXT, estado TEXT, pasta TEXT, contrato TEXT, parametros TEXT, nota TEXT, criado REAL,
  PRIMARY KEY(slug,versao));
CREATE TABLE IF NOT EXISTS provas(id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT, versao TEXT, quando REAL, resultado TEXT, aprovado INTEGER);
CREATE TABLE IF NOT EXISTS treinos(id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT, versao TEXT, quando REAL, receita TEXT, curva TEXT, resultado TEXT);
CREATE TABLE IF NOT EXISTS nos(id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT, nome TEXT, dados TEXT, peso REAL DEFAULT 1, criado REAL, UNIQUE(tipo,nome));
CREATE TABLE IF NOT EXISTS arestas(origem INTEGER, destino INTEGER, tipo TEXT, peso REAL DEFAULT 1, criado REAL, PRIMARY KEY(origem,destino,tipo));
CREATE TABLE IF NOT EXISTS programas(nome TEXT PRIMARY KEY, caminho TEXT, resumo TEXT, escaneado REAL);
CREATE TABLE IF NOT EXISTS consumo(programa TEXT, slug TEXT, versao TEXT, PRIMARY KEY(programa,slug));
CREATE TABLE IF NOT EXISTS retorno(id INTEGER PRIMARY KEY AUTOINCREMENT, quando REAL, descricao TEXT, estado TEXT);
CREATE TABLE IF NOT EXISTS diario(id INTEGER PRIMARY KEY AUTOINCREMENT, quando REAL, slug TEXT, texto TEXT);
-- Metadados consultivos. Não fazem parte de treinos, provas ou do grafo.
CREATE TABLE IF NOT EXISTS review_evidence(identity TEXT PRIMARY KEY, digest TEXT NOT NULL UNIQUE, program TEXT NOT NULL CHECK(program IN ('PLAYER','ROBOFICINA','BIM')), body TEXT NOT NULL, receipt TEXT NOT NULL, created REAL NOT NULL);
"""
_trava = threading.RLock()
class Banco:
    def __init__(self, caminho):
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        self.caminho = caminho
        self.con = sqlite3.connect(caminho, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.executescript(ESQUEMA)
    def q(self, sql, args=()):
        with _trava:
            return [dict(r) for r in self.con.execute(sql, args).fetchall()]
    def x(self, sql, args=()):
        with _trava:
            c = self.con.execute(sql, args); self.con.commit(); return c.lastrowid
    # ---------- grafo ----------
    def no(self, tipo, nome, dados=None, peso_extra=0.0):
        """Cria ou reforça um nó. Cada uso aumenta o peso: é assim que a base cresce."""
        nome = nome.strip()
        r = self.q("SELECT id,peso FROM nos WHERE tipo=? AND nome=?", (tipo, nome))
        if r:
            self.x("UPDATE nos SET peso=peso+? WHERE id=?", (peso_extra, r[0]["id"]))
            if dados is not None:
                self.x("UPDATE nos SET dados=? WHERE id=?", (json.dumps(dados, ensure_ascii=False), r[0]["id"]))
            return r[0]["id"]
        return self.x("INSERT INTO nos(tipo,nome,dados,peso,criado) VALUES(?,?,?,?,?)",
                      (tipo, nome, json.dumps(dados or {}, ensure_ascii=False), 1 + peso_extra, time.time()))
    def liga(self, a, b, tipo, peso=1.0):
        r = self.q("SELECT peso FROM arestas WHERE origem=? AND destino=? AND tipo=?", (a, b, tipo))
        if r: self.x("UPDATE arestas SET peso=peso+? WHERE origem=? AND destino=? AND tipo=?", (peso, a, b, tipo))
        else: self.x("INSERT INTO arestas VALUES(?,?,?,?,?)", (a, b, tipo, peso, time.time()))
    def log(self, slug, texto):
        self.x("INSERT INTO diario(quando,slug,texto) VALUES(?,?,?)", (time.time(), slug, texto))
