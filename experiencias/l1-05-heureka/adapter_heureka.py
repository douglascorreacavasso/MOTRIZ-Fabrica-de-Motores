"""L1-05 real HEUREKA fallback + native N0 CAUSA/CARRASCO independent checks.
No PySR/DoWhy execution. Synthetic scientific fixture, NOT causal claim from data alone.
"""
from pathlib import Path
import sys,random,math,json,statistics,hashlib
ROOT=Path(__file__).resolve().parent; BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from heureka.engines import execute
DAG=[['Z','T'],['Z','Y'],['T','Y']]
def causal(seed,beta):
    rng=random.Random(seed);z=[rng.gauss(0,1) for _ in range(160)]
    t=[.45*x+rng.gauss(0,1) for x in z];y=[beta*u+1.6*x+rng.gauss(0,.12) for u,x in zip(t,z)]
    h=execute('causal',{'t':t,'z':z,'y':y,'assume_dag':True},mode='fallback')
    c=native('causa',{'dados':{'T':t,'Z':z,'Y':y},'causa':'T','efeito':'Y','setas':DAG},{'semente':seed})
    assert h['engine']=='numpy-OLS'
    agree=c.get('da_para_responder') and c.get('confiavel') and abs(h['effect']-c['efeito'])<=.2
    accurate=abs(h['effect']-beta)<.1 and abs(c.get('efeito',math.inf)-beta)<.2
    return {'seed':seed,'true_effect':beta,'baseline':h,'native_check':c,'candidate_accepts':bool(agree),'accurate':accurate}
def symbolic(power):
    x=[-2.+i*4/79 for i in range(80)];y=[.7+2*t+.45*t*t+(0 if power==2 else .8*t**3) for t in x]
    h=execute('symbolic',{'x':x,'y':y},mode='fallback')
    a,b,c=h['coefficients']
    # True law is known only in this synthetic experiment; no external scientific ground truth implied.
    expected="0.7+2*x+0.45*x*x"+("" if power==2 else "+0.8*x*x*x")
    rule=f"abs(({a:.17g}+({b:.17g})*x+({c:.17g})*x*x)-({expected})) < 0.05"
    oracle=native('carrasco',{'regra':rule,'entradas':{'x':'numero'},'faixas':{'x':{'min':-3,'max':3}}},{'tentativas':300,'semente':73})
    return {'power':power,'baseline':h,'rule_test':oracle,'candidate_accepts':h['rmse_test']<.05 and not oracle['quebrou']}
def main():
    caus=[causal(19,1.75),causal(41,0),causal(67,-.8)]
    # Missing declared confounder must not yield a confident answer.
    sample=list(range(40));u=native('causa',{'dados':{'T':sample,'Y':sample},'causa':'T','efeito':'Y','setas':[['U','T'],['U','Y'],['T','Y']]},{'semente':17})
    assert not u['da_para_responder']
    try:execute('causal',{'t':sample,'z':sample,'y':sample,'assume_dag':False},mode='fallback')
    except ValueError:bad=True
    else:bad=False
    assert bad
    sym=[symbolic(2),symbolic(3)]
    gate=all(r['candidate_accepts'] and r['accurate'] for r in caus) and sym[0]['candidate_accepts'] and not sym[1]['candidate_accepts']
    receipt={'scope':'HEUREKA v1.0.0 real offline fallback, native N0 CAUSA and CARRASCO only; no external PySR/DoWhy/Julia execution',
      'causal':caus,'unmeasured_declared_confounder':u,'assumption_missing_rejected':bad,'symbolic':sym,'gate':gate,
      'source_hashes_lf':{f.name:hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in (ROOT/'heureka').glob('*.py')}}
    (ROOT/'receipt-l1-05.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    for c in caus:print('causal',c['true_effect'],c['baseline']['effect'],c['native_check'].get('efeito'),c['candidate_accepts'])
    for q in sym:print('symbolic',q['power'],q['baseline']['rmse_test'],q['rule_test']['quebrou'],q['candidate_accepts'])
    print('GATE',gate)
if __name__=='__main__':main()

