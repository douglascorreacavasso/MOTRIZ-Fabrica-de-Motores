"""Inventário incremental sem executar código. O catálogo e o grafo legados são somente leitura."""
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
import hashlib, json, os, re, stat, subprocess, threading
from .banco import _trava
from . import extrator as X

PARSER_REV=1
_SCAN=threading.Lock()
MAX_TRACKED=50000
MAX_TOTAL=128*1024*1024
SCHEMA=(
"""CREATE TABLE IF NOT EXISTS inventario_inc_conteudo
 (fonte TEXT, arquivo TEXT, sha TEXT, parser INTEGER, classe TEXT,
 PRIMARY KEY(fonte,arquivo,sha,parser))""",
"""CREATE TABLE IF NOT EXISTS inventario_inc_atual
 (fonte TEXT, arquivo TEXT, revisao TEXT, sha TEXT, classe TEXT, local INTEGER,
 presente INTEGER, PRIMARY KEY(fonte,arquivo))""",
"""CREATE TABLE IF NOT EXISTS inventario_inc_vistas
 (fonte TEXT, arquivo TEXT, revisao TEXT, sha TEXT, classe TEXT, local INTEGER,
 PRIMARY KEY(fonte,arquivo,revisao,sha,classe,local))""")
HEX=re.compile(r"^[0-9a-f]{40,64}$")
GITHUB_PATH=re.compile(r"^/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?$")
def _git(root,*args):
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_OPTIONAL_LOCKS"]="0"
    return subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(root),*args],
        env=env,stderr=subprocess.DEVNULL,timeout=20)

def _fonte(root):
    origin=_git(root,"config","--local","--get","remote.origin.url").decode("utf-8","strict").strip()
    if origin.startswith("git@github.com:"):origin="https://github.com/"+origin.split(":",1)[1]
    u=urlsplit(origin)
    if u.scheme not in ("https","http","ssh") or u.hostname!="github.com" or not GITHUB_PATH.fullmatch(u.path):
        raise ValueError("O candidato exige um remoto GitHub reconhecível")
    return "https://github.com"+u.path.removesuffix(".git").lower()

def _raiz(fab,programa):
    if not isinstance(programa,str) or Path(programa).name!=programa or programa in ("",".","..") or "/" in programa or "\\" in programa or ":" in programa or "\0" in programa:
        raise ValueError("Escolha uma pasta direta na raiz configurada no MOTRIZ")
    base=Path(fab.cfg["raiz_programas"]).resolve(); path=base/programa
    if path.is_symlink() or not path.is_dir() or path.resolve().parent!=base:
        raise ValueError("Pasta do programa ausente ou fora da raiz configurada")
    if Path(os.fsdecode(_git(path,"rev-parse","--show-toplevel")).strip()).resolve()!=path.resolve():
        raise ValueError("A pasta deve ser a raiz do checkout Git")
    return path

def _elegivel(name):
    p=PurePosixPath(name)
    return (not p.is_absolute() and len(name)<=1024 and "\\" not in name and
            all(d not in X.PULAR and d.lower() not in X.PULAR_MIDIA and not d.startswith((".","bak","_bak","old","$")) for d in p.parts[:-1]) and
            p.suffix.lower() in (".py",".js",".mjs") and not name.endswith(".min.js") and not X.de_terceiro(name))

def _status_legado(db,prog):
    versions=db.q("""SELECT v.slug,v.versao,v.pasta,v.contrato FROM versoes v
      JOIN motores m ON m.slug=v.slug WHERE m.programa=?""",(prog,))
    provas={(r["slug"],r["versao"]):r["aprovado"] for r in db.q(
       "SELECT slug,versao,aprovado FROM provas ORDER BY id")}
    return versions,provas

def _classe_legada(fab,versions,provas):
    result={}
    for v in versions:
        c=json.loads(v["contrato"])
        name=c.get("arquivo_original", "").replace("\\","/")
        digest=c.get("hash_fonte","")
        if not name:continue
        state="catalogado"
        match_sha=""
        target=(Path(fab.raiz)/(v["pasta"] or "")/"motor.py").resolve()
        # Never promote a legacy proof based on name or legacy SHA-1 alone.
        # Require the bytes of the archived source for an exact SHA-256 join.
        if target.is_relative_to(Path(fab.raiz).resolve()/"motores") and target.is_file():
            for rel in (Path(name),Path(PurePosixPath(name).name)):
                archive=(target.parent/"fonte"/rel).resolve()
                if not archive.is_relative_to(target.parent/"fonte") or not archive.is_file():continue
                with archive.open("rb") as stream:data=stream.read(X.MAX_BYTES+1)
                if len(data)>X.MAX_BYTES:continue
                sha=hashlib.sha256(data).hexdigest()
                if digest not in (sha,hashlib.sha1(data).hexdigest()):continue
                match_sha=sha;state="executavel"
                if provas.get((v["slug"],v["versao"]))==1:state="provado"
                break
        key=(name,match_sha)
        if {"catalogado":0,"executavel":1,"provado":2}[state] > {"catalogado":0,"executavel":1,"provado":2}.get(result.get(key),-1):
            result[key]=state
    return result

def varrer(fab,programa):
    with _SCAN:
        return _varrer(fab,programa)

