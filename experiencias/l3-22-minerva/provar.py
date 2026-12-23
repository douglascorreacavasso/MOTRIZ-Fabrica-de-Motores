from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;TOUR=BASE/'L2-22-tour-guiado'/'perfil'/'motores'/'tour-guiado'/'0.1.0'
sys.path.insert(0,str(TOUR));from motor import executar
x=json.loads((ROOT/'suggestion.json').read_text());t=executar({'steps':['Exemplo '+x['suggestion'],'Rever exemplo'],'pos':0,'action':'show'})
m=BASE/'L1-04-mnemos-candidato'/'receipt-l1-04.json';r=json.loads(m.read_text(encoding='utf8'))
checks={**x['checks'],'tour_synthetic':t['step']=='Exemplo exercise-b' and not t['executed_action'],'prior_no_retrain':all(c['no_retrain'] for c in r['cases'])}
rec={'checks':checks,'pass_fixture':all(checks.values()),'tour':t,'suggestion':x['suggestion'],'source_hash':(ROOT/'source-hash.txt').read_text().strip().lower(),'mnemos_receipt_sha':hashlib.sha256(m.read_bytes()).hexdigest(),'scope':'Neurobica exact pure suggestion JS with artificial game counts, Tour Guiado actual candidate static transition, prior MNEMOS synthetic no-retrain receipt, no person assessment, diagnosis, healthcare or actual recommendation'}
(ROOT/'receipt-l3-22.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
