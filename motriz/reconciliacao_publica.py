"""Reconcile a bundled public seed without overwriting installed experience."""
import hashlib
import json
import os
import re
import time
from pathlib import Path
from .banco import _trava
from . import contrato as C

SCHEMA = "motriz-public-seed-reconciliation/1"
M = ("slug", "nome", "categoria", "descricao", "origem", "pais",
     "versao_ativa", "icone_svg", "paleta", "estado", "programa", "criado", "atualizado")
V = ("slug", "versao", "estado", "pasta", "contrato", "parametros", "nota", "criado")
LIMIT = 16 * 1024 * 1024


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _digest(data):
    return _sha(json.dumps(data, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode())


def _direct(path):
    return (os.path.normcase(str(path.resolve())) == os.path.normcase(str(path))
            and not path.is_symlink()
            and not getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def _read(path, limit=LIMIT):
    if not _direct(path) or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("arquivo fora do escopo/limite")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("arquivo fora do limite")
    return raw


def _index(rows, keys, fields):
    result = {}
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError("lista inválida")
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(fields):
            raise ValueError("campos de base inválidos")
        key = tuple(row[k] for k in keys)
        if any(not isinstance(v, str) for v in key) or key in result:
            raise ValueError("identidade inválida ou repetida")
        result[key] = row
    return result


def _raise(exc):
    raise exc


def _package(root, m, v, remaining):
    slug, ver = m["slug"], v["versao"]
    expected = f"motores/{slug}/{ver}"
    if v["pasta"] != expected or v["estado"] != "ativa":
        raise ValueError("caminho ou versão fora do escopo")
    folder = root / expected
    if not _direct(folder) or not folder.is_dir():
        raise ValueError("pasta redirecionada")
    manifest, total, captured = {}, 0, {}
    for current, dirs, files in os.walk(folder, followlinks=False, onerror=_raise):
        for name in dirs:
            if not _direct(Path(current) / name):
                raise ValueError("subpasta redirecionada")
        for name in files:
            if len(manifest) >= 256:
                raise ValueError("pacote fora do limite")
            p = Path(current) / name
            cap = min(LIMIT, remaining - total)
            if cap < 0 or p.lstat().st_size > cap:
                raise ValueError("pacote fora do limite")
            raw = _read(p, cap)
            total += len(raw)
            rel = p.relative_to(folder).as_posix()
            manifest[rel] = _sha(raw)
            if rel in ("motor.json", "prova_de_fabrica.json"):
                captured[rel] = json.loads(raw)
    if len({"motor.py", "motor.mjs"} & set(manifest)) != 1:
        raise ValueError("executor ausente/ambíguo")
    contract = captured["motor.json"]
    if (contract != json.loads(v["contrato"]) or C.validar(contract)
            or contract.get("origem") != "proprio" or contract.get("versao") != ver
            or contract.get("nome") != m["nome"] or contract.get("categoria") != m["categoria"]
            or json.loads(v["parametros"]) != C.parametros_padrao(contract)
            or not isinstance(json.loads(m["paleta"]), dict)
            or not isinstance(json.loads(m["pais"]), list)
            or captured["prova_de_fabrica.json"].get("aprovado") is not True):
        raise ValueError("contrato ou prova histórica inválida")
    return _digest(manifest), total


def _plan(fab):
    root = Path(fab.raiz).resolve(strict=True)
    raw = _read(root / "dados" / "base_aprendida.json", 64 * 1024 * 1024)
    seed = json.loads(raw)
    if not isinstance(seed, dict):
        raise ValueError("base inválida")
    incoming = _index(seed.get("motores"), ("slug",), M)
    versions = _index(seed.get("versoes"), ("slug", "versao"), V)
    local = {r["slug"]: r["versao_ativa"] for r in fab.b.q("SELECT slug,versao_ativa FROM motores")}
    local_v = {(r["slug"], r["versao"]): r["contrato"]
               for r in fab.b.q("SELECT slug,versao,contrato FROM versoes")}
    if not local:
        raise ValueError("use inicialização normal para banco vazio")
    report, accepted, remaining = [], [], 128 * 1024 * 1024
    for (slug,), m in sorted(incoming.items()):
        ver = m["versao_ativa"]
        item = {"slug": slug, "versao": ver if isinstance(ver, str) else None, "estado": "revisar"}
        if slug in local:
            old = local_v.get((slug, ver)) if isinstance(ver, str) else None
            new = versions.get((slug, ver)) if isinstance(ver, str) else None
            if old is not None and new and old == new["contrato"]:
                item.update(estado="preservado", motivo="versão já existente")
            else:
                item["motivo"] = "slug existente; versão/contrato requer revisão"
        elif any(slug == sl for sl, _ in local_v):
            item["motivo"] = "versão local órfã; revisão necessária"
        elif (m["origem"] != "proprio" or not re.fullmatch(r"[a-z0-9_-]{1,80}", slug)
              or not isinstance(ver, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", ver)):
            item["motivo"] = "origem ou identidade fora do escopo"
        elif len(accepted) >= 100 or remaining <= 0:
            item["motivo"] = "limite do lote; gerar nova prévia depois"
        else:
            try:
                v = versions[(slug, ver)]
                package, size = _package(root, m, v, min(remaining, 32 * 1024 * 1024))
                remaining -= size
                item.update(estado="candidato", pacote_sha256=package,
                            motivo="novo registro; prova/ativação exigem revisão local")
                accepted.append((m, v, item))
            except (KeyError, TypeError, OSError, ValueError, AttributeError, OverflowError):
                item["motivo"] = "pacote/contrato/prova histórica ausente ou divergente"
        report.append(item)
    counts = {s: sum(i["estado"] == s for i in report)
              for s in ("candidato", "preservado", "revisar")}
    plan = {"schema": SCHEMA, "base_sha256": _sha(raw), "local_count": len(local),
            "contagens": counts, "itens": report}
    plan["plano_sha256"] = _digest(plan)
    return plan, accepted


def preview(fab):
    """Read-only plan; never use untrusted caller paths."""
    with _trava:
        return _plan(fab)[0]


def register(fab, request):
    """Explicitly append candidates from a fresh plan, no activation or proof."""
    if (not isinstance(request, dict) or set(request) != {"confirmed", "plano_sha256"}
            or request["confirmed"] is not True
            or not isinstance(request["plano_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", request["plano_sha256"])):
        raise ValueError("confirmação e recibo exigidos")
    with _trava, fab.b.con:
        con = fab.b.con
        con.execute("BEGIN IMMEDIATE")
        plan, accepted = _plan(fab)
        if plan["plano_sha256"] != request["plano_sha256"]:
            raise ValueError("base/catálogo/pacote mudou; gere nova prévia")
        now = time.time()
        for motor, version, item in accepted:
            m = dict(motor, versao_ativa=None, criado=now, atualizado=now)
            v = dict(version, estado="candidata", criado=now)
            for table, fields, row in (("motores", M, m), ("versoes", V, v)):
                con.execute(f"INSERT INTO {table} (" + ",".join(fields) + ") VALUES (" +
                            ",".join("?" * len(fields)) + ")", [row[k] for k in fields])
            receipt = {"schema": SCHEMA, "slug": m["slug"], "versao": v["versao"],
                       "base_sha256": plan["base_sha256"], "pacote_sha256": item["pacote_sha256"],
                       "status": "candidata", "prova_local": False,
                       "pesos_importados": False, "ativado": False}
            encoded = json.dumps(receipt, ensure_ascii=False, sort_keys=True)
            name = m["slug"] + "@" + v["versao"] + ":" + _digest(receipt)
            # New local provenance ID, zero weight; never remap or replace foreign graph IDs.
            con.execute("INSERT INTO nos(tipo,nome,dados,peso,criado) VALUES(?,?,?,?,?)",
                        ("evidencia:reconciliacao-publica", name, encoded, 0, now))
            con.execute("INSERT INTO diario(quando,slug,texto) VALUES(?,?,?)",
                        (now, m["slug"], "reconciliação pública: " + encoded))
        return {"schema": SCHEMA, "plano_sha256": plan["plano_sha256"],
                "registrados": len(accepted), "ativados": 0, "provas_importadas": 0,
                "pesos_importados": 0, "slugs": [m["slug"] for m, _, _ in accepted]}

