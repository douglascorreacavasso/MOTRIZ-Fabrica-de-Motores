from pathlib import Path
import sys,json,hashlib,ast
from collections import Counter
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-19-cerberus-fixture'))
from cerberus.core import strict_json
F=BASE/'L3-03-babel-parcial'/'evidencia-source.py';ns={'Counter':Counter,'json':json}
for n in ast.parse(F.read_text(encoding='utf-8-sig')).body:
    if isinstance(n,ast.FunctionDef) and n.name in ('identidade','grafo_validado'):exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_rules','exec'),ns)
T=BASE/'L1-17-temis-fixture'/'receipt-l1-17.json';C=BASE/'L2-19-vigia'/'receipt-l2-19.json'
def main():
    t=strict_json(T.read_bytes());c=strict_json(C.read_bytes())
    clean=next(x for x in t['cases'] if x['fixture']=='steady')
    drift=next(x for x in t['cases'] if x['fixture']=='drift')
    def review(tc,cc):
        # Two actual prior synthetic source receipts. No prod decision.
        needs=tc['candidate_alert'] or cc['alert_for_review']
        return {'review':needs,'state':'review' if needs else 'inconclusive','authorized_action':False}
    a=review(clean,c['clean']);b=review(drift,c['slow']);stats,_=ns['grafo_validado']([{'id':'temis'},{'id':'cerberus'},{'id':'review'}],[{'source':'temis','target':'review','type':'advisory'},{'source':'cerberus','target':'review','type':'advisory'}])
    checks={'clean_inconclusive':a['state']=='inconclusive','drift_review':b['review'],'no_automatic_action':not a['authorized_action'] and not b['authorized_action'],'typed_graph':stats['arestas_invalidas']==0 and stats['tipos_arestas']['advisory']==2}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'clean':a,'drift':b,'graph':stats,'receipt_sha':{n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in [('temis',T),('cerberus',C)]},'scope':'prior synthetic software load and latency evidence, actual TEMIS/CERBERUS receipts and typed Fabrica graph, advisory only; no real risk/finance/credit/medical/security testing or automated intervention'}
    (ROOT/'receipt-l3-17.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
