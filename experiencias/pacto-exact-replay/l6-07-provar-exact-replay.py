from pathlib import Path
import sys,json,time,math,copy,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';D=BASE/'L5-31-planner-exact-replay';H=BASE/'L1-05-heureka-candidato'
sys.path[:0]=[str(ROOT),str(D),str(H),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motriz.servico import Fabrica
from motriz import contrato as C
from planner_review import SLUGS,VERSIONS,digest
from discovery_lab import experiment
def snap(f):return digest({k:f.b.q(f'SELECT * FROM {k} ORDER BY rowid') for k in ('motores','versoes','provas','nos','arestas','diario','consumo','retorno')})
def fixture(fn):
    # Fixed grid interleaved by 5; training includes no val/test x. Reference is independent math function.
    parts={k:[] for k in ('treino','validacao','teste')}
    for i in range(48):
        x=.25+i*.071
        p='validacao' if i%5==1 else 'teste' if i%5==3 else 'treino';parts[p].append((i,x,fn(x)))
    rows=[]
    for j,p in enumerate(parts):
        for i,x,y in parts[p]:
            rows.append({'id':f'r{i}','grupo':f'g{i}','particao':p,'tempo':j*100+i+1,'x':[x],'target':y})
    return {'schema':'motriz.discovery.synthetic/1','rows':rows,'cuts':[75,175],'label':'New synthetic discovered numeric relation'}
def main():
    manifest=json.loads((ROOT/'source-manifest.json').read_text(encoding='utf8'));pins=manifest['registered_source_pins']
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    proof={}
    for sl in SLUGS:
        v=VERSIONS[sl];p=PROFILE/'motores'/sl/v;c=C.ler(str(p));assert not C.validar(c);f.registrar(sl,c,v,str(p),estado='candidata');j=f.provar(sl,v)['trabalho']
        while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
        q=f.trabalhos[j].get('resultado') or {};proof[sl]={'approved':q.get('aprovado'),'tests':len(q.get('provas',[]))}
    before=snap(f)
    # Four unseen analytic families; local step function intentionally outside proposed smooth families.
    cases=[('sine',fixture(lambda x:2.25+1.7*math.sin(x)),True),('sqrt',fixture(lambda x:-.8+2.6*math.sqrt(x)),True),('reciprocal',fixture(lambda x:1.2-3.5/x),True),('exponential',fixture(lambda x:.17+.63*math.exp(x)),True),('step',fixture(lambda x:2. if x<1.8 else -1.),False)]
    leaky=copy.deepcopy(cases[0][1]);leaky['rows'][-1]['grupo']=leaky['rows'][0]['grupo']
    rows=[];full=[]
    for i,(name,task,expected) in enumerate(cases):
        r=experiment(f,pins,task,seed=7200+i);full.append(r)
        a,b=r.get('baseline',{}),r.get('candidate',{})
        rows.append({'name':name,'expected':expected,'state':r['state'],'baseline_review':a.get('review_state'),'candidate_review':b.get('review_state'),'family':r.get('frozen',{}).get('family'),'baseline_rmse':a.get('external_rmse'),'candidate_rmse':b.get('external_rmse'),'manifest':b.get('manifest_sha256'),'same_train_proposals':bool(r.get('frozen',{}).get('training_sha256')),'seed':7200+i})
    leak=experiment(f,pins,leaky,seed=8000)
    positives=rows[:4];negative=rows[-1]
    checks={'all_prereqs_ready':all(x['approved'] for x in proof.values()),'four_positive':all(q['candidate_review']=='candidate_manifest' for q in positives),'external_rmse_small':all(max(q['candidate_rmse'].values())<1e-5 for q in positives),'abstain_step':negative['state']=='refuted_or_abstained_hypothesis' and negative['manifest'] is None,'external_gain':all(q['baseline_review']!='candidate_manifest' and max(q['candidate_rmse'].values())<.1*max(q['baseline_rmse'].values()) for q in positives),'leak_preflight':leak['state']=='abstain_preflight' and not leak['discovery_called'],'no_activation':all(not r['activated'] and not r['homologated'] for r in full+[leak]),'catalog_unchanged':snap(f)==before,'registered_candidates_inactive':all(q['versao_ativa'] is None for q in f.motores() if q['slug'] in SLUGS)}
    f.b.con.close()
    rec={'checks':checks,'gate':all(checks.values()),'cases':rows,'hypotheses':full,'leak':leak,'proofs':proof,'scope':'actual HEUREKA fallback and Fabrica formula discovery, training-only frozen proposals, external synthetic holdout, L5-31 real review and L5-01 native component. No program generation or full L6/L7 approval.'}
    (ROOT/'receipt-l6-07-discovery.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print(json.dumps({'checks':checks,'gate':rec['gate'],'cases':rows,'leak':leak,'proofs':proof}))
if __name__=='__main__':main()
