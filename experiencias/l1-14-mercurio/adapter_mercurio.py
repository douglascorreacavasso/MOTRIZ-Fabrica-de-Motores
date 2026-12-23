"""MERCURIO partial source actual identity model + SOSIA N0 advisory.
Synthetic decorative product catalog only, no real offers, scraping, merges or pricing advice.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from mercurio.core import Offer
from mercurio.identity_rank import assess,FEATURES,SCHEMA
M={'schema':SCHEMA,'features':list(FEATURES),'scope':'synthetic_demo','weights':[-3,2,1,1,1,1,1,1,1,1,-5],'threshold':.75}
def offer(i,title,model,unit='un',variant='blue',condition='new',demo=True):
    return Offer(source=f'synthetic-{i}',external_id=str(i),title=title,currency='BRL',price_cents=100,observed_at='2026-01-01T00:00:00Z',brand='Fixture',model=model,category='toy',variant=variant,condition=condition,unit=unit,demo=demo)
def main():
    cases=[]
    groups=[
        (offer(0,'Decorative cube blue 10 cm','C1'),offer(1,'Blue decorative cube 10 cm','C1'),True,10,10),
        (offer(2,'Toy ring blue 20 cm','R2'),offer(3,'Toy ring blue 20 cm','R2'),True,20,20),
        (offer(4,'Ornamental cup blue 100 ml','U3'),offer(5,'Ornamental cup blue 150 ml','U3'),False,100,150),
        (offer(6,'Decorative ball blue 8 cm','B4'),offer(7,'Decorative ball blue 8 cm','B5'),False,8,8),
        (offer(8,'Toy tiles blue 5 cm','T6','un'),offer(9,'Toy tiles blue 5 cm','T6','kit'),False,5,5),
        (offer(10,'Decorative star blue 12 cm','S7'),offer(11,'Decorative star blue 12 cm','S7',condition='used'),False,12,12),
    ]
    records=[]
    for a,b,truth,x,y in groups:
        for o,v in ((a,x),(b,y)):
            records.append({'title':o.title,'model':o.model,'variant':o.variant,'unit':o.unit,'condition':o.condition,'size':v})
    c=native('sosia',{'registros':records,'campos':{'title':'texto','model':'codigo','variant':'codigo','unit':'codigo','condition':'codigo','size':'numero'}},{'certeza':.8,'folga_numero':0})
    for i,(a,b,truth,_,_) in enumerate(groups):
        base=assess(a,b,M);hint=any(2*i in g and 2*i+1 in g for g in c['grupos_iguais'])
        b0=base['decision']=='candidate_review'
        # SOSIA may only veto/abstain; never bypass baseline conflict, never auto-merge.
        b1=b0 and hint
        cases.append({'pair':i,'truth':truth,'baseline':base,'sosia_same':hint,'candidate_review':b1,'baseline_correct':b0==truth,'candidate_correct':b1==truth})
    try:assess(groups[0][0],offer(99,'Decorative cube blue 10 cm','C1',demo=False),M)
    except ValueError:blocked=True
    else:blocked=False
    gate=blocked and all(x['candidate_correct'] for x in cases)
    rec={'scope':'real MERCURIO partial published offline identity kernel synthetic demonstration model with declared fixture weights, not trained; SOSIA candidate-only veto. No merges, no real offers or price advice',
         'cases':cases,'sosia':c,'baseline_correct':sum(x['baseline_correct'] for x in cases),'candidate_correct':sum(x['candidate_correct'] for x in cases),'real_offer_blocked':blocked,'gate':gate,'source_hashes_lf':{p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in (ROOT/'mercurio').glob('*.py')}}
    (ROOT/'receipt-l1-14.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps({k:v for k,v in rec.items() if k not in ('cases','sosia')},ensure_ascii=True))
    for r in cases:print(r['pair'],r['truth'],r['baseline']['decision'],r['sosia_same'],r['candidate_review'])
if __name__=='__main__':main()

