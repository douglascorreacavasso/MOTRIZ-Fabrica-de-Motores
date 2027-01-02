"""Recepção consultiva de evidências técnicas dos três programas prioritários.

O recibo confirma somente armazenamento idempotente de metadados declarados.
Não verifica remotamente um CI, não carrega arquivos, não treina, não modifica
grafo, não promove código ou motores. Sem rede, hardware ou execução de comandos.
"""
from __future__ import annotations
import hashlib
import json
import re
import time
from .banco import _trava

SCHEMA = "motriz.review-evidence.v1"
SCOPE = "synthetic-civil-software"
CAPABILITIES = {
    "PLAYER": frozenset(("material-trio", "lighting-camera", "game-replay")),
    "ROBOFICINA": frozenset(("scanner-geometry", "mechanism-validation", "reference-catalog")),
    "BIM": frozenset(("task-observation", "review-bridge", "priority-advisory")),
}
FIELDS = frozenset(("schema", "scope", "program", "capability", "revision",
                    "fixture_sha256", "proof_sha256", "ci_run_id", "outcome",
                    "checks_total", "checks_passed"))
HEX = re.compile(r"[a-f0-9]{64}\Z")
COMMIT = re.compile(r"[a-f0-9]{40}\Z")
RUN = re.compile(r"[1-9][0-9]{0,19}\Z")
MAX_ROWS = 10000
MAX_BYTES = 4096

class InvalidEvidence(ValueError):
    pass

class EvidenceConflict(ValueError):
    pass

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False)

def digest(value):
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()

def parse_json(raw):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise InvalidEvidence("campos JSON duplicados")
            result[k] = v
        return result
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise InvalidEvidence("entrada limitada")
    try:
        return json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=unique,
                          parse_constant=lambda _: (_ for _ in ()).throw(InvalidEvidence("número não finito")))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise InvalidEvidence("JSON inválido") from exc

def _matches(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None

def validate(record):
    if not isinstance(record, dict) or set(record) != FIELDS:
        raise InvalidEvidence("contrato de metadados inválido")
    if record["schema"] != SCHEMA or record["scope"] != SCOPE:
        raise InvalidEvidence("escopo somente sintético civil")
    if (type(record["program"]) is not str
        or record["program"] not in CAPABILITIES
        or type(record["capability"]) is not str
        or record["capability"] not in CAPABILITIES[record["program"]]):
        raise InvalidEvidence("programa ou capacidade fora do escopo")
    if (not _matches(record["revision"], COMMIT)
        or not _matches(record["fixture_sha256"], HEX)
        or not _matches(record["proof_sha256"], HEX)
        or not _matches(record["ci_run_id"], RUN)):
        raise InvalidEvidence("revisão, hashes ou identificação CI inválidos")
    total, passed = record["checks_total"], record["checks_passed"]
    if type(total) is not int or type(passed) is not int or not 1 <= total <= 1000000 or not 0 <= passed <= total:
        raise InvalidEvidence("contagem inválida")
    outcome = record["outcome"]
    if type(outcome) is not str or outcome not in ("passed", "failed", "blocked"):
        raise InvalidEvidence("estado inválido")
    if outcome == "passed" and passed != total or outcome == "failed" and passed == total:
        raise InvalidEvidence("veredito inconsistente")
    return dict(record)

def identity(record):
    # CI retries with identical fixture and revision may retain one review receipt.
    # Conflicting asserted outcomes or proof changes never overwrite the old record.
    return digest({k: record[k] for k in ("program", "capability", "revision", "fixture_sha256")})

def receipt(record):
    body = {"schema": "motriz.review-receipt.v1", "evidence_sha256": digest(record),
            "identity_sha256": identity(record), "state": "observed_review_only",
            "origin_verified": False, "trained": False, "graph_mutated": False,
            "motor_created": False, "promoted": False}
    return {**body, "receipt_sha256": digest(body)}

class EvidenceReview:
    def __init__(self, banco):
        self.banco = banco

    def submit(self, body):
        if not isinstance(body, dict) or set(body) != {"confirmed", "record"} or body["confirmed"] is not True:
            raise InvalidEvidence("confirmação humana explícita exigida")
        record = validate(body["record"])
        ident, content = identity(record), canonical(record)
        expected = receipt(record)
        rec = canonical(expected)
        db = self.banco.con
        with _trava, db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT body, receipt FROM review_evidence WHERE identity=?", (ident,)).fetchone()
            if old is not None:
                if old[0] != content or old[1] != rec:
                    raise EvidenceConflict("identidade já registrada com conteúdo ou recibo divergente")
                return {**expected, "reused": True}
            if db.execute("SELECT count(*) FROM review_evidence").fetchone()[0] >= MAX_ROWS:
                raise InvalidEvidence("capacidade consultiva atingida")
            db.execute("INSERT INTO review_evidence(identity, digest, program, body, receipt, created) VALUES(?,?,?,?,?,?)",
                       (ident, digest(record), record["program"], content, rec, time.time()))
        return {**expected, "reused": False}

    def lookup(self, evidence_sha):
        if not _matches(evidence_sha, HEX):
            raise InvalidEvidence("digest inválido")
        with _trava:
            row = self.banco.con.execute("SELECT identity, digest, program, body, receipt FROM review_evidence WHERE digest=?",
                                         (evidence_sha,)).fetchone()
        if row is None:
            return None
        try:
            record = validate(json.loads(row[3])); expected = receipt(record)
        except (ValueError, TypeError, RecursionError) as exc:
            raise EvidenceConflict("recibo armazenado inválido") from exc
        if row[0] != identity(record) or row[1] != digest(record) or row[2] != record["program"] or canonical(expected) != row[4]:
            raise EvidenceConflict("recibo armazenado divergente")
        return {"record": record, "receipt": expected}

    def status(self):
        with _trava:
            rows = self.banco.con.execute("SELECT program, count(*) FROM review_evidence GROUP BY program").fetchall()
        counts = {k: 0 for k in CAPABILITIES}
        for program, count in rows:
            if program not in counts:
                raise EvidenceConflict("programa desconhecido em recibos")
            counts[program] = count
        return {"schema": SCHEMA, "scope": SCOPE, "counts": counts, "capacity": MAX_ROWS,
                "origin_verified": False, "trained": False, "graph_mutated": False,
                "motor_created": False, "promoted": False}
