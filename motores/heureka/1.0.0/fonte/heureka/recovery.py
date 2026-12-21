"""Verified SQLite snapshots; restore only to a new destination, never overwrite live data."""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def integrity(path):
    path=Path(path)
    if not path.is_file():raise ValueError('Banco não encontrado')
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as src:
        if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Banco corrompido')


def backup(source,destination):
    source,destination=Path(source),Path(destination)
    integrity(source)
    # Reserve exclusively before SQLite opens; guarantee no overwrite.
    with destination.open('xb'):pass
    try:
        with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(destination)) as dest:
            src.backup(dest)
        integrity(destination)
        return {'path':str(destination),'sha256':sha256(destination),'bytes':destination.stat().st_size}
    except Exception:
        destination.unlink(missing_ok=True);raise


def restore_copy(snapshot,destination,expected_sha256):
    snapshot,destination=Path(snapshot),Path(destination)
    if sha256(snapshot)!=expected_sha256.lower():raise ValueError('SHA-256 não confere')
    integrity(snapshot)
    with destination.open('xb') as dest:
        try:
            with snapshot.open('rb') as src:
                for block in iter(lambda:src.read(1024*1024),b''):dest.write(block)
        except Exception:
            dest.close();destination.unlink(missing_ok=True);raise
    try:
        if sha256(destination)!=expected_sha256.lower():raise ValueError('Cópia restaurada divergente')
        integrity(destination)
        return {'path':str(destination),'sha256':sha256(destination)}
    except Exception:
        destination.unlink(missing_ok=True);raise
