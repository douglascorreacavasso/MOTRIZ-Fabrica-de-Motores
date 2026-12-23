from pathlib import Path
import sys,json,hashlib,copy
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'L7-megazords-review'),str(BASE/'L5-31-plan-review-api')]
from gate import classify
# Same digest convention used by freeze and review manifest.
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def main():
    paths={'L5-31':BASE/'L5-31-plan-review-api'/'receipt-l5-31-plan-review.json','L6-03':BASE/'L6-specific'/'receipt-l6-03-specific.json','L6-07':ROOT/'receipt-l6-07-discovery.json'}
    evidence={}
    for id,p in paths.items():
        b=p.read_bytes();evidence[id]={'bytes':b,'sha256':hashlib.sha256(b).hexdigest(),'state':'blocked' if id=='L6-03' else 'native_limited' if id=='L5-31' else 'partial'}
    deps=list(paths);g=classify(deps,evidence)
    lab=json.loads(evidence['L6-07']['bytes']);planner=json.loads(evidence['L5-31']['bytes']);rip=json.loads(evidence['L6-03']['bytes'])
    accepted=[r for r in lab['hypotheses'] if r['state']=='reviewed_hypothesis']
    good=all(r['frozen_sha256']==digest(r['frozen']) and r['candidate']['manifest_sha256']==digest(r['candidate_manifest']) and all(q['acerto']==1 for q in r['candidate_manifest']['evidence']['review_scores'].values()) and not r['activated'] for r in accepted)
    bad=copy.deepcopy(evidence);bad['L6-07']['bytes']+=b' '
    missing=dict(evidence);missing.pop('L5-31')
    checks={'planner_real_gate':planner['gate'] and planner['checks']['catalog_unchanged'],'discovery_real_gate':lab['gate'],'four_bound_manifests':len(accepted)==4 and good,'step_refused':lab['hypotheses'][-1]['candidate_manifest'] is None,'leak_refused_before_discovery':not lab['leak']['discovery_called'],'rip_still_blocked':not rip['whole_system_tested'] and g['blocked_or_rejected']==['L6-03'],'no_full_homologation':not g['homologated'] and not g['child_execution'],'tampered_receipt_rejected':'L6-07' in classify(deps,bad)['missing_or_invalid'],'missing_receipt_rejected':'L5-31' in classify(deps,missing)['missing_or_invalid']}
    rec={'id':'L7-02','checks':checks,'pass_review_fixture':all(checks.values()),'gate':g,'dependencies':{k:{'state':v['state'],'local_receipt_sha256':v['sha256']} for k,v in evidence.items()},'accepted_hypothesis_manifest_sha256':[x['candidate']['manifest_sha256'] for x in accepted],'whole_system_homologated':False,'activated':False,'scope':'review-only transfer of fresh L5-31 and L6-07 evidence; L6-03 RIP execution/creation not established. Original dependency gate remains blocked; no generated program executed'}
    (ROOT/'receipt-l7-02-partial-chain.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()