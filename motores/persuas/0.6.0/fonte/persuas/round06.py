"""Local fixed-horizon experiments, explicit causal example and online replay."""
import json, math, random, statistics, hashlib
from . import core, experiments


def ab_report(doc):
    # Normalized subset: GrowthBook experiment/variation IDs and allocation weights;
    # aggregate metrics are PERSUAS-specific, not a raw REST response.
    if doc.get('schema_version') != 'persuas.growthbook.aggregate.v1' or doc.get('origin') not in ('real','synthetic'):
        raise ValueError('Contrato desconhecido')
    v=doc['variations']; weights=doc['weights']; metrics=doc['metrics']
    if len(v)!=2 or len(set(v))!=2 or any(not isinstance(x,str) or not x for x in v) or len(weights)!=2 or not all(0<x<1 for x in weights) or not math.isclose(sum(weights),1) or not doc.get('experimentId'):
        raise ValueError('Duas variantes e pesos válidos exigidos')
    n=doc['units']; primary=doc['primary']; margins=doc['guardrails']
    if len(n)!=2 or any(type(x)!=int or not 0<x<=10**9 for x in n) or primary not in metrics or not margins or primary in margins or set(metrics)!=set(margins)|{primary}:
        raise ValueError('Unidades, métrica primária e guardrails exigidos')
    if any(not isinstance(m,(int,float)) or not 0<=m<1 for m in margins.values()):raise ValueError('Margem inválida')
    for k in metrics.values():
        if len(k)!=2 or any(type(x)!=int or not 0<=x<=nn for x,nn in zip(k,n)):raise ValueError('Contagem inválida')
    alpha=.05/len(metrics); out={}; rng=random.Random(606); attested=doc.get('attested') is True and doc.get('fixed_horizon_complete') is True
    for name,k in metrics.items():
        try: r=experiments.exact_ab(n[0],k[0],n[1],k[1],weights[0],attested,alpha)
        except (ImportError,ValueError) as e:
            # Missing SciPy only; malformed inputs are not silently converted.
            if 'Instale scipy' not in str(e) and not isinstance(e,ImportError):raise
            r=core.ab(n[0],k[0],n[1],k[1],weights[0],attested);r['difference_ci']=None;r['p_value']=None;r['method']='SRM aproximado; decisão frequentista indisponível'
        valid=attested and r['srm_p']>=.01 and min(n)>=100
        draws=sorted(rng.betavariate(k[1]+1,n[1]-k[1]+1)-rng.betavariate(k[0]+1,n[0]-k[0]+1) for _ in range(12000)) if valid else []
        threshold=0 if name==primary else -margins[name]
        prob=sum(x>threshold for x in draws)/len(draws) if draws else None
        ci=r.get('difference_ci');passed=bool(valid and ci and ci[0]>threshold and prob is not None and prob>=.95)
        out[name]={'difference':k[1]/n[1]-k[0]/n[0],'p_value':r.get('p_value') if valid else None,'adjusted_ci':ci if valid else None,'posterior_probability_above_threshold':prob,'posterior_ci95':[draws[300],draws[11699]] if draws else None,'threshold':threshold,'passed':passed,'srm_p':r['srm_p'],'method':r.get('method')}
    return {'experimentId':doc['experimentId'],'metrics':out,'decision':'candidate_review' if all(x['passed'] for x in out.values()) else 'hold','alpha_per_metric':alpha,'evidence':'E0' if doc.get('origin')!='real' else 'E1: desenho declarado, não auditado','warning':'Beta(1,1), 12000 amostras por métrica; ICs Bonferroni, horizonte fixo, guardrails binários quanto maior melhor, sem implantação automática.'}


def ab_example():
    return {'schema_version':'persuas.growthbook.aggregate.v1','experimentId':'demo-606','variations':['A','B'],'weights':[.5,.5],'units':[4000,4000],'metrics':{'purchase':[400,520],'satisfaction':[3600,3620]},'primary':'purchase','guardrails':{'satisfaction':.025},'attested':True,'fixed_horizon_complete':True,'origin':'synthetic'}


def causal_rows(seed=606,n=1600):
    rng=random.Random(seed);rows=[]
    for _ in range(n):
        c=int(rng.random()<.5);t=int(rng.random()<(.7 if c else .3));y=20+12*c+5*t+rng.gauss(0,3)
        rows.append((c,t,y))
    return rows


def _standardized(rows):
    out=0;N=len(rows)
    for c in (0,1):
        a=[y for z,t,y in rows if z==c and t==0];b=[y for z,t,y in rows if z==c and t==1]
        if min(len(a),len(b))<10:raise ValueError('Sem suporte/positividade suficiente')
        out+=(len(a)+len(b))/N*(statistics.mean(b)-statistics.mean(a))
    return out


