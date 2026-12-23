from pathlib import Path
import sys,json,ast,math,re,unicodedata,importlib.util,hashlib,time
from collections import Counter
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1')]
import numpy as np
from p_v31 import conformidade
def load_funcs(path,names,ns):
    for n in ast.parse(path.read_text(encoding='utf-8-sig')).body:
        if isinstance(n,ast.FunctionDef) and n.name in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'selected','exec'),ns)
    return ns
rules=load_funcs(BASE/'L3-03-babel-parcial'/'evidencia-source.py',{'identidade','grafo_validado'},{'Counter':Counter,'json':json})
meta=load_funcs(BASE/'L4-32-35-fabricas'/'meta-source.py',{'tokens'},{'re':re,'unicodedata':unicodedata})
p=BASE/'L4-16-19-specific'/'formula-source.py';s=importlib.util.spec_from_file_location('formula',p);formula=importlib.util.module_from_spec(s);s.loader.exec_module(formula)
def evaluate(task):
    stats,_=rules['grafo_validado'](task['nodes'],task['edges'])
    if any(stats[k] for k in ('nos_invalidos','ids_ambiguos','arestas_invalidas')):return {'state':'abstain_graph'}
    try:
        X=np.asarray(task['X'],float).reshape(-1,1);out=formula.evaluate(task['expression'],['x'],X);metric=formula.metrics(out,task['target'])
    except ValueError:return {'state':'abstain_formula'}
    seq=conformidade({'variantes':[task['expected_steps']],'observado':task['observed_steps']})
    terms=meta['tokens'](task['label'])
    return {'state':'review_candidate' if metric['acerto']==1 and seq['conforme'] else 'review_failure','metric':metric,'recipe_distance':seq['distancia'],'terms':terms,'activated':False,'homologated':False}
def main():
    t=time.perf_counter();task={'nodes':[{'id':'sample'},{'id':'formula'}],'edges':[{'source':'sample','target':'formula','type':'declared'}],'X':[1,2,3],'target':[3,5,7],'expression':'2*x+1','expected_steps':['read','measure','review'],'observed_steps':['read','measure','review'],'label':'Synthetic formula demo'}
    original=json.dumps(task,sort_keys=True);g=evaluate(task);wrong=evaluate(dict(task,expression='x'));bad=evaluate(dict(task,edges=[{'source':'sample','target':'missing'}]));incomplete=evaluate(dict(task,observed_steps=['read','review']))
    checks={'all_four_positive':g['state']=='review_candidate' and g['terms']==['demo','formula','synthetic'],'wrong_formula_review':wrong['state']=='review_failure','bad_graph_abstain':bad['state']=='abstain_graph','missing_step_review':incomplete['state']=='review_failure' and incomplete['recipe_distance']==1,'no_activation':not g['activated'] and not g['homologated'],'input_unchanged':json.dumps(task,sort_keys=True)==original}
    rec={'id':'L5-01','checks':checks,'pass_fixture':all(checks.values()),'good':g,'wrong':wrong,'bad':bad,'incomplete':incomplete,'latency_ms':(time.perf_counter()-t)*1000,'scope':'four actual factory pure functions same synthetic arithmetic task, own review-only adapter, not integrated into productive factories or live MRC/MRCF workflow'}
    (ROOT/'receipt-l5-01.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
