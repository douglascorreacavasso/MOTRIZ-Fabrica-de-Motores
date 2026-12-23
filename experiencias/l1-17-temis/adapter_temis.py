"""TÊMIS partial calibration module on synthetic software load flags only.
No finance, credit, medical or real-world decisions."""
from pathlib import Path
import sys,json,random,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from temis.stress_synthetic_r08 import fit,predict,diagnose_synthetic_batch
def main():
    rng=random.Random(123);history=[]
    for i in range(480):
        regime='nominal' if i%2==0 else 'warm'
        history.append((i,regime,int(rng.random()<(.05 if regime=='nominal' else .12))))
    model=fit(history);n0=predict(model,480,'nominal');unknown=predict(model,480,'saturated')
    bad=False
    try:predict(model,479,'nominal')
    except ValueError:bad=True
    steady=[int(i in set(range(0,240,20))) for i in range(240)]
    # Abrupt overload fixture (last half), and same-frequency but clustered pattern.
    drift=steady[:120]+[int(i%3==0) for i in range(120)]
    cluster=[0]*100+[1]*12+[0]*128
    cases=[]
    for name,x in [('steady',steady),('drift',drift),('cluster',cluster)]:
        b=diagnose_synthetic_batch(x)
        other=native('vigilia',{'leituras':[[v] for v in x]},{'semente':91})
        base_alert=b['kupiec_p']<.01 or (b['christoffersen_ind_p'] is not None and b['christoffersen_ind_p']<.01)
        # Additional drift evidence is advisory only, never automatic risk decision.
        cases.append({'fixture':name,'baseline':b,'native_advisory':other,'base_alert':base_alert,'candidate_alert':base_alert or other['mudou']})
    gate=n0['mode']=='estimate' and unknown['mode']=='abstain' and bad and not cases[0]['candidate_alert'] and all(x['candidate_alert'] for x in cases[1:])
    rec={'scope':'TÊMIS partial source stress_synthetic module on fictitious software overload flags; VIGILIA N0 advisory no real-world risk','estimate_nominal':n0,'abstained_missing_regime':unknown,'temporal_leakage_rejected':bad,'cases':cases,'gate':gate,'source_hashes_lf':{p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in (ROOT/'temis').glob('*.py')}}
    (ROOT/'receipt-l1-17.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8')
    print('GATE',gate,n0['mode'],unknown['mode'],bad,[(x['fixture'],x['base_alert'],x['native_advisory']['mudou'],x['candidate_alert']) for x in cases])
if __name__=='__main__':main()

