"""Read-only PTSA evidence gate. Hashes establish integrity, not truth or authorship."""
import hashlib
import json
from pathlib import Path

GATES = ('G0','G1','G2','G3','G4','G5','G6')
MAX_BYTES = 32 * 1024 * 1024

def read_limited(path):
    with path.open('rb') as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('Arquivo excede limite de 32 MiB')
    return data

def evaluate(root, manifest):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Raiz de evidências precisa ser diretório')
    if not isinstance(manifest, dict) or manifest.get('protocol') != 'PTSA 1.0':
        raise ValueError('Manifesto PTSA 1.0 obrigatório')
    if not isinstance(manifest.get('gates'), dict) or set(manifest['gates']) - set(GATES):
        raise ValueError('Portões inválidos')
    rows = []
    for gate in GATES:
        item = manifest['gates'].get(gate, {})
        if not isinstance(item, dict):
            raise ValueError(f'{gate}: registro inválido')
        status = item.get('status', 'NOT_RUN')
        if status not in ('PASS', 'FAIL', 'NOT_RUN', 'NA'):
            raise ValueError(f'{gate}: estado inválido')
        detail = 'Sem evidência suficiente'
        if status == 'FAIL':
            detail = 'Falha declarada; bloqueia o candidato'
        elif status == 'NA':
            # Scope exemptions are not automatically approved by a manifest.
            status, detail = 'NOT_RUN', 'N/A requer revisão autorizada; não aceito automaticamente'
        elif status == 'PASS':
            evidence = item.get('evidence')
            try:
                if not isinstance(evidence, dict) or not isinstance(evidence.get('path'), str):
                    raise ValueError('Referência ausente')
                rel = Path(evidence['path'])
                if rel.is_absolute() or '..' in rel.parts:
                    raise ValueError('Caminho fora do escopo')
                p = (root / rel).resolve(strict=True)
                if not p.is_relative_to(root) or not p.is_file():
                    raise ValueError('Arquivo fora do escopo ou irregular')
                digest = hashlib.sha256(read_limited(p)).hexdigest()
                if digest != evidence.get('sha256'):
                    raise ValueError('Hash divergente')
                if not isinstance(item.get('reviewer'), str) or not item['reviewer'].strip():
                    raise ValueError('Revisor não declarado')
                detail = 'Hash confere; execução e identidade do revisor não autenticadas'
            except (OSError, ValueError) as exc:
                status, detail = 'NOT_RUN', str(exc)
        rows.append({'id':gate,'status':status,'detail':detail})
    verdict = 'REPROVADO' if any(r['status']=='FAIL' for r in rows) else 'INCONCLUSIVO'
    return {'status':verdict,'protocol':'PTSA 1.0','results':rows,
            'integridade_documental':all(r['status']=='PASS' for r in rows),
            'release_authorized':False,'nota':'Gate documental somente; hashes não comprovam execução, independência ou autorização de publicação.'}

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root'); p.add_argument('manifest'); a=p.parse_args()
    result=evaluate(a.root,json.loads(read_limited(Path(a.manifest))))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 3 if result['status']=='REPROVADO' else 2

if __name__=='__main__':
    raise SystemExit(main())
