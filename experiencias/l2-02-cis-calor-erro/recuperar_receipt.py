"""Recover persisted proof after fixture receipt serialization failed on NumPy scalar.
No rerun of native proof, no DB writes."""
from pathlib import Path
import sys,json,hashlib,sqlite3
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'mapa-de-calor-do-erro'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit')]
import numpy as np
from motor import executar
a=np.zeros((19,23,3),np.int16);b=a.copy();b[4:9,7:13,0]=100;b[12:14,4:6,1]=15
r=executar({'original':a.tolist(),'reconstruida':b.tolist()});m=np.asarray(r['mapa_erro']);truth=np.abs(a-b).max(2)
checks={'map_exact':bool(np.array_equal(m,truth)),'mae_matches':bool(abs(r['mae_rgb_0_255']-np.abs(a-b).mean())<.00006),
'regional_partition':sum(q['caixa_px'][2]*q['caixa_px'][3] for q in r['regioes'])==19*23,
'regional_count':sum(q['pixels_desvio_maior_que_20'] for q in r['regioes'])==30,
'identical_zero':executar({'original':a.tolist(),'reconstruida':a.tolist()})['mae_rgb_0_255']==0,
'invalid_dimensions_rejected':bool(executar({'original':a.tolist(),'reconstruida':b[:3].tolist()}).get('erro'))}
p=PROFILE/'dados'/'motriz.db'
with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
    raw,approved=c.execute('select resultado,aprovado from provas where slug=? and versao=?',('mapa-de-calor-do-erro','0.1.0')).fetchone()
    active=c.execute('select versao_ativa from motores where slug=?',('mapa-de-calor-do-erro',)).fetchone()[0]
proof=json.loads(raw)
rec={'scope':'CIS _medir actual local source; synthetic aligned arrays only','recovery':'native proof persisted before receipt serializer failed on numpy.bool_; recovered SQLite immutable, recomputed deterministic direct checks only; no native proof rerun',
    'checks':checks,'gate_direct':all(checks.values()),'native_proof':proof,'candidate_active':active,'gate_native':bool(approved and active is None),
    'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.glob('*.py')}}
(ROOT/'receipt-l2-02.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(rec,ensure_ascii=True))

