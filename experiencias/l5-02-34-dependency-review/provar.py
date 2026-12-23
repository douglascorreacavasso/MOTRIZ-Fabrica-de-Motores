from pathlib import Path
import sys,csv,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(ROOT));from gate import classify
rows=list(csv.DictReader((BASE/'receitas-L1-L7.csv').open(encoding='utf-8-sig',newline='')));by={r['id']:r for r in rows}
blocked_l4={3,6,7,8,10,11,12,13,14,15,16,17,20,21,22,23,24,25,28,29}
def locate(dep):
    num=int(dep[-2:]);level=int(dep[1])
    if level==4:
        if 7<=num<=31:
            directory=('L4-09-10-specific' if num in (9,10) else 'L4-16-19-specific' if num in (16,17,18,19) else 'L4-22-31-specific' if num in (22,26,27,30,31) else None)
            p=BASE/directory/f'receipt-{dep.lower()}-specific.json' if directory else BASE/'L4-07-31-dependency-review'/f'{dep.lower()}-dependency-review.json'
        elif 32<=num<=35:p=BASE/'L4-32-35-fabricas'/f'receipt-{dep.lower()}.json'
        elif 36<=num<=38:p=BASE/'L4-36-38-specific'/f'receipt-{dep.lower()}.json'
        else:
            dirs=list(BASE.glob(dep+'-*'))
            if len(dirs)!=1:return None
            p=dirs[0]/f'receipt-{dep.lower()}.json'
    else:
        dirs=list(BASE.glob(dep+'-*'))
        if len(dirs)!=1:return None
        p=dirs[0]/f'receipt-{dep.lower()}.json'
    if not p.is_file():return None
    raw=p.read_bytes();json.loads(raw)
    state='blocked' if level==4 and num in blocked_l4 else 'partial'
    return {'bytes':raw,'sha256':hashlib.sha256(raw).hexdigest(),'state':state}
def main():
    records=[]
    for i in range(2,35):
        rid=f'L5-{i:02d}';deps=[x.strip() for x in by[rid]['receitas_dependentes'].split(';') if x.strip()]
        evidence={d:e for d in deps if (e:=locate(d)) is not None};r=classify(deps,evidence)
        h={k:v['sha256'] for k,v in evidence.items()};assert all(locate(k)['sha256']==sha for k,sha in h.items())
        r.update({'recipe_id':rid,'declared_ids':deps,'receipt_sha':h,'receipt_inputs_unchanged':True,'consumer_changes':False,'consumer_runtime_tested':False,'scope':'dependency review only; main consumer program not modified or certified, inherited gates explicit'})
        (ROOT/f'{rid.lower()}-dependency-review.json').write_text(json.dumps(r,indent=2));records.append(r)
    result={'reviewed':len(records),'blocked_main':sum(r['state']=='blocked_main' for r in records),'partial_review':sum(r['state']=='partial_dependency_review' for r in records),'promoted':0,'records':records}
    (ROOT/'receipt-l5-review-02-34.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='records'}))
    for r in records:print(r['recipe_id'],r['state'],r['blocked_or_rejected'],r['missing_or_invalid'])
if __name__=='__main__':main()
