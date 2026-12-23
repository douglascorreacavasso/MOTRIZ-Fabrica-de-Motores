from pathlib import Path
import ast,sys,json,hashlib,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'deps-numpy-audit'))
import numpy as np
SRC=ROOT/'criticos-source.py';source=SRC.read_text(encoding='utf-8-sig');tree=ast.parse(source)
names={'_eventos','c_tempo_trocas','c_cortes','c_duracao','c_movimento_total'}
ns={'np':np}
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in names:exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_critic','exec'),ns)
assert names<=set(ns)
def time_f1(target,actual,tol=.35):
    if not all(math.isfinite(x) for x in target+actual) or sorted(set(target))!=target or sorted(set(actual))!=actual:raise ValueError('distinct sorted time required')
    if not target:return 1.0 if not actual else 0.0
    if not actual:return 0.0
    i=j=matched=0
    while i<len(target) and j<len(actual):
        if actual[j]<target[i]-tol:j+=1
        elif actual[j]>target[i]+tol:i+=1
        else:matched+=1;i+=1;j+=1
    return 2*matched/(len(target)+len(actual))
def advise(s,a,ctx):
    scores={name:float(ns[name](s,a,ctx)[0]) for name in ('c_cortes','c_duracao','c_movimento_total')}
    if np.max(np.abs(s['dif']))<.1 and np.max(np.abs(a['dif']))<.1:scores['c_movimento_total']=1.0
    scores['c_tempo_trocas']=time_f1(ctx['trocas_alvo_s'],ctx['trocas_saida_s'])
    # threshold proposed, not calibrated against real video.
    return {'scores':scores,'refazer':any(x<.8 for x in scores.values())}
def main():
    a={'dif':np.array([0.,2.,40.,0.,3.]),'fps':4.,'dur':1.25};bad={'dif':np.zeros(5),'fps':4.,'dur':3.}
    checked=advise(a,a,{'trocas_alvo_s':[.5],'trocas_saida_s':[.5]})
    wrong=advise(bad,a,{'trocas_alvo_s':[.5],'trocas_saida_s':[]})
    duplicate_ctx={'trocas_alvo_s':[.5],'trocas_saida_s':[.4,.6]}
    score_before=float(ns['c_tempo_trocas'](a,a,duplicate_ctx)[0]);score_after=time_f1([.5],[.4,.6])
    static={'dif':np.zeros(5),'fps':4.,'dur':1.25}
    static_before=float(ns['c_movimento_total'](static,static,{})[0]);static_after=advise(static,static,{'trocas_alvo_s':[],'trocas_saida_s':[]})
    checks={'same_no_rework':not checked['refazer'],'wrong_rework':wrong['refazer'],'duplicate_counterexample':score_before==1 and abs(score_after-2/3)<1e-10,'static_counterexample':static_before==0 and not static_after['refazer'],'distinct_events':time_f1([.5,1.5],[.5,1.5])==1,'false_positive_event':time_f1([],[.5])==0}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'source_sha':hashlib.sha256(SRC.read_bytes()).hexdigest(),'native_score_duplicate':score_before,'candidate_score_duplicate':score_after,'native_static':static_before,'same':checked,'different':wrong,'native_guard':'not replayed through MOTRIZ native guard (source AST subset direct)','scope':'actual four VID&A critics + proposed score corrections on synthetic metrics only; no video synthesis or autonomous action, threshold not calibrated'}
    (ROOT/'receipt-l2-17.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()

