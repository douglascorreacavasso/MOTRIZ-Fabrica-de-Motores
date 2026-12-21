"""Verify a user-selected update package; never execute an unverified download."""
import re
from pathlib import Path
from .recovery import sha256

def verify_installer(path,expected_sha256):
    path=Path(path)
    if path.suffix.lower()!='.exe' or not path.is_file() or not re.fullmatch('[0-9a-fA-F]{64}',expected_sha256):
        raise ValueError('Informe instalador EXE e SHA-256 oficial de 64 dígitos')
    actual=sha256(path)
    if actual!=expected_sha256.lower():raise ValueError('Hash do instalador divergente; não executar')
    return {'verified':True,'path':str(path.resolve()),'sha256':actual,'limitation':'Verificação de integridade, não assinatura digital. Compare com hash publicado no canal oficial.'}


def stage_update(db,installer,expected_sha256,destination):
    """Stage a verified installer plus database snapshot in a new directory.

    Deliberately does not execute the installer; the user reviews the official
    hash and closes HEUREKA before performing the upgrade.
    """
    import json,shutil
    from .recovery import backup
    checked=verify_installer(installer,expected_sha256)
    destination=Path(destination).resolve()
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():raise FileExistsError(destination)
    # Reserve the destination exclusively. Remove only our new directory on failure.
    destination.mkdir()
    try:
        staged=destination/'Instalar_Windows.exe'
        with Path(checked['path']).open('rb') as src,staged.open('xb') as dst:
            shutil.copyfileobj(src,dst)
        verify_installer(staged,checked['sha256'])
        snapshot=backup(db,destination/'antes-da-atualizacao.sqlite')
        info={'verified':True,'installer':str(staged),'sha256':checked['sha256'],
              'snapshot':snapshot,'status':'aguardando autorização e execução manual',
              'limitation':checked['limitation']}
        (destination/'update.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf-8')
        return info
    except Exception:
        shutil.rmtree(destination);raise

# Automatic checking and verified staging over a fixed official channel.
import json
import os
import tempfile
import threading
import time
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from .version import VERSION

REPO='douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica'
API='https://api.github.com/repos/'+REPO+'/releases/latest'
MAX_SETUP=1_000_000_000

def version_tuple(v):
    if not isinstance(v,str) or not re.fullmatch(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)',v):raise ValueError('Versão estável inválida')
    return tuple(map(int,v.lstrip('v').split('.')))

class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!='https' or u.netloc not in {'api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}:
            raise ValueError('Redirecionamento de atualização não autorizado')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def _open(url):
    return build_opener(OfficialRedirect()).open(Request(url,headers={'User-Agent':'HEUREKA/'+VERSION,'Accept':'application/json' if url==API else 'application/octet-stream'}),timeout=15)

def check_channel(current=VERSION,opener=None):
    opener=opener or _open
    with opener(API) as f:
        raw=f.read(2_000_001)
    if len(raw)>2_000_000:raise ValueError('Resposta do canal excede limite')
    release=json.loads(raw);tag=release['tag_name'];v=version_tuple(tag)
    if release.get('draft') or release.get('prerelease'):raise ValueError('Release não estável')
    if v<=version_tuple(current):return {'state':'atualizado','current':current,'latest':tag.lstrip('v')}
    expected=f'https://github.com/{REPO}/releases/download/{tag}/Instalar_Windows.exe'
    assets=[a for a in release.get('assets',[]) if a.get('name')=='Instalar_Windows.exe']
    if len(assets)!=1:raise ValueError('Instalador oficial ausente ou ambíguo')
    a=assets[0];digest_value=a.get('digest') or ''
    if a.get('browser_download_url')!=expected or not re.fullmatch(r'sha256:[0-9a-f]{64}',digest_value) or type(a.get('size')) is not int or not 1<=a['size']<=MAX_SETUP:
        raise ValueError('Asset sem URL, tamanho ou SHA-256 verificável; siga o canal manual')
    return {'state':'disponivel','current':current,'latest':tag.lstrip('v'),'url':expected,'sha256':digest_value[7:],'bytes':a['size']}

def download_channel(db,destination,current=VERSION,opener=None,expected_version=None):
    """Recheck official metadata, download exact bytes, verify and back up; no auto-execution."""
    opener=opener or _open
    info=check_channel(current,opener)
    if info['state']!='disponivel' or (expected_version and info['latest']!=expected_version):raise ValueError('Nenhuma atualização confirmada; confira novamente')
    destination=Path(destination)
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'Instalar_Windows.exe';total=0;start=time.monotonic()
        with opener(info['url']) as response,p.open('xb') as dst:
            for block in iter(lambda:response.read(1024*1024),b''):
                total+=len(block)
                if total>info['bytes'] or time.monotonic()-start>600:raise ValueError('Download excedeu tamanho ou tempo permitido')
                dst.write(block)
        if total!=info['bytes']:raise ValueError('Tamanho do download divergente')
        return {**stage_update(db,p,info['sha256'],destination),'version':info['latest']}

class UpdateManager:
    """Opt-in startup check, explicit download; preferences local to the database."""
    def __init__(self,db):
        self.db=Path(db);self.pref=self.db.parent/'heureka-update-preference.json'
        self.lock=threading.Lock();self.state={'state':'nao_consultado','current':VERSION}
        try:self.enabled=json.loads(self.pref.read_text(encoding='utf-8')).get('enabled') is True
        except (OSError,ValueError,AttributeError):self.enabled=False
        if self.enabled:threading.Thread(target=self.check,daemon=True).start()
    def status(self):return {**self.state,'auto_check':self.enabled,'platform_supported':os.name=='nt'}
    def configure(self,enabled):
        if type(enabled) is not bool:raise ValueError('Preferência inválida')
        self.pref.parent.mkdir(parents=True,exist_ok=True)
        with self.lock:
            tmp=self.pref.with_suffix('.tmp');tmp.write_text(json.dumps({'enabled':enabled}),encoding='utf-8');tmp.replace(self.pref);self.enabled=enabled
        if enabled:threading.Thread(target=self.check,daemon=True).start()
        return self.status()
    def check(self):
        with self.lock:
            self.state={'state':'consultando','current':VERSION}
            try:self.state=check_channel()
            except (ValueError,OSError,TypeError,KeyError) as e:self.state={'state':'indisponivel','current':VERSION,'detail':str(e)[:300]}
        return self.status()
    def stage(self,expected_version):
        if os.name!='nt':raise ValueError('Download automático do instalador disponível somente em Windows')
        if not isinstance(expected_version,str) or self.state.get('state')!='disponivel' or expected_version!=self.state.get('latest'):raise ValueError('Verifique e confirme uma versão disponível')
        with self.lock:
            target=self.db.parent/'updates'/('v'+expected_version)
            return download_channel(self.db,target,expected_version=expected_version)
