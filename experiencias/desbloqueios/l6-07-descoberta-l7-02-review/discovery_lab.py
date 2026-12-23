"""L6-07 synthetic discovery API: train-only proposals, independent external review.
No generated program; only whitelisted arithmetic AST formulas, existing engines, no activation.
"""
import json,hashlib,math
import numpy as np
from formula_discover import discover,evaluate
from heureka.engines import execute
from planner_review import review,catalog_ready,call,VERSIONS,EDGES,digest
def reject(reason):
    return {'state':'abstain_preflight','reason':reason,'discovery_called':False,'candidate_manifest':None,'activated':False,'homologated':False}
def experiment(f,pins,task,seed=2027):
    if not isinstance(task,dict) or task.get('schema')!='motriz.discovery.synthetic/1' or set(task)!={'schema','rows','cuts','label'} or type(seed) is not int:return reject('restricted synthetic schema')
    try:
        paths=catalog_ready(f,pins,VERSIONS)
        rows=task['rows']
        if not isinstance(rows,list) or not 24<=len(rows)<=192:raise ValueError('sample budget')
        train=[];ext={'validacao':[],'teste':[]};aud=[]
        for r in rows:
            if not isinstance(r,dict) or set(r)!={'id','grupo','tempo','particao','x','target'} or r['particao'] not in ('treino','validacao','teste'):raise ValueError('row fields')
            x=r['x'];y=r['target']
            if not isinstance(x,list) or len(x)!=1 or any(type(z) not in (float,int) or not math.isfinite(z) or abs(z)>10000 for z in x+[y]):raise ValueError('finite bounded numeric')
            a=float(x[0]) if x[0]!=0 else 0.
            fp=hashlib.sha256(json.dumps([a],separators=(',',':'),allow_nan=False).encode()).hexdigest()
            aud.append({k:r[k] for k in ('id','grupo','tempo','particao')}|{'fingerprint':fp})
            (train if r['particao']=='treino' else ext[r['particao']]).append((a,float(y)))
        if len({a for a,b in train})<16 or any(len({a for a,b in q})<4 for q in ext.values()):return reject('insufficient distinct training or holdout')
        split=call(paths['diafragma'],{'modo':'auditar','registros':aud,'cortes':task['cuts']},{'minimo':4})
        if not split['resultado']['auditoria']['aprovado']:return reject('DIAFRAGMA split failed')
        # No external validation/test rows passed to either proposal engine.
        tx=np.asarray([x for x,y in train],float);ty=np.asarray([y for x,y in train],float)
        train_digest=digest(train)
        h=execute('symbolic',{'x':tx.tolist(),'y':ty.tolist()},mode='fallback')
        a,b,c=h['coefficients']
        if h.get('engine')!='numpy-polynomial' or not all(math.isfinite(v) for v in (a,b,c)):return reject('baseline proposal unavailable')
        reference=f'({a:.17g})+({b:.17g})*x+({c:.17g})*x*x'
        d=discover(tx.reshape(-1,1),ty,['x'],seed=seed,quick=False,advanced=False)
        candidate=d['expressao']
        frozen={'training_sha256':train_digest,'baseline_expression':reference,'candidate_expression':candidate,'family':d['familia'],'internal_state':d['estado'],'seed':seed}
        frozen_sha=digest(frozen)
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RuntimeError):return reject('proposal or inputs invalid')
    def transfer(expr):
        r={'schema':'motriz.review.synthetic/1','nodes':[{'id':q} for q in ('input','formula','review')],'edges':[{'source':'input','target':'formula','type':'declared'},{'source':'formula','target':'review','type':'declared'}],'names':['x'],'rows':rows,'cuts':task['cuts'],'expression':expr,'expected_steps':['read','formula','review'],'observed_steps':['read','formula','review'],'label':task['label']}
        request={'descricao':'entrada estatistica','fluxograma':{'nos':[{'id':'read','rotulo':'entrada'},{'id':'stats','rotulo':'estatistica'}],'arestas':[['read','stats']]},'versions':dict(VERSIONS),'requires_edges':EDGES,'task':r}
        # Real L5-31 review then real L5-01 within guard; numeric expression not executed as code.
        adjudication=review(f,pins,request)
        rmse={}
        for part,data in ext.items():
            x=np.array([a for a,b in data],float);y=np.array([b for a,b in data],float)
            try:
                p=evaluate(expr,['x'],x.reshape(-1,1));err=float(np.sqrt(np.mean((p-y)**2)));rmse[part]=err if math.isfinite(err) else None
            except (ValueError,TypeError,OverflowError):rmse[part]=None
        return {'review_state':adjudication['state'],'completed':adjudication['completed'],'manifest_sha256':adjudication.get('manifest_sha256'),'manifest':adjudication.get('manifest'),'external_rmse':rmse}
    # External adjudication happens only after both proposals are frozen. No re-selection or tuning on holdout.
    ra=transfer(reference);rb=transfer(candidate)
    ok=rb['review_state']=='candidate_manifest'
    return {'state':'reviewed_hypothesis' if ok else 'refuted_or_abstained_hypothesis','discovery_called':True,'frozen':frozen,'frozen_sha256':frozen_sha,'baseline':ra,'candidate':rb,'candidate_manifest':rb.get('manifest'),'activated':False,'homologated':False,'scope':'synthetic external references, not proof outside supplied domain or program generation'}