def causal_example(engine='auto'):
    if engine not in ('auto','fallback','dowhy'):raise ValueError('Motor inválido')
    rows=causal_rows();rng=random.Random(607);effect=_standardized(rows); placebo=[]
    for _ in range(60):
        # Shuffle within confounder strata, preserving allocation and outcome.
        shuffled=[]
        for c in (0,1):
            group=[(t,y) for z,t,y in rows if z==c];ts=[t for t,y in group];rng.shuffle(ts);shuffled.extend((c,t,y) for t,(_,y) in zip(ts,group))
        placebo.append(_standardized(shuffled))
    report={'engine':'local_stratification','graph':'digraph { C -> T; C -> Y; T -> Y; }','adjustment':['C'],'estimand':'ATE under declared DAG','n':len(rows),'true_synthetic_effect':5.,'estimate':effect,'naive':statistics.mean(y for c,t,y in rows if t)-statistics.mean(y for c,t,y in rows if not t),'placebo_mean':statistics.mean(placebo),'placebo_abs_max':max(map(abs,placebo)),'evidence':'E0 synthetic','warning':'DAG fixo de exemplo, não descoberta causal nem prova de ausência de confundidores.'}
    if engine!='fallback':
        try: from dowhy import CausalModel
        except ImportError as e:
            if engine=='dowhy':raise
            report['optional_unavailable']=str(e)
        else:
            import pandas as pd
            model=CausalModel(data=pd.DataFrame(rows,columns=['C','T','Y']),treatment='T',outcome='Y',graph=report['graph'])
            estimand=model.identify_effect(proceed_when_unidentifiable=False)
            estimate=model.estimate_effect(estimand,method_name='backdoor.linear_regression')
            refute=model.refute_estimate(estimand,estimate,method_name='placebo_treatment_refuter',num_simulations=20,random_seed=607)
            report.update(engine='DoWhy',estimate=float(estimate.value),dowhy_placebo=float(refute.new_effect),identification=str(estimand))
    return report


class LocalMean:
    def __init__(self):self.n=0;self.mean=0.
    def get(self):return self.mean
    def update(self,y):self.n+=1;self.mean+=(y-self.mean)/self.n


def online_replay(db,engine='auto'):
    """Deterministic test-then-train per stream; persisted predictions, no pickle.
    Caller owns transaction. Full replay also handles late arrivals safely.
    """
    if engine not in ('auto','local','river'):raise ValueError('Motor inválido')
    factory=LocalMean;used='local_mean'
    if engine!='local':
        try:from river.stats import Mean
        except ImportError:
            if engine=='river':raise
        else:factory=Mean;used='river.stats.Mean'
    db.execute('CREATE TABLE IF NOT EXISTS online_events(day TEXT,campaign TEXT,channel TEXT,variant TEXT,actual REAL,prediction REAL,absolute_error REAL,engine TEXT,PRIMARY KEY(day,campaign,channel,variant))')
    db.execute('DELETE FROM online_events');models={};seen=set();total=0;errors=0.;count=0;skipped=0
    rows=db.execute('SELECT day,campaign,channel,variant,clicks,conversions FROM facts ORDER BY day,campaign,channel,variant')
    for day,campaign,channel,variant,clicks,conversions in rows:
        if not clicks:skipped+=1;continue
        key=(campaign,channel,variant);actual=conversions/clicks
        if key not in models:models[key]=factory()
        model=models[key];pred=float(model.get()) if key in seen else None
        error=abs(actual-pred) if pred is not None else None
        if error is not None:errors+=error;count+=1
        db.execute('INSERT INTO online_events VALUES(?,?,?,?,?,?,?,?)',(day,*key,actual,pred,error,used));model.update(actual);seen.add(key);total+=1
    return {'engine':used,'trained':total,'scored':count,'cold_start':len(seen),'skipped_zero_clicks':skipped,'progressive_mae':errors/count if count else None,'streams':len(seen),'warning':'CVR por linha, média não ponderada, previsão antes do treino; sem promoção automática.'}


def online_status(db):
    with db:return online_replay(db)


def growthbook_sdk_config(config, units, metrics, primary, guardrails, *, attested=False, complete=False, origin='synthetic'):
    """Map explicit SDK experiment definition (key, variations, weights) to local analysis.
    Assignment/bucketing, identity deduplication and metric queries remain upstream.
    """
    if not isinstance(config,dict) or not isinstance(config.get('key'),str) or not config['key'].strip():raise ValueError('SDK experiment key inválida')
    variations=config.get('variations');weights=config.get('weights')
    if not isinstance(variations,list) or len(variations)!=2 or not isinstance(weights,list):raise ValueError('Exige duas variantes e pesos explícitos')
    return {'schema_version':'persuas.growthbook.aggregate.v1','experimentId':config['key'],'variations':['0','1'],'weights':weights,'units':units,'metrics':metrics,'primary':primary,'guardrails':guardrails,'attested':attested,'fixed_horizon_complete':complete,'origin':origin}


def compare_creatives(db, campaign, channel, a, b, start, end, path_a, path_b):
    from . import creative
    if a==b:raise ValueError('Variantes distintas obrigatórias')
    aa=creative.link(db,campaign,channel,a,start,end,path_a);bb=creative.link(db,campaign,channel,b,start,end,path_b)
    if aa['origin']!=bb['origin']:raise ValueError('Origens diferentes')
    if aa['attributes']['sha256']==bb['attributes']['sha256']:raise ValueError('Arquivos idênticos')
    delta={k:(bb['observed'][k]-aa['observed'][k] if aa['observed'][k] is not None and bb['observed'][k] is not None else None) for k in ('ctr','cvr','roas','revenue')}
    return {'a':aa,'b':bb,'observed_delta_b_minus_a':delta,'evidence':'E0' if aa['origin']==['synthetic'] else 'E2 descriptive','warning':'Comparação observacional alinhada por período, canal e campanha; não atribui o efeito ao criativo.'}


def graph_audit(graph):
    nodes=[x['id'] for x in graph['nodes']]; ids=set(nodes)
    links=[(e['source'],e['target'],e['relation']) for e in graph['edges']]
    dangling=sum(a not in ids or b not in ids for a,b,_ in links)
    return {'nodes':len(nodes),'edges':len(links),'duplicate_nodes':len(nodes)-len(ids),'duplicate_edges':len(links)-len(set(links)),'dangling_edges':dangling,'valid':len(ids)==len(nodes) and len(links)==len(set(links)) and not dangling}
