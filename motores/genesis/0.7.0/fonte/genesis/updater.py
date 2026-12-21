"""Versioned executable slots. Signed manifest, health gate, atomic pointer and rollback."""
import hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

MAX_BYTES=512*1024*1024
VERSION=re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z')

def version(v):
    if not isinstance(v,str) or not VERSION.fullmatch(v):raise ValueError('Versão inválida')
    return tuple(map(int,v.split('.')))

def canonical(m):
    return json.dumps({k:v for k,v in m.items() if k!='signature'},sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()

def verify(m,key):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if set(m)!={'version','url','sha256','size','signature'}:raise ValueError('Manifesto inválido')
    version(m['version'])
    u=urlsplit(m['url'])
    if u.scheme!='https' or not u.hostname or u.username or u.password:raise ValueError('HTTPS obrigatório')
    if type(m['size']) is not int or not 0<m['size']<=MAX_BYTES or not re.fullmatch('[0-9a-f]{64}',m['sha256']):raise ValueError('Artefato inválido')
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(bytes.fromhex(m['signature']),canonical(m))

def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.pointer-')
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(value,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def read_pointer(root):
    p=json.loads((Path(root)/'active.json').read_text());version(p['active'])
    if p.get('previous') is not None:version(p['previous'])
    return p

def executable(root,v):
    version(v);return Path(root)/'versions'/v/'GENESIS.exe'

def probe(exe):
    try:
        return subprocess.run([str(exe),'--self-test'],timeout=60,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False

def download(url,output):
    with urlopen(url,timeout=20) as r,open(output,'wb') as f:
        if urlsplit(r.geturl()).scheme!='https':raise ValueError('Redirecionamento inseguro')
        size=0
        while chunk:=r.read(1024*1024):
            size+=len(chunk)
            if size>MAX_BYTES:raise ValueError('Download excessivo')
            f.write(chunk)

def install(root,m,key,fetch=download,health=probe):
    """Run before application starts; caller serializes writers. Never replace running binary."""
    verify(m,key);root=Path(root);p=read_pointer(root);v=m['version']
    if version(v)<=version(p['active']):return False
    dest=executable(root,v)
    if dest.exists():raise FileExistsError('Slot existente; intervenção necessária')
    dest.parent.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(dir=dest.parent.parent,prefix='.stage-'))
    try:
        exe=temp/'GENESIS.exe';fetch(m['url'],exe)
        if exe.stat().st_size!=m['size']:raise ValueError('Tamanho divergente')
        with exe.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
        if sha!=m['sha256']:raise ValueError('SHA-256 divergente')
        if not health(exe):raise RuntimeError('Autoteste falhou; versão ativa preservada')
        os.replace(temp,dest.parent)
        atomic_json(root/'active.json',{'active':v,'previous':p['active']})
        return True
    finally:
        if temp.exists():shutil.rmtree(temp)

def rollback(root,health=probe):
    p=read_pointer(root);prev=p.get('previous')
    if not prev or not health(executable(root,prev)):raise RuntimeError('Versão anterior indisponível ou inválida')
    atomic_json(Path(root)/'active.json',{'active':prev,'previous':p['active']});return prev

def check(root,config):
    url=config['manifest_url']
    if urlsplit(url).scheme!='https':raise ValueError('HTTPS obrigatório')
    with urlopen(url,timeout=10) as r:
        if urlsplit(r.geturl()).scheme!='https':raise ValueError('Redirecionamento inseguro')
        body=r.read(65537)
    if len(body)>65536:raise ValueError('Manifesto excessivo')
    return install(root,json.loads(body),config['public_key'])


def launch(root,run=None,health=probe):
    """Preflight and one rollback attempt after an unsuccessful process exit."""
    root=Path(root)
    if run is None:run=lambda exe:subprocess.call([str(exe)],cwd=root)
    p=read_pointer(root);v=p['active'];exe=executable(root,v)
    if not health(exe):
        exe=executable(root,rollback(root,health));return run(exe)
    try:code=run(exe)
    except OSError:code=1
    if code!=0 and p.get('previous'):
        return run(executable(root,rollback(root,health)))
    return code
