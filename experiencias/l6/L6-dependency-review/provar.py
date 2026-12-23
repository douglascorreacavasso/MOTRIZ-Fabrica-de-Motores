from pathlib import Path
import sys,csv,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(ROOT));from gate import classify
rows=list(csv.DictReader((BASE/'receitas-L1-L7.csv').open(encoding='utf-8-sig',newline='')));by={r['id']:r for r in rows}
def locate(dep):
 level=int(dep[1]);num=int(dep[-2:])
 if level==5:
    if num==1:p=BASE/'L5-01-4fabricas'/'receipt-l5-01.json';state='partial'
    else:
        p=BASE/'L5-02-34-dependency-review'/f'{dep.lower()}-dependency-review.json';d=json.loads(p.read_text());state='blocked' if d['state']=='blocked_main' else 'partial'
 elif level==4:
    if 7<=num<=31:p=BASE/'L4-07-31-dependency-review'/f'{dep.lower()}-dependency-review.json';state='blocked' if num in (7,8,10,11,12,13,14,15,16,17,20,21,22,23,24,25,28,29) else 'partial'
    else:
        ds=list(BASE.glob(dep+'-*'))
        if len(ds)!=1:return None
        p=ds[0]/f'receipt-{dep.lower()}.json';state='blocked' if num in (3,6) else 'partial'
 else:return None
 if not p.is_file():return None
 raw=p.read_bytes();json.loads(raw);return {'bytes':raw,'sha256':hashlib.sha256(raw).hexdigest(),'state':state}
def main():
 records=[]
 for i in range(1,10):
    rid=f'L6-{i:02d}';deps=[x.strip() for x in by[rid]['receitas_dependentes'].split(';') if x.strip()];e={d:r for d in deps if (r:=locate(d)) is not None}
    r=classify(deps,e);h={k:v['sha256'] for k,v in e.items()};assert all(locate(k)['sha256']==sha for k,sha in h.items())
    r.update({'recipe_id':rid,'declared_ids':deps,'receipt_sha':h,'unchanged':True,'whole_system_tested':False,'activated':False,'scope':'dependency review, not a complete ecosystem'})
    (ROOT/f'{rid.lower()}-dependency-review.json').write_text(json.dumps(r,indent=2));records.append(r)
 rec={'reviewed':len(records),'blocked_main':sum(r['state']=='blocked_main' for r in records),'partial_review':sum(r['state']=='partial_dependency_review' for r in records),'promoted':0,'records':records}
 (ROOT/'receipt-l6-review.json').write_text(json.dumps(rec,indent=2));print(json.dumps({k:v for k,v in rec.items() if k!='records'}))
 for r in records:print(r['recipe_id'],r['state'],r['blocked_or_rejected'],r['missing_or_invalid'])
if __name__=='__main__':main()
