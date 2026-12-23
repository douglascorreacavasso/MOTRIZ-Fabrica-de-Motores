from pathlib import Path
import sys,json,ast,hashlib
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PESQ=BASE/'L2-24-leitor-datasheet'/'pesquisador-source.py'
sys.path[:0]=[str(BASE/'L1-19-cerberus-fixture'),str(BASE/'L2-25-contador-tentativas')]
from cerberus.core import strict_json
from auditoria_temporal import placar
ns={'urlsplit':urlsplit,'urlunsplit':urlunsplit,'parse_qsl':parse_qsl,'urlencode':urlencode}
node=next(n for n in ast.parse(PESQ.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name=='canonical_url')
exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_pure','exec'),ns)
def evaluate(raw):
    x=strict_json(raw)
    if not isinstance(x,list) or len(x)>100:raise ValueError('list')
    sources=[ns['canonical_url'](s) for s in x]
    return {'declared':len(x),'unique':len(set(sources)),'verified':False,'fetch':False}
def main():
    a=['https://example.invalid/a','https://example.invalid/a?utm_source=demo#x','https://example.invalid/b']
    r=evaluate(json.dumps(a).encode());bad=[]
    for raw in (b'["file:///x"]',b'["https://user:pass@example.invalid/a"]',b'[NaN]'):
        try:evaluate(raw)
        except ValueError:bad.append(True)
        else:bad.append(False)
    checks={'dedupe':r['unique']==2 and r['declared']==3,'invalid_references':all(bad),'no_fetch':not r['fetch'],'no_evidence_fabrication':not r['verified']}
    score=placar([int(r['unique']==2)],[int(len(a)==2)])
    rec={'checks':checks,'pass_fixture':all(checks.values()),'result':r,'mrc_descriptive_single_case':score,'scope':'actual Pesquisador pure normalization, CERBERUS strict JSON, MRC descriptive score only; fake source labels, no lookup, no claims about evidence validity, no statistical inference'}
    (ROOT/'receipt-l3-16.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
