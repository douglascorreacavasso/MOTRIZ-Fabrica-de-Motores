from pathlib import Path
import ast,sys,json,hashlib
from collections import Counter
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-19-cerberus-fixture'))
from cerberus.core import strict_json
NS={'Counter':Counter,'json':json}
src=ROOT/'evidencia-source.py';t=ast.parse(src.read_text(encoding='utf-8-sig'))
for node in t.body:
    if isinstance(node,ast.FunctionDef) and node.name in ('identidade','grafo_validado'):
        exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_evidence','exec'),NS)
def review(raw):
    g=strict_json(raw)
    if not isinstance(g,dict) or set(g)!={'schema','nodes','edges'} or g['schema']!='babel.fixture/1' or not isinstance(g['nodes'],list) or not isinstance(g['edges'],list) or len(g['nodes'])>100 or len(g['edges'])>200:raise ValueError('contract')
    stats,edges=NS['grafo_validado'](g['nodes'],g['edges'],limite=200)
    problems=sum(stats[k] for k in ('nos_invalidos','ids_ambiguos','arestas_invalidas'))
    return {'structural_candidate':problems==0,'stats':stats,'new_api':'prototype_only_no_execution','homologated':False}
def main():
    base={'schema':'babel.fixture/1','nodes':[{'id':'n1'},{'id':'n2'}],'edges':[{'source':'n1','target':'n2','type':'reads'}]}
    good=review(json.dumps(base).encode());dangling=review(json.dumps(dict(base,edges=[{'source':'n1','target':'missing'}])).encode())
    dups=review(json.dumps(dict(base,nodes=[{'id':'n1'},{'id':'n1'},{'id':'n2'}])).encode())
    checks={'valid_graph':good['structural_candidate'],'invalid_reference':not dangling['structural_candidate'],'duplicate_node':not dups['structural_candidate'],'never_homologated':not good['homologated']}
    for key,raw in [('duplicate_key',b'{"schema":1,"schema":2}'),('nan',b'{"v":NaN}'),('wrong_schema',json.dumps(dict(base,schema='unknown')).encode())]:
        try:review(raw)
        except ValueError:checks[key]=True
        else:checks[key]=False
    rec={'checks':checks,'pass_fixture':all(checks.values()),'good':good,'dangling':dangling,'duplicate':dups,'rules_source_sha':hashlib.sha256(src.read_bytes()).hexdigest(),'new_api_prototype_sha':(ROOT/'newapi-prototype-hash.txt').read_text().strip().lower(),'scope':'CERBERUS strict JSON and Fabrica de Regras typed graph actual pure functions; New API only UI prototype present, not executed, no API/cloud/credentials/automation, BABEL integration partial'}
    (ROOT/'receipt-l3-03.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
