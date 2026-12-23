from pathlib import Path
import sys,json,math,re,ast,hashlib,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;M=BASE/'L1-04-mnemos-candidato'/'mnemos'/'core.py';PRO=BASE/'L3-09-proteu'/'receipt-l3-09.json'
sys.path.insert(0,str(BASE/'L1-19-cerberus-fixture'))
from cerberus.core import strict_json
ns={'re':re,'math':math}
for n in ast.parse(M.read_text(encoding='utf-8-sig')).body:
    if isinstance(n,ast.FunctionDef) and n.name in ('identifier','features'):exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_mnemos','exec'),ns)
def main():
    t=time.perf_counter();raw=PRO.read_bytes();old=strict_json(raw)
    x={'feat_a':2,'feat_b':.5};r=ns['features'](x);rejected=[]
    for q in ({'bad key':1},{'feat_a':float('nan')},{'feat_a':True}):
        try:ns['features'](q)
        except ValueError:rejected.append(True)
        else:rejected.append(False)
    checks={'valid_features':r=={'feat_a':2.,'feat_b':.5},'invalid_features':all(rejected),'nonmutating':x=={'feat_a':2,'feat_b':.5},'prior_no_retrain':all(not c['retrain'] for c in old['advisory']),'receipt_preserved':PRO.read_bytes()==raw}
    rec={'id':'L4-09','checks':checks,'pass_fixture':all(checks.values()),'latency_ms':(time.perf_counter()-t)*1000,'scope':'actual MNEMOS feature validation pure AST, CERBERUS strict JSON and PROTEU prior synthetic receipt; no memory DB or retrain, no production integration'}
    (ROOT/'receipt-l4-09-specific.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
