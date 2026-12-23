from pathlib import Path
import sys,json,hashlib,copy
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L7-megazords-review'))
from gate import classify
def main():
    paths={'L5-31':BASE/'L5-31-plan-review-api'/'receipt-l5-31-plan-review.json','L6-03':ROOT/'receipt-l6-03-demo-replay.json','L6-07':BASE/'L6-07-discovery-api'/'receipt-l6-07-discovery.json'}
    evidence={}
    for id,p in paths.items():
        b=p.read_bytes();evidence[id]={'bytes':b,'sha256':hashlib.sha256(b).hexdigest(),'state':'native_limited' if id=='L5-31' else 'partial'}
    rip=json.loads(evidence['L6-03']['bytes'].decode('utf-8-sig'));old=json.loads((BASE/'L6-dependency-review'/'l6-03-dependency-review.json').read_text(encoding='utf8'));planner=json.loads(evidence['L5-31']['bytes']);lab=json.loads(evidence['L6-07']['bytes'])
    prior=json.loads((BASE/'L6-07-discovery-api'/'receipt-l7-02-partial-chain.json').read_text(encoding='utf8'))
    core=classify(list(paths),evidence)
    altered=copy.deepcopy(evidence);altered['L6-03']['bytes']+=b' '
    checks={'prior_blocker':prior['gate']['blocked_or_rejected']==['L6-03'],'new_real_source_clone':rip['gate'] and len(rip['checks'])==14 and all(rip['checks'].values()) and len(rip['manifest']['files'])==4,'rollback_and_cleanup':rip['rollback']['restored'] and rip['rollback']['originalUnchanged'] and not rip['rollback']['hiddenBackup'] and rip['temporaries_removed'],'planner_gate_preserved':planner['gate'],'discovery_gate_preserved':lab['gate'],'component_gate_partial':core['state']=='partial_dependency_review' and len(core['limited'])==3 and not core['blocked_or_rejected'],'inherited_gate_preserved':old['state']=='blocked_main' and set(old['blocked_or_rejected'])=={'L5-02','L5-03','L5-04'},'whole_system_not_approved':not core['homologated'] and not core['child_execution'],'tamper_detected':'L6-03' in classify(list(paths),altered)['missing_or_invalid']}
    rec={'id':'L7-02','checks':checks,'review_fixture_pass':all(checks.values()),'component_evidence_gate':core,'whole_system_gate':{'state':'blocked_main_inherited','inherited_blockers':old['blocked_or_rejected'],'limited':old['limited'],'homologated':False,'program_created':False,'activated':False},'receipt_sha256_local':{k:v['sha256'] for k,v in evidence.items()},'rip_commit':'904fd9beb650942b97985192655ba1ed650ec3cf','rip_receipt_git_blob':'a4cdf609791806d3ef21104d47ec4712095a705c','whole_system_homologated':False,'scope':'RIP real Node source-only demo proof advances L6-03 from serialization to component partial. L7-02 direct three components have evidence but inherited CIS/RIP/RIP Studio gates still blocked; no commercial clone, installer, GUI or generated program'}
    (ROOT/'receipt-l7-02-component-overlay.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()