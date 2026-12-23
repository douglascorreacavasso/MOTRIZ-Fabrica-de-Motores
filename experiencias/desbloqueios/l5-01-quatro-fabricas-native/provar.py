from pathlib import Path
import sys,json,time,math,importlib.util,hashlib,copy
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'integrador-das-quatro-fabricas'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
# Exact previous direct four-Factories review adapter as comparator. No generated code.
sp=importlib.util.spec_from_file_location('baseline_l5',BASE/'L5-01-4fabricas'/'provar.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
def task(expr,func,offset=0):
    rows=[]
    for j,(part,vals) in enumerate((('treino',[-3,-2,-1]),('validacao',[0,1,2]),('teste',[3,4,5]))):
        for i,x in enumerate(vals):
            x+=offset;rows.append({'id':f'r{j}-{i}','grupo':f'g{j}-{i}','tempo':j*10+i+1,'particao':part,'x':[x],'target':func(x)})
    return {'schema':'motriz.review.synthetic/1','nodes':[{'id':q} for q in ('input','formula','review')],'edges':[{'source':'input','target':'formula','type':'declared'},{'source':'formula','target':'review','type':'declared'}],'names':['x'],'rows':rows,'cuts':[5,15],'expression':expr,'expected_steps':['read','formula','review'],'observed_steps':['read','formula','review'],'label':'Independent quadratic review'}
def baseline(t):
    train=[r for r in t['rows'] if r['particao']=='treino']
    return old.evaluate({'nodes':t['nodes'],'edges':t['edges'],'X':[r['x'][0] for r in train],'target':[r['target'] for r in train],'expression':t['expression'],'expected_steps':t['expected_steps'],'observed_steps':t['observed_steps'],'label':t['label']})
def main():
    t=task('3*x*x-2*x+5',lambda x:3*x*x-2*x+5)
    p=task('x*x*x-4*x+7',lambda x:x*x*x-4*x+7,7)
    over=dict(t,expression='3*x*x-2*x+5+(x+3)*(x+2)*(x+1)')
    leak=copy.deepcopy(t);leak['rows'][6]['x']=leak['rows'][0]['x'];leak['rows'][6]['target']=leak['rows'][0]['target']
    group=copy.deepcopy(t);group['rows'][6]['grupo']=group['rows'][0]['grupo']
    cycle=copy.deepcopy(t);cycle['edges'].append({'source':'review','target':'input','type':'declared'})
    orphan=dict(t,edges=[{'source':'input','target':'absent','type':'declared'}])
    incomplete=dict(t,observed_steps=['read','review'])
    unknown=dict(t,expression='unknown(x)')
    invalid=dict(t,expression='1/(x-x)')
    dup=copy.deepcopy(t);dup['rows'][2]['x']=dup['rows'][1]['x'];dup['rows'][2]['target']=dup['rows'][1]['target']
    cases=[('quadratic',t,'review_candidate'),('cubic',p,'review_candidate'),('train_only_overfit',over,'review_failure'),('feature_leak',leak,'abstain_split'),('group_leak',group,'abstain_split'),('cycle',cycle,'abstain_graph'),('orphan',orphan,'abstain_graph'),('recipe_drift',incomplete,'review_failure'),('unknown_math',unknown,'abstain_formula'),('nonfinite_math',invalid,'abstain_formula'),('duplicate_within_split',dup,'abstain_split')]
    records=[];direct=[]
    for n,e,expected in cases:
        before=json.dumps(e,sort_keys=True);a=baseline(e);b=executar(e);direct.append(b)
        records.append({'name':n,'expected':expected,'baseline_state':a.get('state'),'candidate_state':b.get('state'),'input_unchanged':json.dumps(e,sort_keys=True)==before,'scores':b.get('scores'),'candidate_matches':b.get('state')==expected,'no_activation':not b.get('activated',True) and not b.get('homologated',True) and not b.get('code_generated',True)})
    checks={'eleven_expected':all(q['candidate_matches'] for q in records),'positive_preservation':all(q['baseline_state']=='review_candidate' and q['candidate_state']=='review_candidate' for q in records[:2]),'overfit_detected':records[2]['baseline_state']=='review_candidate' and records[2]['candidate_state']=='review_failure','false_approvals_reduced':sum(q['baseline_state']=='review_candidate' and q['expected']!='review_candidate' for q in records)>sum(q['candidate_state']=='review_candidate' and q['expected']!='review_candidate' for q in records),'no_activation':all(q['no_activation'] for q in records),'input_unchanged':all(q['input_unchanged'] for q in records)}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);slug='integrador-das-quatro-fabricas';v='0.1.0';f.registrar(slug,con,v,str(P),estado='candidata');job=f.provar(slug,v)['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[job].get('resultado') or {}
    version,path=f.versao_pasta(slug,v);detail=f.detalhe(slug)
    assert version==v and Path(path).resolve()==P.resolve() and detail['motor']['versao_ativa'] is None
    native=C.rodar(path,[{'entrada':e,'parametros':{}} for _,e,_ in cases]);n=native.get('resultados',[])
    real=bool(len(n)==len(direct) and all(q.get('ok') and q.get('saida')==b for q,b in zip(n,direct)))
    active=detail['motor']['versao_ativa'];states=detail['versoes'];proofs=len(detail['provas'])
    f.b.con.close()
    rec={'checks':checks,'direct_gate':all(checks.values()),'native_proof':proof,'native_eleven_equal':real,'registered_version':version,'registered_state':states[0]['estado'],'proof_records':proofs,'active':active,'baseline_false_approvals':sum(q['baseline_state']=='review_candidate' and q['expected']!='review_candidate' for q in records),'candidate_false_approvals':sum(q['candidate_state']=='review_candidate' and q['expected']!='review_candidate' for q in records),'cases':records,'scope':'Actual MOTRIZ candidate registration, proof and contract execution; four source components and existing N0 DIAFRAGMA; math synthetic only; no generated code, production or full megazord certification'}
    (ROOT/'receipt-l5-01-native.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()