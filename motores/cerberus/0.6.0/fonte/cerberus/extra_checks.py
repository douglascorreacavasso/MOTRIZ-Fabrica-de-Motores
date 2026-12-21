"""Bounded local checks; no target execution or network access."""
import math
import time
from .core import sha


def sbom(v):
    """Check a restricted flat CycloneDX JSON inventory, not vulnerabilities."""
    from .validators import document, row, pending
    d = document(v[0])
    if not isinstance(d, dict) or d.get('bomFormat') != 'CycloneDX':
        raise ValueError('Inventário CycloneDX JSON obrigatório')
    cs = d.get('components')
    if not isinstance(cs, list) or not 1 <= len(cs) <= 20000:
        raise ValueError('Informe 1 a 20000 componentes na lista principal')
    refs, incomplete, duplicates = set(), [], []
    for i, c in enumerate(cs):
        if not isinstance(c, dict):
            raise ValueError('Componente inválido')
        ref = c.get('bom-ref')
        if not all(isinstance(c.get(k), str) and c[k].strip() for k in ('name', 'version', 'type', 'bom-ref')):
            incomplete.append(i)
        if isinstance(ref, str) and ref.strip():
            if ref in refs:
                duplicates.append(i)
            refs.add(ref)
    return [row('inventario-identificacao', not incomplete, {'incompletos':len(incomplete),'indices':incomplete[:100]}, 'VIGILÂNCIA'),
            row('inventario-referencias-unicas', not duplicates, {'duplicados':len(duplicates),'indices':duplicates[:100]}, 'VIGILÂNCIA'),
            pending('vulnerabilidades-e-segredos', 'Sem consulta a base de CVEs, varredura de segredos ou teste de segurança', 'VIGILÂNCIA')], {'componentes':len(cs),'perfil':'CycloneDX JSON, lista principal; não valida o schema completo ou componentes aninhados'}


def ai_eval(v):
    """Exact-match evaluation of imported, labeled results, not model inference."""
    from .validators import document, row, pending
    d = document(v[0]); target = float(v[1]); max_drop = float(v[2])
    if not all(math.isfinite(x) and 0 <= x <= 100 for x in (target,max_drop)):
        raise ValueError('Limites de 0 a 100 pontos percentuais')
    cases = d.get('cases') if isinstance(d,dict) else None
    if not isinstance(cases,list) or not 1 <= len(cases) <= 20000:
        raise ValueError('Informe 1 a 20000 casos')
    ids=set(); before=after=0; regressions=[]; improvements=[]
    for c in cases:
        if not isinstance(c,dict) or not all(isinstance(c.get(k),str) for k in ('id','expected','baseline','candidate')) or not c['id'].strip() or c['id'] in ids:
            raise ValueError('Caso inválido ou ID repetido')
        ids.add(c['id']); b=c['baseline']==c['expected']; a=c['candidate']==c['expected']
        before+=b; after+=a
        if b and not a: regressions.append(c['id'])
        if a and not b: improvements.append(c['id'])
    n=len(cases); old=100*before/n; new=100*after/n
    return [row('ia-exact-match', new>=target, {'percentual':new,'minimo':target}, 'RESISTÊNCIA'),
            row('ia-regressao-agregada', old-new<=max_drop, {'queda_pp':old-new,'maximo_pp':max_drop}, 'INTEGRIDADE'),
            pending('inferencia-verificada', 'Respostas importadas; modelo, dataset, origem e execução não autenticados', 'RESISTÊNCIA')], {'casos':n,'baseline_pct':old,'candidato_pct':new,'regressoes':len(regressions),'ids_regressoes':regressions[:100],'melhorias':len(improvements),'metodo':'igualdade textual exata; não mede qualidade semântica'}


def stability(v):
    """Sample a small closed file over a bounded interval, with a real hash per sample."""
    from .validators import file_bytes, row, pending
    count=int(v[1]); interval=float(v[2]); limit=1024*1024
    if not 2<=count<=20 or not math.isfinite(interval) or not .05<=interval<=1 or (count-1)*interval>10:
        raise ValueError('2–20 amostras; intervalo 0,05–1 s; espera total máxima 10 s')
    samples=[]; start=time.monotonic(); initial=None
    for i in range(count):
        if i: time.sleep(interval)
        try:
            b=file_bytes(v[0],limit); digest=sha(b)
            if i==0: initial=digest
            samples.append({'index':i,'elapsed_s':round(time.monotonic()-start,6),'sha256':digest,'matches_initial':digest==initial})
        except (OSError,ValueError):
            samples.append({'index':i,'elapsed_s':round(time.monotonic()-start,6),'error':'Arquivo ausente, irregular ou acima de 1 MiB'})
    observed_errors=sum('error' in x for x in samples)
    changed=sum(x.get('matches_initial') is False for x in samples) if initial is not None else 0
    rows=[row('leitura-repetida',observed_errors==0,{'erros':observed_errors},'RESISTÊNCIA')]
    rows.append(row('hash-estavel',changed==0,{'amostras-divergentes':changed},'INTEGRIDADE') if initial is not None else pending('hash-estavel','Primeira amostra indisponível'))
    rows.append(pending('estabilidade-alvo','Amostragem breve de arquivo; não testa processo, memória ou longa duração','RESISTÊNCIA'))
    return rows, {'samples':samples,'elapsed_s':round(time.monotonic()-start,6),'intervalo_s':interval}


def ptsa_check(v):
    from .validators import document, pending
    from .core import result
    from .ptsa import evaluate
    data=evaluate(v[0],document(v[1]))
    rows=[result(x['id'],'INTEGRIDADE',x['status'],x['detail']) for x in data['results']]
    rows.append(pending('autenticacao-independente','Integridade dos arquivos não comprova execução e revisão independente'))
    return rows,{'protocol':data['protocol'],'integridade_documental':data['integridade_documental'],'release_authorized':False}
