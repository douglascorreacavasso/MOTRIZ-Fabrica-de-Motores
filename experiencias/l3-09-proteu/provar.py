from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
P=BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'L1-19-cerberus-fixture')]
from p_v31 import conformidade
from cerberus.core import strict_json
SRC=BASE/'L1-04-mnemos-candidato'/'receipt-l1-04.json'
def advisory(case):
    alarm=case.get('candidate_first_alarm')
    observed=['observar','verificar']+(['revisar'] if alarm is not None else [])
    conformity=conformidade({'variantes':[['observar','verificar','revisar']], 'observado':observed})
    return {'mode':case['mode'],'alert_review':alarm is not None,'recipe_distance':conformity['distancia'],'retrain':False,'activate':False,'no_previous_retrain':case.get('no_retrain') is True}
def main():
    obj=strict_json(SRC.read_bytes());rows=[advisory(c) for c in obj['cases']]
    checks={'four_cases':len(rows)==4,'observations_immutable':all(x['no_previous_retrain'] for x in rows),'no_activation_or_retrain':all(not x['activate'] and not x['retrain'] for x in rows),'stationary_no_alert':not next(x for x in rows if x['mode']=='stationary')['alert_review'],'degradation_alert':all(x['alert_review'] for x in rows if x['mode'] in ('abrupt','gradual')),'recipe_distinct':all(x['recipe_distance']==(0 if x['alert_review'] else 1) for x in rows)}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'advisory':rows,'mnemos_receipt_sha':hashlib.sha256(SRC.read_bytes()).hexdigest(),'scope':'MNEMOS actual previous isolated synthetic drift receipt, CERBERUS strict JSON and Fabrica de Receitas sequence conformity, review recommendations only, no retraining or production DB'}
    (ROOT/'receipt-l3-09.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
