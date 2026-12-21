"""Measured synthetic benchmark; reproducible workload, no hardware."""
import json, tempfile, os, platform, statistics
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from praxis.hand import simulate_hand
from praxis.physics3d import SCENES3
from praxis.parallel import batch
from praxis.skills3d import Skills3D
from praxis.warmstart import first_feasible


def main():
    base=SCENES3['Obstáculo elevado']; scenes=[replace(base,obstacle=(x,y,.13,.085),height=h) for x in (.43,.48,.53) for y in (-.08,0) for h in (.15,.20,.32,.40)]
    serial=batch(scenes,4,False);parallel=batch(scenes,4,True)
    def signature(r):return [{k:v for k,v in x.items() if k!='pid'} for x in r['rows']]
    assert signature(serial)==signature(parallel)
    with tempfile.TemporaryDirectory() as tmp:
        m=Skills3D(Path(tmp)/'m.sqlite');start=perf_counter()
        for s in scenes:m.learn(s)
        training=perf_counter()-start;rows=[]
        # exact replay plus distinct unseen cases including failure, alternating order
        evaluation=scenes+[replace(s,mass=.31) for s in scenes[:6]]+[SCENES3['Carga pesada'],SCENES3['Inalcançável 3D']]
        for i,s in enumerate(evaluation):
            if i%2: b=first_feasible(s,m);a=first_feasible(s)
            else:a=first_feasible(s);b=first_feasible(s,m)
            rows.append(dict(group='replay' if i<len(scenes) else 'unseen',a_success=a['success'],b_success=b['success'],a_s=a['seconds'],b_s=b['seconds'],a_attempts=len(a['attempts']),b_attempts=len(b['attempts']),warm_hit=b['warm_hit'],a_score=a['best']['score'] if a['best'] else None,b_score=b['best']['score'] if b['best'] else None))
    def aggregate(rows):
        return dict(cases=len(rows),a_success=sum(x['a_success'] for x in rows),b_success=sum(x['b_success'] for x in rows),a_seconds=sum(x['a_s'] for x in rows),b_seconds=sum(x['b_s'] for x in rows),a_median_ms=1000*statistics.median(x['a_s'] for x in rows),b_median_ms=1000*statistics.median(x['b_s'] for x in rows),a_attempts=sum(x['a_attempts'] for x in rows),b_attempts=sum(x['b_attempts'] for x in rows),hits=sum(x['warm_hit'] for x in rows))
    hands=[]
    for mode in ('pinch','power'):
        for mu in (0.,.3,.6,.9):
            r=simulate_hand(mode,friction=mu);hands.append({k:v for k,v in r.items() if k!='frames'})
            if mu==.6:Path(f'evidence/hand_{mode}_v06.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
    report=dict(environment=dict(python=platform.python_version(),cpu_count=os.cpu_count(),affinity=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,cpu_quota=Path('/sys/fs/cgroup/cpu.max').read_text().strip() if Path('/sys/fs/cgroup/cpu.max').exists() else None),parallel=dict(cases=len(scenes),serial_s=serial['seconds'],parallel_s=parallel['seconds'],speedup=serial['seconds']/parallel['seconds'],pids=parallel['pids'],identical=True,success=sum(r['success'] for r in parallel['rows'])),ab=dict(training_s=training,replay=aggregate(rows[:24]),unseen=aggregate(rows[24:]),all=aggregate(rows),rows=rows),grasp=hands)
    Path('evidence/benchmark_v06.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='grasp'},indent=2)[:3500])
if __name__=='__main__':main()
