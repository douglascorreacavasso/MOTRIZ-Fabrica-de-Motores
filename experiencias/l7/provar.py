from pathlib import Path
import sys,csv,json,hashlib,ast,importlib.util,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(ROOT));from gate import classify
rows=list(csv.DictReader((BASE/'receitas-L1-L7.csv').open(encoding='utf-8-sig',newline='')));by={r['id']:r for r in rows}
def locate(dep):
 level=int(dep[1]);num=int(dep[-2:])
 if level==6:p=BASE/'L6-dependency-review'/f'{dep.lower()}-dependency-review.json';state='blocked'
 elif level==5:
    if num==1:p=BASE/'L5-01-4fabricas'/'receipt-l5-01.json';state='partial'
    else:p=BASE/'L5-02-34-dependency-review'/f'{dep.lower()}-dependency-review.json';state='blocked' if json.loads(p.read_text())['state']=='blocked_main' else 'partial'
 elif level==4:
    if 7<=num<=31:p=BASE/'L4-07-31-dependency-review'/f'{dep.lower()}-dependency-review.json';state='blocked' if num in (29,16,23) else 'partial'
    else:
        ds=list(BASE.glob(dep+'-*'))
        if len(ds)!=1:return None
        p=ds[0]/f'receipt-{dep.lower()}.json';state='partial'
 else:return None
 if not p.is_file():return None
 raw=p.read_bytes();json.loads(raw);return {'bytes':raw,'sha256':hashlib.sha256(raw).hexdigest(),'state':state}
def proof01():
 # An explicit fictional order review state, no merchant/payment/communication.
 def review(order):
    if order.get('origin')!='synthetic_fixture':return {'state':'abstain','external_action':False}
    return {'state':'review_only' if order.get('approved') is True else 'await_review','external_action':False}
 a=review({'origin':'synthetic_fixture','approved':False});b=review({'origin':'synthetic_fixture','approved':True});c=review({'origin':'real','approved':True})
 return {'checks':{'missing_approval':a['state']=='await_review','approved_fixture_only_review':b['state']=='review_only','nonfixture_abstain':c['state']=='abstain','no_external_action':all(not x['external_action'] for x in (a,b,c))},'scope':'own fictional order review gate only, no payments/customer contact/marketing/market data; upstream store blocked'}
def proof02():
 p=BASE/'L5-01-4fabricas'/'provar.py';s=importlib.util.spec_from_file_location('four',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 t={'nodes':[{'id':'demo'},{'id':'measure'}],'edges':[{'source':'demo','target':'measure','type':'declared'}],'X':[1,2,3],'target':[4,9,16],'expression':'(x+1)*(x+1)','expected_steps':['measure','review'],'observed_steps':['measure','review'],'label':'Candidate motor demo'}
 a=m.evaluate(t);b=m.evaluate(dict(t,expression='x.real'))
 return {'checks':{'four_factory_actual_component':a['state']=='review_candidate','unsupported_expression_abstains':b['state']=='abstain_formula','no_activation':not a['activated']},'scope':'four Factory pure adapter executed on new synthetic formula; no new production motor/program, no cloning/installation, all megazord main gates blocked'}
def proof03():
 p=BASE/'L2-18-supervisor'/'bim-source.py';ns={}
 for n in ast.parse(p.read_text(encoding='utf-8-sig')).body:
    if isinstance(n,ast.FunctionDef) and n.name=='_resumo_por_codigo':exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_bim','exec'),ns)
 summary=ns['_resumo_por_codigo']([{'ferramenta':'review','ok':True},{'ferramenta':'voice','ok':False},{'ferramenta':'screen_action','ok':False}])
 tour=BASE/'L2-22-tour-guiado'/'perfil'/'motores'/'tour-guiado'/'0.1.0'
 s=importlib.util.spec_from_file_location('tour',tour/'motor.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 t=m.executar({'steps':['review synthetic','await human'],'pos':0,'action':'next'})
 return {'checks':{'blocked_children_visible':'voice (falhou)' in summary and 'screen_action (falhou)' in summary,'static_review_step':t['pos']==1,'no_external_action':not t['executed_action']},'scope':'actual pure BIM summary and static Tour candidate only, no assistant process, camera/screen/voice, automation, model, computer control or user data'}
def main():
 results=[]
 for i,f in enumerate((proof01,proof02,proof03),1):
    rid=f'L7-{i:02d}';deps=[x.strip() for x in by[rid]['receitas_dependentes'].split(';') if x.strip()];ev={d:r for d in deps if (r:=locate(d)) is not None}
    gate=classify(deps,ev);h={k:v['sha256'] for k,v in ev.items()};assert all(locate(k)['sha256']==sha for k,sha in h.items())
    p=f();r={'recipe_id':rid,'declared_ids':deps,'gate':gate,'receipt_sha':h,'specific':p,'pass_fixture':all(p['checks'].values()),'whole_system_homologated':False,'activated':False}
    (ROOT/f'receipt-{rid.lower()}.json').write_text(json.dumps(r,indent=2));results.append(r)
    print(json.dumps(r))
 rec={'reviewed':len(results),'blocked_main':sum(r['gate']['state']=='blocked_main' for r in results),'partial_fixture_pass':sum(r['pass_fixture'] for r in results),'promoted':0,'results':results}
 (ROOT/'receipt-l7-final.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':main()
