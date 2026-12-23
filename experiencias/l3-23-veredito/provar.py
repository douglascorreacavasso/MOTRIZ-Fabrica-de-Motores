from pathlib import Path
import sys,json,math,ast,hashlib
from typing import Iterable
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
ns={'math':math,'Iterable':Iterable}
for file,names in [('stats-source.py',{'benjamini_hochberg','p_ajustado_bh'}),('util-source.py',{'media'})]:
    for n in ast.parse((ROOT/file).read_text(encoding='utf-8-sig')).body:
        if isinstance(n,ast.FunctionDef) and n.name in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'pure_stats','exec'),ns)
def main():
    r=json.loads((BASE/'L2-25-contador-tentativas'/'receipt-l2-25.json').read_text(encoding='utf8'))
    ps=[.001,.01,.2,.9];q=ns['p_ajustado_bh'](ps);passed=ns['benjamini_hochberg'](ps)
    rmse=[a['candidate_rmse'] for a in r['attempts']];mean=ns['media'](rmse)
    checks={'four_fixed_adjustments':all(abs(a-b)<1e-12 for a,b in zip(q,[.004,.02,.26666666666666666,.9])),'expected_bh':passed==[True,True,False,False],'all_attempts':len(rmse)==40,'mean_independent':abs(mean-sum(rmse)/40)<1e-10,'retrospective_only':r['audit']['status_cientifico']=='retrospectivo'}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'synthetic_p_values':ps,'adjusted':q,'mean_rmse_all_attempts':mean,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('stats-source.py','util-source.py')},'scope':'pure BH arithmetic from esoteric lab and MARKETRON mean on artificial scientific attempts; no lottery, gambling, paranormal prediction, marketing targeting or claims of efficacy; no full integration'}
    (ROOT/'receipt-l3-23.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
