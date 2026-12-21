"""SQLite schema migrations and offline recovery. Backups are ordinary SQLite files."""
import sqlite3, os, threading, uuid, shutil
from pathlib import Path
from contextlib import closing
from .core import InputError
SCHEMA=2
_LOCK=threading.RLock()

def _check(con):
    if con.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise InputError('Banco corrompido')

def _backup(source,path):
    dest=path.with_name(path.name+'.backup-'+uuid.uuid4().hex+'.sqlite3')
    try:
        with closing(sqlite3.connect(dest)) as target:
            source.backup(target); _check(target)
        if os.name!='nt': dest.chmod(0o600)
        return dest
    except Exception:
        dest.unlink(missing_ok=True); raise

def migrate(path,hook=None):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with _LOCK, closing(sqlite3.connect(path,timeout=10)) as con:
        version=con.execute('PRAGMA user_version').fetchone()[0]
        if version>SCHEMA: raise InputError('Schema mais recente; atualização necessária')
        if version==SCHEMA: return None
        con.execute('BEGIN IMMEDIATE')
        try:
            version=con.execute('PRAGMA user_version').fetchone()[0]
            if version==SCHEMA: con.commit(); return None
            if version>SCHEMA: raise InputError('Schema mais recente')
            _check(con)
            backup=None
            if con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone():
                with closing(sqlite3.connect(path)) as source: backup=_backup(source,path)
            if version<1:
                con.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created TEXT NOT NULL, body TEXT NOT NULL, sha TEXT NOT NULL)')
                if [x[1] for x in con.execute('PRAGMA table_info(runs)')]!=['id','created','body','sha']: raise InputError('Schema legado incompatível')
            con.execute('CREATE TABLE IF NOT EXISTS watches (id TEXT PRIMARY KEY, body TEXT NOT NULL, due REAL NOT NULL, last_hash TEXT, last_state TEXT)')
            con.execute('CREATE TABLE IF NOT EXISTS watch_log (id INTEGER PRIMARY KEY, watch_id TEXT NOT NULL, created REAL NOT NULL, event TEXT NOT NULL, body TEXT NOT NULL)')
            if hook: hook(con)
            con.execute(f'PRAGMA user_version={SCHEMA}'); con.commit()
            if os.name!='nt': path.chmod(0o600)
            return backup
        except Exception: con.rollback(); raise

def connect(path):
    migrate(path)
    con=sqlite3.connect(path,timeout=10); con.execute('PRAGMA foreign_keys=ON'); return con

def restore_offline(path,backup):
    """Stop all app instances first. Explicit restore; retain current snapshot."""
    path,backup=Path(path),Path(backup)
    if not backup.is_file() or path.resolve()==backup.resolve(): raise InputError('Backup inválido')
    with _LOCK:
        if any(Path(str(path)+s).exists() for s in ('-wal','-shm','-journal')): raise InputError('Banco ativo ou journal presente: não restaurar')
        with closing(sqlite3.connect(backup.as_uri()+'?mode=ro' if backup.is_absolute() else backup.resolve().as_uri()+'?mode=ro',uri=True)) as con:
            _check(con)
            if con.execute('PRAGMA user_version').fetchone()[0]>SCHEMA: raise InputError('Backup de versão incompatível')
            if not con.execute("SELECT name FROM sqlite_master WHERE name='runs'").fetchone(): raise InputError('Backup não pertence ao TÊMIS')
            tmp=path.with_name(path.name+'.restore-'+uuid.uuid4().hex)
            try:
                with closing(sqlite3.connect(tmp)) as dest: con.backup(dest); _check(dest)
                preserved=None
                if path.exists():
                    with closing(sqlite3.connect(path)) as old: preserved=_backup(old,path)
                if os.name!='nt': tmp.chmod(0o600)
                os.replace(tmp,path); return preserved
            finally: tmp.unlink(missing_ok=True)
