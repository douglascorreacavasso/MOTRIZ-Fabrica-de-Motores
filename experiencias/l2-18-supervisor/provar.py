from pathlib import Path
import ast,sys,json,hashlib,types
ROOT=Path(__file__).resolve().parent
SRC=ROOT/'bim-source.py';tree=ast.parse(SRC.read_text(encoding='utf-8-sig'))
ns={}
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in {'previa','_resumo_por_codigo'}:exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_bim','exec'),ns)
def review(children,required):
    if len(children)>100 or len(required)>100 or len(set(required))!=len(required):raise ValueError('limits')
    evidence={}
    for row in children:
        if not isinstance(row,dict) or not isinstance(row.get('id'),str) or row['id'] in evidence:raise ValueError('duplicate/invalid child')
        sha=row.get('receipt','')
        valid=isinstance(sha,str) and len(sha)==64 and all(c in '0123456789abcdef' for c in sha)
        # Declared digest is not proof of real external file verification.
        evidence[row['id']]=bool(row.get('state')=='passed' and valid and row.get('fixture_verified') is True)
    pending=[i for i in required if not evidence.get(i,False)]
    return {'schema':'supervisor.fixture/1','pending':pending,'review_eligible':not pending,'external_verified':False}
def main():
    rr={'id':'a','state':'passed','receipt':hashlib.sha256(b'fixed synthetic receipt A').hexdigest(),'fixture_verified':True}
    rr2=dict(rr,id='b',state='blocked')
    positive=review([rr],['a']); negative=review([rr,rr2],['a','b','c'])
    t=types.SimpleNamespace(est={'escritos':['demo.html','nested/index.html'],'propostas_base':[]})
    preview=ns['previa'](t); summary=ns['_resumo_por_codigo']([{'ferramenta':'test','ok':False},{'ferramenta':'review','ok':True}])
    try:review([rr,rr],['a'])
    except ValueError:dup=True
    else:dup=False
    checks={'eligible_fixture':positive['review_eligible'],'blocked_and_absent_preserved':negative['pending']==['b','c'],'bad_receipt_rejects':not review([dict(rr,receipt='fake')],['a'])['review_eligible'],'unverified_rejects':not review([dict(rr,fixture_verified=False)],['a'])['review_eligible'],'duplicate_reject':dup,'native_preview':preview=='nested/index.html','native_summary_failure_visible':'(falhou)' in summary,'never_external_verified':positive['external_verified'] is False}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'source_sha':hashlib.sha256(SRC.read_bytes()).hexdigest(),'positive':positive,'negative':negative,'preview':preview,'summary':summary,'scope':'BIM two pure AST functions, own evidence gate for synthetic children only; no queue state, no process/file operation, no model, no API, no native Fabrica proof'}
    (ROOT/'receipt-l2-18.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
