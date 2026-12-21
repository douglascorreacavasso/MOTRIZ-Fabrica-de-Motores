"""Fundação científica: avaliação de previsões, sem inferência causal."""
import hashlib
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

def compare(observed, candidates):
    y = tuple(float(v) for v in observed)
    if not y or not all(math.isfinite(v) for v in y):
        raise ValueError("Observações finitas e não vazias obrigatórias")
    if not candidates:
        raise ValueError("Informe candidatos")
    scores = {}
    for name, values in candidates.items():
        p = tuple(float(v) for v in values)
        if len(p) != len(y) or not all(math.isfinite(v) for v in p):
            raise ValueError("Previsões inválidas")
        rmse = math.hypot(*(a-b for a,b in zip(y,p))) / math.sqrt(len(y))
        if not math.isfinite(rmse):
            raise ValueError("Erro fora da faixa numérica")
        scores[name] = rmse
    return {"n":len(y),"rmse":scores,"ranking":sorted(scores,key=lambda k:(scores[k],k)),
            "status":"avaliacao_preditiva","limite":"Não demonstra causalidade nem novidade"}

def record(path, protocol, observed, candidates):
    payload = {"schema":1,"protocol":protocol,"observed":list(observed),
               "candidates":{k:list(v) for k,v in candidates.items()}}
    payload["result"] = compare(payload["observed"],payload["candidates"])
    raw = json.dumps(payload,sort_keys=True,ensure_ascii=False,allow_nan=False)
    key = hashlib.sha256(raw.encode()).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        db.execute("INSERT OR IGNORE INTO evidence VALUES (?,?)",(key,raw))
    return key

def export(path,key):
    with closing(sqlite3.connect(path)) as db, db:
        row=db.execute("SELECT payload FROM evidence WHERE id=?",(key,)).fetchone()
    if row is None:
        raise KeyError(key)
    return json.loads(row[0])
