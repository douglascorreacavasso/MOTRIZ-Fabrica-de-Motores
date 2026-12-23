"""ARGOS real consumer, virtual toy world. CARRASCO native counterexample fed into exact replay.
No network, real systems or exploitation; deliberately injected toy defect.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from argos.world import World,Demo
from argos.engine import investigate,replay,regression,digest
def main():
    world=World((('S..','.#.','..G'),))
    bugs=[]
    for fault in Demo.DEFECTS:
        report=investigate(world,lambda:Demo(world,fault),seed=37,budget=200,strategy='systematic',reduce=True)
        findings=[x['code'] for x in report['findings']]
        bugs.append({'fault':fault,'status':report['status'],'coverage':report['coverage_transitions'],'codes':findings,
             'report_hash':report['sha256'],'pass':report['status']=='passed' if fault=='none' else bool(findings)})
    before=investigate(world,lambda:Demo(world,'bounds'),seed=37,budget=200,strategy='systematic',reduce=True)
    after=investigate(world,lambda:Demo(world,'none'),seed=37,budget=200,strategy='systematic',reduce=True)
    compare=regression(before,after)
    c=native('carrasco',{'regra':'dx >= 0','entradas':{'dx':'inteiro'},'faixas':{'dx':{'min':-1,'max':0}}},{'tentativas':30,'semente':23})
    action=[c['menor_caso']['dx'],0,0]
    bad=replay(world,Demo(world,'bounds'),37,[action]);good=replay(world,Demo(world,'none'),37,[action])
    gate=all(x['pass'] for x in bugs) and compare['gate']=='passed' and c['quebrou'] and action==[-1,0,0] and 'out_of_bounds' in bad[0]['codes'] and not good[0]['codes']
    rec={'scope':'ARGOS source actual toy grid and deliberately injected defects, CARRASCO synthetic rule -> exact replay; not external vulnerability testing','cases':bugs,'comparison':compare,'native_counterexample':c,'defective_replay':bad,'correct_replay':good,'gate':gate,
      'source_hashes_lf':{p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in (ROOT/'argos').glob('*.py')}}
    (ROOT/'receipt-l1-13.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

