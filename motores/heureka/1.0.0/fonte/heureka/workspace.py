"""Bancadas locais e trilha de evidências; sem executar código fornecido pelo usuário."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime,timezone

import numpy as np
from .engines import execute, vector
from .experiments import investigate
from .adapters import availability
from .native_runtime import bundled_info
from .core import compare
from . import methods, exchange, frontier

# IDs preserve order from original V0.2; only these operations are wired.
SUPPORTED=set(range(24))
NAMES=['Central de Investigações','Observatório','Importação de Dados','Hipóteses','Matemática','Causalidade','Temporal','Experimentos','Física','Contrafactuais','Estatística','Refutação','Reprodução','Anomalias','Generalização','Vida Artificial','Inteligência','Biblioteca Científica','Biblioteca de Falhas','Grafo de Conhecimento','Integrações','Metacognição','Modo Aula','Relatórios']


def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class Workspace:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS investigation (id TEXT PRIMARY KEY, created TEXT, bench INTEGER, payload TEXT NOT NULL)')
    def list(self,limit=50):
        with closing(sqlite3.connect(self.path)) as db, db:
            return [{'id':i,'created':c,'bench':b,'payload':json.loads(p)} for i,c,b,p in db.execute('SELECT id,created,bench,payload FROM investigation ORDER BY rowid DESC LIMIT ?', (min(500,max(1,int(limit))),))]
    def get(self,key):
        with closing(sqlite3.connect(self.path)) as db, db:
            row=db.execute('SELECT payload FROM investigation WHERE id=?',(key,)).fetchone()
        if row is None: raise ValueError('Evidência não encontrada')
        return json.loads(row[0])
    def save(self,bench,payload):
        raw=canonical(payload);key=digest(payload)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT OR IGNORE INTO investigation VALUES (?,?,?,?)',(key,datetime.now(timezone.utc).isoformat(),bench,raw))
        return key
    def inventory(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            return [{'id':i,'created':c,'bench':b,'status':json.loads(p)['status']} for i,c,b,p in db.execute('SELECT id,created,bench,payload FROM investigation ORDER BY rowid DESC LIMIT 500')]
    def run(self,bench,data,mode='fallback',note=''):
        if type(bench) is not int or bench not in SUPPORTED:raise ValueError('Bancada ainda não conectada ao backend')
        if not isinstance(data,dict) or mode not in ('fallback','native','auto') or not isinstance(note,str) or len(note)>5000:raise ValueError('Contrato inválido')
        try:
            result=self.compute(bench,data,mode)
            payload={'schema':1,'bench':bench,'dataset_sha256':digest(data),'data':data,'mode':mode,'note':note,'status':'executado','result':result}
            key=self.save(bench,payload)
            return {'id':key,**payload}
        except (ValueError,RuntimeError,KeyError,TypeError) as e:
            payload={'schema':1,'bench':bench,'dataset_sha256':digest(data),'data':data,'mode':mode,'note':note,'status':'falha','result':{'error':str(e)[:1000]}}
            key=self.save(bench,payload)
            return {'id':key,**payload}
    def audit(self):
        checked=0;failures=[]
        with closing(sqlite3.connect(self.path)) as db:
            for key,bench,raw in db.execute('SELECT id,bench,payload FROM investigation ORDER BY rowid'):
                checked+=1
                try:
                    p=json.loads(raw)
                    if digest(p)!=key or p['bench']!=bench or digest(p['data'])!=p['dataset_sha256']:failures.append(key)
                except (ValueError,KeyError,TypeError):failures.append(key)
        return {'checked':checked,'integrity_ok':not failures,'invalid_ids':failures[:100],'invalid_count':len(failures),
                'limitation':'Verificação local de integridade, não assinatura, autoria ou auditoria científica independente.'}

    def batch(self,data):
        tasks=data['tasks'];budget=data.get('budget',5)
        allowed={1,2,3,4,7,8,10,11,13,14,16,22}
        allowed_ops={None,'questions','curiosity','optimize','uncertainty','counterexamples','cumulative'}
        if data.get('confirm_execution') is not True:raise ValueError('Confirme execução da fila offline')
        if type(budget) is not int or not 1<=budget<=8 or not isinstance(tasks,list) or not 1<=len(tasks)<=budget:raise ValueError('Orçamento de 1–8 tarefas')
        for task in tasks:
            if not isinstance(task,dict) or type(task.get('bench')) is not int or task['bench'] not in allowed or not isinstance(task.get('data'),dict) or task['data'].get('operation') not in allowed_ops:
                raise ValueError('Fila aceita apenas operações offline permitidas; sem recursão ou rede')
            if len(canonical(task['data']).encode())>1_000_000:raise ValueError('Tarefa excede orçamento de dados')
        results=[]
        for task in tasks:
            r=self.run(task['bench'],task['data'],'fallback','Execução de fila pré-autorizada')
            results.append({'id':r['id'],'bench':r['bench'],'status':r['status']})
            if r['status']!='executado':break
        return {'jobs':results,'planned':len(tasks),'completed':sum(r['status']=='executado' for r in results),
                'stopped_on_failure':any(r['status']!='executado' for r in results),'limitation':'Fila sequencial finita de métodos offline; não agente de descoberta irrestrita.'}
    def compute(self,b,d,mode):
        operation=d.get('operation')
        if b==20 and operation=='import_exchange':return exchange.verify(d['package'])
        if b==20 and operation=='export_exchange':
            evidence=self.get(d['id'])
            if digest(evidence)!=d['id']:raise ValueError('Integridade de evidência local não confere')
            return {'package':exchange.make('HEUREKA','evidence',{'id':d['id'],'evidence':evidence}),
                    'limitation':'Pacote local para intercâmbio; nenhuma publicação ou transmissão automática.'}
        if b==17 and operation=='novelty_from_evidence':
            previous=self.get(d['id'])
            if previous['status']!='executado' or previous['bench']!=17 or previous['data'].get('operation')!='literature':
                raise ValueError('Informe uma consulta bibliográfica anterior bem-sucedida')
            return {**frontier.novelty({'claim':d['claim'],'references':previous['result']['references']}),'source_evidence':d['id']}
        if b==19 and operation=='memory_search':
            query=frontier._text(d['query'],300);terms=frontier._tokens(query);matches=[]
            if not terms:raise ValueError('Consulta sem termos úteis')
            for record in self.list(500):
                payload=record['payload'];tokens=frontier._tokens(NAMES[record['bench']]+' '+payload.get('note','')+' '+canonical(payload.get('result',{}))[:12000])
                score=len(terms&tokens)/len(terms)
                if score:matches.append({'id':record['id'],'bench':record['bench'],'score':score,'matched_terms':sorted(terms&tokens),'note':payload.get('note','')[:300]})
            return {'matches':sorted(matches,key=lambda x:(-x['score'],x['id']))[:25],'limitation':'Busca lexical nas 500 evidências locais mais recentes; sem embeddings ou comprovação de relevância científica.'}
        if b==21 and operation=='method_review':
            key=d['id'];p=self.get(key);result=p['result']
            checks={'integrity':digest(p)==key and digest(p['data'])==p['dataset_sha256'],'executed':p['status']=='executado',
                    'limitation_declared':bool(result.get('limitation')),'holdout_reported':any(k in result for k in ('test_n','test_rmse','rmse_test','n_holdout','test_predictions')),
                    'causal_assumptions_explicit':p['data'].get('assume_dag') is True if p['bench'] in {5,9} else None}
            return {'reviewed_id':key,'checks':checks,'external_validation':False,'limitation':'Checklist metodológico automático; não parecer de especialista nem integração certificada com outro programa.'}
        if b==21 and operation=='audit_integrity':
            return self.audit()
        if b==0 and operation=='batch':
            return self.batch(d)
        if operation is not None:
            ops={(3,'questions'):methods.questions,(7,'optimize'):methods.optimize,
                 (10,'uncertainty'):methods.uncertainty,(11,'counterexamples'):methods.counterexamples,
                 (3,'curiosity'):frontier.curiosity,(6,'temporal'):frontier.temporal,
                 (9,'counterfactual'):frontier.counterfactual,(16,'cumulative'):frontier.cumulative,
                 (17,'literature'):frontier.literature,(17,'novelty'):frontier.novelty}
            if (b,operation) not in ops:raise ValueError('Operação científica não disponível nesta bancada')
            return ops[b,operation](d)
        if b==0:
            entries=self.inventory()
            return {'total_registrado':len(entries),'recentes':entries[:10]}
        if b==4:return execute('symbolic',d,mode,timeout=900 if mode!='fallback' else 120)
        if b==5:return execute('causal',d,mode,timeout=120)
        if b==6:return execute('dynamics',d,mode,timeout=120)
        if b==7:
            # Full factorial, randomized given seed. No experimental outcome fabricated.
            replicas=d.get('replicates',3);seed=d.get('seed',42)
            if type(replicas) is not int or not 1<=replicas<=100 or type(seed) is not int or not 0<=seed<2**32:raise ValueError('Réplicas/seed inválidos')
            design=[{'A':a,'B':c,'replica':r+1} for r in range(replicas) for a in [-1,1] for c in [-1,1]]
            rng=np.random.default_rng(seed);rng.shuffle(design)
            return {'design':design,'seed':seed,'n':len(design),'limitation':'Plano fatorial, não experimento realizado.'}
        if b==8:
            times=vector(d['x'],'tempo',1)
            if np.any(times<0):raise ValueError('Tempo não negativo')
            return {'time':times.tolist(),'distance':(4.905*times**2).tolist(),'g':9.81,'limitation':'Queda livre ideal, sem arrasto, simulação teórica.'}
        if b==9:
            r=execute('causal',d,mode,timeout=120)
            r.update(scenario_delta=float(r['effect']),limitation='Contraste de +1 unidade de tratamento no modelo linear assumido; não contrafactual individual nem prova causal.')
            return r
        if b==12:
            previous=self.get(d['id'])
            if previous['status']!='executado' or previous['bench'] not in {1,2,3,4,5,6,7,8,9,10,11,13,14,15,16,22} or previous['mode']!='fallback':
                raise ValueError('Reprodução automatizada limitada a execuções offline determinísticas elegíveis')
            rerun=self.compute(previous['bench'],previous['data'],'fallback')
            a=dict(previous['result']);c=dict(rerun)
            a.pop('elapsed_seconds',None);c.pop('elapsed_seconds',None)
            return {'source_id':d['id'],'same_result':digest(a)==digest(c),'source_sha256':digest(a),'reproduction_sha256':digest(c),'limitation':'Reprodução interna, não independente.'}
        if b==15:
            # Wright–Fisher haploid selection + stochastic sampling; restricted teaching model.
            population=d.get('population',200);generations=d.get('generations',50);replicates=d.get('replicates',8);seed=d.get('seed',42)
            initial=float(d.get('initial_frequency',.2));selection=float(d.get('selection',.1))
            if any(type(v) is not int for v in (population,generations,replicates,seed)) or not (2<=population<=100000 and 1<=generations<=1000 and 1<=replicates<=100 and 0<=seed<2**32 and 0<=initial<=1 and -.9<=selection<=5):
                raise ValueError('Parâmetros de população fora dos limites')
            rng=np.random.default_rng(seed);p=np.full(replicates,initial);trace=[p.tolist()]
            for _ in range(generations):
                selected=p*(1+selection)/(1+p*selection)
                p=rng.binomial(population,np.clip(selected,0,1))/population;trace.append(p.tolist())
            return {'mean_frequency':np.asarray(trace).mean(axis=1).tolist(),'final_frequency':p.tolist(),'seed':seed,'model':'Wright-Fisher haploide','limitation':'Simulação populacional simplificada, não organismo real.'}
        if b==17:return {'references':[{'name':'PySR','url':'https://pysr.ai/'},{'name':'PySINDy','url':'https://pysindy.readthedocs.io/'},{'name':'DoWhy','url':'https://www.pywhy.org/dowhy/'},{'name':'NIST','url':'https://www.nist.gov/'}],'limitation':'Catálogo estático, não busca automática de literatura.'}
        if b==18:return {'failures':[e for e in self.inventory() if e['status']=='falha']}
        if b==19:
            recent=self.list(20);nodes=[];edges=[]
            for e in recent:
                ds=e['payload']['dataset_sha256'];nodes.extend([{'id':ds,'type':'dataset'},{'id':e['id'],'type':'evidência'}]);edges.append({'from':ds,'to':e['id'],'type':'executado_com'})
            return {'nodes':list({n['id']:n for n in nodes}.values()),'edges':edges,'limitation':'Grafo de proveniência, não grafo causal descoberto.'}
        if b==20:return {'installed':availability(),'private_runtime':bundled_info(),'limitation':'Presença de módulo não comprova execução; contratos com outros programas pendentes.'}
        if b==21:
            rows=self.inventory()
            return {'checks':{'registros':len(rows),'falhas':sum(e['status']=='falha' for e in rows),'validacao_externa':False,'reproducao_independente':False},'limitation':'Auditoria automática mínima; não certifica método.'}
        if b==23:return {'records':self.inventory(),'schema':1,'limitation':'Índice exportável; evidências completas obtidas por ID.'}
        x,y=vector(d['x'],'x',12),vector(d['y'],'y',12)
        if len(x)!=len(y):raise ValueError('Vetores pareados')
        if b==2:return {'valid':True,'n':len(x),'sha256':digest(d),'columns':['x','y'],'preview':np.column_stack([x[:6],y[:6]]).tolist()}
        if b==1:return {'n':len(x),'min_x':float(x.min()),'max_x':float(x.max()),'min_y':float(y.min()),'max_y':float(y.max()),'mean_y':float(y.mean())}
        if b==10:
            corr=float(np.corrcoef(x,y)[0,1]) if x.std()>0 and y.std()>0 else None
            return {'n':len(x),'mean':float(y.mean()),'std_sample':float(y.std(ddof=1)),'median':float(np.median(y)),'correlation':corr,'limitation':'Estatística descritiva, não causal.'}
        if b==16:
            n=len(x)*3//4
            from .fallbacks import polynomial
            poly=polynomial(x[:n],y[:n])
            r=investigate(x,y)
            preds=dict(r['candidates']);preds['quadrático']=np.polynomial.polynomial.polyval(x[n:],poly['coefficients']).tolist()
            return {'metrics':compare(y[n:],preds),'split':r['protocol'],'limitation':'Benchmark de três modelos de regressão; não inteligência geral.'}
        if b==13:
            med=float(np.median(y));mad=float(np.median(np.abs(y-med)))
            score=.67448975*np.abs(y-med)/mad if mad>0 else np.zeros(len(y))
            return {'indices':np.flatnonzero(score>3.5).tolist(),'mad':mad,'median':med,'threshold':3.5,'limitation':'MAD zero: nenhum escore interpretável.' if mad==0 else 'Sinalização, não remoção de observações.'}
        r=investigate(x,y)
        if b==3:return {'candidates':r['candidates'],'metrics':r['result'],'coefficients':r['coefficients'],'limitation':'Hipóteses constante e linear definidas previamente.'}
        if b==11:
            errors=np.asarray(r['observed'])-np.asarray(r['candidates']['linear'])
            return {'refutation':r['refutation'],'residuals':errors.tolist(),'test_n':len(errors)}
        if b==14:
            n=r['protocol']['train_n'];c=r['coefficients']
            train=x[:n]*c['slope']+c['intercept']
            return {'train_rmse':float(np.sqrt(np.mean((y[:n]-train)**2))),'test_rmse':r['result']['rmse']['linear'],'split':r['protocol']}
        if b==22:return {'exercise':'Recupere os coeficientes e confronte a constante de referência','experiment':r,'limitation':'Exercício, não validação externa.'}
        raise ValueError('Operação não implementada')
