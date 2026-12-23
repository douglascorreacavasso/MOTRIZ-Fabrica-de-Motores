from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;SRC=BASE/'L1-19-cerberus-fixture'
sys.path.insert(0,str(SRC))
from cerberus.core import gate
from cerberus.validators import metrics
def evaluate(label,rows):
    p=ROOT/(label+'.json');p.write_text(json.dumps({'samples':rows}),encoding='utf8')
    checks,details=metrics([str(p),100,5]);state=gate(checks)
    return {'state':state,'alert_for_review':state=='REPROVADO','fully_approved':state=='APROVADO','failed_ids':[x['id'] for x in checks if x['status']=='FAIL']}
def main():
    rows=[{'ok':True,'latency_ms':20} for _ in range(20)]
    clean=evaluate('synthetic-clean',rows);slow=evaluate('synthetic-slow',[dict(r,latency_ms=200) for r in rows]);bad=evaluate('synthetic-errors',[dict(r,ok=i>2) for i,r in enumerate(rows)])
    try:evaluate('synthetic-invalid',[{'ok':True,'latency_ms':-1}])
    except ValueError:invalid=True
    else:invalid=False
    checks={'clean_inconclusive':clean['state']=='INCONCLUSIVO' and not clean['fully_approved'],'slow_alert':slow['alert_for_review'],'error_alert':bad['alert_for_review'],'invalid_rejected':invalid,'distinct_checks':slow['failed_ids']!=bad['failed_ids']}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'clean':clean,'slow':slow,'fail':bad,'scope':'offline own CERBERUS metrics, synthetic samples only, no monitoring live systems, no external scanning, no automatic actions, no native MOTRIZ proof','source_hash':hashlib.sha256((SRC/'cerberus'/'validators.py').read_bytes()).hexdigest()}
    (ROOT/'receipt-l2-19.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
