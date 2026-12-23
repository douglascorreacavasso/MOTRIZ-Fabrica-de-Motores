"""MNEMOS V0.6.0 consumer drift advisory using native VIGILIA.
No automatic retraining or activation; only test profile trains initial model.
"""
from pathlib import Path
import sys,random,json,statistics,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from mnemos.continuous import ContinuousEngine
from mnemos.core import identifier
SC=('fixture','classification','v1')
def advisory(engine,scope,runner=native):
    scope=tuple(map(identifier,scope))
    baseline=engine.drift(*scope,window=40,threshold=.25)
    with engine.db() as c:
        v=engine._active(c,scope)
        rows=[] if not v else [r[0] for r in c.execute('SELECT error FROM observations WHERE project=? AND task=? AND schema_id=? AND version=? AND error IS NOT NULL ORDER BY seq DESC LIMIT 400',(*scope,v['id']))][::-1]
    if len(rows)<80:return dict(baseline=baseline,advice='insufficient',fallback=False)
    try:
        r=runner('vigilia',{'leituras':[[x] for x in rows]},{'semente':41})
        if not isinstance(r.get('mudou'),bool):raise ValueError('invalid result')
        # Monitor degrading error, not beneficial change; advisory only.
        increase=statistics.mean(rows[-40:])-statistics.mean(rows[:40])
        advice='alert' if r['mudou'] and increase>=.10 else 'stable'
        return dict(baseline=baseline,advice=advice,increase=increase,vigilia=r,fallback=False)
    except (RuntimeError,KeyError,TypeError,ValueError):
        return dict(baseline=baseline,advice=baseline['status'],fallback=True)

def one(seed,mode):
    path=ROOT/(f'{mode}-{seed}.sqlite')
    assert not path.exists(), 'fresh fixture only'
    eng=ContinuousEngine(path);rng=random.Random(seed)
    for split,n in [('train',120),('retention',40),('recent',40)]:
        for i in range(n):
            x=rng.uniform(.5,2.0)*(1 if i%2 else -1)
            eng.add(*SC,{'x':x},int(x>0),split,event_id=f'{split}-{i}')
    fit=eng.train(*SC);assert fit['accepted'] and fit['retention_after']>=.95 and fit['recent_after']>=.95
    assert advisory(eng,SC)['advice']=='insufficient'
    checkpoints=[]
    for i in range(200):
        x=rng.uniform(.5,2)*(1 if i%2 else -1)
        if mode=='stationary':p=.05
        elif mode=='abrupt':p=.05 if i<100 else .90
        elif mode=='gradual':p=.05 if i<100 else .05+.75*(i-100)/100
        else:p=.75 if i<100 else .05
        y=int(x>0)^int(rng.random()<p)
        out=eng.observe(*SC,{'x':x},y,f'obs-{i}')
        assert not out['duplicate'] and out['version']==fit['version']
        if i==5:assert eng.observe(*SC,{'x':x},y,f'obs-{i}')['duplicate']
        if i+1 in [80,100,125,150,175,200]:
            z=advisory(eng,SC)
            assert not z['fallback'];checkpoints.append({'n':i+1,**z})
    with eng.db() as c:
        assert eng._active(c,SC)['id']==fit['version']
        assert c.execute('select count(*) from observations').fetchone()[0]==200
    assert advisory(eng,SC,lambda *args: (_ for _ in ()).throw(RuntimeError('offline fixture')))['fallback']
    return {'seed':seed,'mode':mode,'fit_metrics':{k:v for k,v in fit.items() if k not in ('version','validation_hash','parent')},
            'checkpoints':checkpoints,'baseline_first_alarm':next((x['n'] for x in checkpoints if x['baseline']['status']=='alert'),None),'candidate_first_alarm':next((x['n'] for x in checkpoints if x['advice']=='alert'),None),'no_retrain':True,'duplicate_rejected':True}
def main():
    cases=[one(33,'stationary'),one(49,'abrupt'),one(67,'gradual'),one(83,'recovery')]
    # Gate: no spurious alert stationary/recovery; both drifts detected; not later than baseline on either.
    safe=all(c['candidate_first_alarm'] is None for c in cases if c['mode'] in ('stationary','recovery'))
    prompt=all(c['candidate_first_alarm'] is not None and (c['baseline_first_alarm'] is None or c['candidate_first_alarm']<=c['baseline_first_alarm']) for c in cases if c['mode'] in ('abrupt','gradual'))
    rec={'scope':'real MNEMOS V0.6.0 ContinuousEngine SQLite isolated; SGD-reference, no River execution; VIGILIA native N0 advisory',
         'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'mnemos').glob('*.py')},
         'cases':cases,'gate':safe and prompt,'no_false_alarms':safe,'no_later_than_baseline':prompt,'native_calls':24,'automatic_activations':0,'river_installed_isolated':importlib.util.find_spec('river') is not None}
    (ROOT/'receipt-l1-04.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    for c in cases:print(c['mode'],c['baseline_first_alarm'],c['candidate_first_alarm'])
    print('GATE',rec['gate'],rec['river_installed_isolated'])
if __name__=='__main__':main()