def _varrer(fab,programa):
    try:
        root=_raiz(fab,programa)
        fonte=_fonte(root)
        rev=_git(root,"rev-parse","HEAD").decode().strip()
        index=_git(root,"ls-files","-z","--stage")
    except (subprocess.SubprocessError,UnicodeError,OSError) as exc:
        raise ValueError("Não foi possível inspecionar o checkout Git dentro do limite") from exc
    if not HEX.fullmatch(rev):raise ValueError("Revisão Git inválida")
    entries=index.split(b"\0")
    if len(entries)>MAX_TRACKED:raise ValueError("Checkout acima do orçamento de entradas")
    scanned={}; content={}; total=0; novas=0; reusadas=0; omitidos=Counter()
    db=fab.b
    with _trava:
        with db.con:
            for s in SCHEMA:db.con.execute(s)
        previous={r["arquivo"]:r for r in db.q(
            "SELECT * FROM inventario_inc_atual WHERE fonte=?",(fonte,))}
        cached={(r["arquivo"],r["sha"]):r["classe"] for r in db.q(
            "SELECT arquivo,sha,classe FROM inventario_inc_conteudo WHERE fonte=? AND parser=?",(fonte,PARSER_REV))}
    seen=set()
    # Use HEAD tree, not index object IDs, to label both staged and unstaged differences.
    headdata=_git(root,"ls-tree","-r","-z",rev)
    heads={}
    for entry in headdata.split(b"\0"):
        if entry:
            meta,name=entry.split(b"\t",1);heads[os.fsdecode(name)]=meta.split()[2].decode()
    for entry in entries:
        if not entry:continue
        meta,raw=entry.split(b"\t",1); mode,_,stage=meta.split()
        try:name=raw.decode("utf-8")
        except UnicodeError:
            omitidos["nome_nao_utf8"]+=1;continue
        if not _elegivel(name):continue
        if stage!=b"0" or mode not in (b"100644",b"100755"):
            omitidos["link_conflito_ou_modo"]+=1;continue
        if name in seen:continue
        seen.add(name)
        p=root/name
        try:
            if p.resolve()!=p or not stat.S_ISREG(p.stat().st_mode):
                omitidos["link_ou_nao_regular"]+=1;continue
            with p.open("rb") as f:data=f.read(X.MAX_BYTES+1)
        except FileNotFoundError:
            omitidos["ausente"]+=1;continue
        except OSError as exc:raise ValueError("Falha de leitura; nada foi reconciliado") from exc
        if len(data)>X.MAX_BYTES:
            omitidos["maior_que_o_limite"]+=1;continue
        total+=len(data)
        if total>MAX_TOTAL:raise ValueError("Limite de leitura excedido; nada foi reconciliado")
        sha=hashlib.sha256(data).hexdigest()
        algo="sha256" if len(rev)==64 else "sha1"
        oid=hashlib.new(algo,b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
        local=int(heads.get(name)!=oid)
        if (name,sha) in cached:
            classe=cached[name,sha];reusadas+=1
        else:
            # Reuse the static extractor without reopening the original bytes.
            info=X.analisar_bytes(name,data)
            classe="catalogado" if info is not None and X.nota_modulo(PurePosixPath(name).name,info)>=2.5 else "fonte"
            content[name,sha]=classe;novas+=1
        scanned[name]=(sha,classe,local)
    if _git(root,"rev-parse","HEAD").decode().strip()!=rev or _git(root,"ls-files","-z","--stage")!=index:
        raise ValueError("O checkout mudou durante a leitura; nada foi reconciliado")
    retired={n:p for n,p in previous.items() if p["presente"] and n not in scanned}
    with _trava,db.con:
        for (name,sha),cl in content.items():
            db.con.execute("INSERT OR IGNORE INTO inventario_inc_conteudo VALUES(?,?,?,?,?)",(fonte,name,sha,PARSER_REV,cl))
        for name,(sha,cl,local) in scanned.items():
            db.con.execute("INSERT OR IGNORE INTO inventario_inc_vistas VALUES(?,?,?,?,?,?)",(fonte,name,rev,sha,cl,local))
            db.con.execute("INSERT OR REPLACE INTO inventario_inc_atual VALUES(?,?,?,?,?,?,1)",(fonte,name,rev,sha,cl,local))
        for name,p in retired.items():
            db.con.execute("INSERT OR IGNORE INTO inventario_inc_vistas VALUES(?,?,?,?,?,?)",(fonte,name,rev,p["sha"],"ausente_ou_inelegivel",1))
            db.con.execute("UPDATE inventario_inc_atual SET presente=0,revisao=? WHERE fonte=? AND arquivo=?",(rev,fonte,name))
    versions,proofs=_status_legado(db,programa)
    legado=_classe_legada(fab,versions,proofs)
    legado_paths={n for n,_ in legado}
    estados=Counter()
    for n,(sha,cl,_) in scanned.items():
        state=legado.get((n,sha),"catalogado" if cl=="catalogado" or n in legado_paths else "fonte")
        estados[state]+=1
    alterados=sorted(n for n,(sha,cl,_) in scanned.items() if n not in previous or previous[n]["sha"]!=sha or not previous[n]["presente"])
    return {"fonte":fonte,"revisao":rev,"vistos":len(scanned),"reanalisados":novas,"reusados":reusadas,
        "alterados":alterados[:100],"total_alterados":len(alterados),"ausentes_ou_inelegiveis":sorted(retired)[:100],
        "estados":dict(estados),"omitidos":dict(omitidos),"locais":sum(l for _,_,l in scanned.values()),
        "legado_preservado":True,"provado_significa":"prova histórica da versão registrada com a mesma fonte arquivada; sem nova execução","escopo":"índice + conteúdo local de arquivos rastreados, sem executar, registrar ou ativar motor"}
