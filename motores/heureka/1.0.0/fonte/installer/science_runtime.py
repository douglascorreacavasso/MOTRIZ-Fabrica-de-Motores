"""Build optional, relocatable Windows scientific Python (3.12 x64)."""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
URL='https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
SHA256='4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
NAMES=('pysr','pysindy','dowhy')

def main():
    if sys.platform!='win32' or sys.version_info[:2]!=(3,12) or sys.maxsize<2**32:
        raise SystemExit('Build requires CPython 3.12 Windows x64')
    dist=ROOT/'dist'/'HEUREKA'
    if not (dist/'HEUREKA.exe').is_file():raise SystemExit('Build frozen launcher first')
    target=dist/'science_runtime'
    if target.exists():raise SystemExit('Start from a clean frozen distribution')
    with tempfile.TemporaryDirectory(prefix='heureka-science-',dir=dist) as tmp:
        work=Path(tmp); archive=work/'python.zip'; runtime=work/'runtime';runtime.mkdir()
        with urllib.request.urlopen(URL,timeout=60) as src,archive.open('wb') as dst:
            shutil.copyfileobj(src,dst)
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA256:raise SystemExit('Python archive hash mismatch')
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                if Path(member.filename).name!=member.filename or ':' in member.filename or member.is_dir():
                    raise SystemExit('Unexpected embedded archive member')
                z.extract(member,runtime)
        vendor=runtime/'Lib'/'site-packages';vendor.mkdir(parents=True)
        subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--only-binary=:all:',
                        '--target',str(vendor),'-r',str(ROOT/'installer'/'science-win.lock')],check=True)
        (runtime/'python312._pth').write_text('python312.zip\n.\nLib/site-packages\nworker\nimport site\n',encoding='ascii')
        worker=runtime/'worker';worker.mkdir()
        shutil.copy(ROOT/'installer'/'worker_entry.py',worker/'entry.py')
        shutil.copytree(ROOT/'heureka',worker/'heureka',ignore=shutil.ignore_patterns('ui','__pycache__','*.pyc'))
        distributions=list(md.distributions(path=[str(vendor)]))
        packages={d.metadata['Name'].lower():d.version for d in distributions}
        licensing=[{'name':d.metadata['Name'],'version':d.version,'license_expression':d.metadata.get('License-Expression'),
                    'license_files':[str(f) for f in (d.files or []) if 'license' in str(f).lower() or 'copying' in str(f).lower()]} for d in distributions]
        (runtime/'third-party-inventory.json').write_text(json.dumps(licensing,indent=2),encoding='utf-8')
        info={'protocol':1,'python_version':'3.12.10','versions':{n:packages[n] for n in NAMES},
              'packages':dict(sorted(packages.items())),'python_archive_sha256':SHA256}
        (runtime/'runtime.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        request=work/'request.json';reply=work/'reply.json'
        request.write_text('{"protocol":1,"action":"probe"}',encoding='utf-8')
        subprocess.run([str(runtime/'python.exe'),'-I',str(worker/'entry.py'),str(request),str(reply)],check=True,timeout=60)
        actual=json.loads(reply.read_text(encoding='utf-8'))['result']
        if actual['versions']!=info['versions'] or actual['python_version']!=info['python_version']:
            raise SystemExit('Private interpreter probe mismatch')
        runtime.rename(target)
    print(json.dumps(info,indent=2))

if __name__=='__main__':main()
