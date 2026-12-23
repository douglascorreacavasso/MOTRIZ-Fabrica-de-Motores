from pathlib import Path
import sys,csv,json,hashlib,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(ROOT));from gate import classify
rows=list(csv.DictReader((BASE/'receitas-L1-L7.csv').open(encoding='utf-8-sig',newline='')))
by={r['id']:r for r in rows}
blocked={'L1-'+x for x in ('02','03','06','07','09','10','11','18')}|{'L2-'+x for x in ('09','16','21')}
rejected={'L1-'+x for x in ('01','08','15')}
native={'L2-'+x for x in ('02','10','11','12','13','22')}|{'L3-'+x for x in ('01','02','05')}
def state(dep):
    return 'blocked' if dep in blocked else 'rejected' if dep in rejected else 'native_limited' if dep in native else 'partial'
def receipt(dep):
    # Exact prefix and exact standard receipt name only; do not read arbitrary data.
    dirs=list(BASE.glob(dep+'-*'))
    if len(dirs)!=1:return None
    p=dirs[0]/('receipt-'+dep.lower()+'.json')
    if dep=='L1-01':p=dirs[0]/'receipt-l1-01-v2.json'
    if not p.is_file():
        # L2-08 direct verified independent receipt uses explicit distinct filename.
        if dep=='L2-08':p=dirs[0]/'receipt-l2-08-independent.json'
        elif dep=='L1-12':p=dirs[0]/'receipt-l1-12-node.json'
        else:return None
    if not p.is_file():return None
    raw=p.read_bytes()
    json.loads(raw)
    return {'bytes':raw,'sha256':hashlib.sha256(raw).hexdigest(),'state':state(dep)}
def main():
    # Negative gate tests are independent synthetic data; no fake child proof.
    example=b'fixture';good={'X':{'bytes':example,'sha256':hashlib.sha256(example).hexdigest(),'state':'native_limited'}}
    tests={'limited_never_homologated':classify(['X'],good)['homologated'] is False,'missing_blocks':classify(['Y'],good)['state']=='blocked_main','tampered_blocks':classify(['X'],{'X':dict(good['X'],sha256='bad')})['state']=='blocked_main','rejected_blocks':classify(['X'],{'X':dict(good['X'],state='rejected')})['state']=='blocked_main','duplicate_reject':classify(['X','X'],good)['state']=='invalid_manifest'}
    assert all(tests.values())
    results=[]
    for i in range(7,32):
        rid=f'L4-{i:02d}';r=by[rid];deps=[x.strip() for x in r['receitas_dependentes'].split(';') if x.strip()]
        evidence={x:e for x in deps if (e:=receipt(x)) is not None}
        # Missing base external items remain unverified and never silently ignored.
        result=classify(deps,evidence)
        before={k:v['sha256'] for k,v in evidence.items()}
        assert all(receipt(k)['sha256']==d for k,d in before.items())
        result.update({'recipe_id':rid,'receipt_sha':before,'declared_dependency_count':len(deps),'declared_ids':deps,'known_blocked_or_rejected':[x for x in deps if state(x) in ('blocked','rejected')],'external_base_unverified':bool(r['dependencias_base_externas'].strip()),'source_inputs_unchanged':True,'scope':'dependency review only, no new capability execution; external base dependencies not certified'})
        results.append(result)
        (ROOT/(rid.lower()+'-dependency-review.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
    summary={'gate_tests':tests,'reviewed':len(results),'blocked_main':sum(x['state']=='blocked_main' for x in results),'partial_dependency_review':sum(x['state']=='partial_dependency_review' for x in results),'promoted':0,'results':results,'scope':'review of exact declared receipt dependencies in private matrix order; not integration, not capability test; missing receipt blocks, external dependencies unverified'}
    (ROOT/'receipt-l4-review-07-31.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'}))
    for x in results:print(x['recipe_id'],x['state'],x['blocked_or_rejected'],x['missing_or_invalid'])
if __name__=='__main__':main()

