"""Bounded V1 research methods. Results distinguish proposals from evidence."""
import json,re,unicodedata
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import numpy as np
from .engines import vector,prepare,rmse
from .methods import questions
from .validation import rolling_forecast

def _text(s,limit=500):
    if not isinstance(s,str) or not s.strip() or len(s)>limit:raise ValueError('Texto ausente ou excede limite')
    return s.strip()

def _tokens(s):
    s=unicodedata.normalize('NFKD',s.casefold())
    return set(re.findall(r'[^\W\d_]{3,}',s,flags=re.UNICODE))-{'the','and','for','with','from','uma','para','com','das','dos','que','and','sobre'}

def literature(data,fetch=None):
    """Only the expressly supplied query is sent to the fixed Crossref endpoint."""
    query=_text(data['query'],300);limit=data.get('limit',10)
    if type(limit) is not int or not 1<=limit<=20:raise ValueError('Limite de 1–20 registros')
    if data.get('allow_network') is not True:raise ValueError('Autorize explicitamente a consulta externa à Crossref')
    url='https://api.crossref.org/works?'+urlencode({'query.bibliographic':query,'rows':limit,'select':'DOI,title,published,URL'})
    if fetch is None:
        def fetch(address):
            with urlopen(Request(address,headers={'User-Agent':'HEUREKA/1.0 research metadata','Accept':'application/json'}),timeout=12) as f:
                if f.geturl().split('/')[2]!='api.crossref.org':raise ValueError('Redirecionamento não autorizado')
                raw=f.read(2_000_001)
                if len(raw)>2_000_000:raise ValueError('Resposta excede limite')
                return json.loads(raw)
    try:doc=fetch(url)
    except OSError as e:raise RuntimeError('Crossref indisponível: '+str(e)[:300]) from e
    out=[];seen=set()
    for p in doc['message']['items'][:limit]:
        doi=str(p.get('DOI','')).strip().lower()
        titles=p.get('title',[])
        if not re.fullmatch(r'10\.\d{4,9}/\S{1,300}',doi) or doi in seen or not titles or not isinstance(titles[0],str):continue
        seen.add(doi);parts=p.get('published',{}).get('date-parts',[])
        out.append({'doi':doi,'title':titles[0][:500],'year':parts[0][0] if parts and parts[0] else None,'url':'https://doi.org/'+doi})
    return {'query':query,'source':'Crossref REST metadata','references':out,'limitation':'Metadados retornados pelo serviço; não leitura de artigo completo nem revisão sistemática.'}

def novelty(data):
    """Lexical overlap within an explicit finite corpus; cannot establish novelty."""
    claim=_text(data['claim'],1000);refs=data['references']
    if not isinstance(refs,list) or not 1<=len(refs)<=100:raise ValueError('Informe 1–100 referências reais ou corpus de teste explicitamente identificado')
    a=_tokens(claim)
    if not a:raise ValueError('Hipótese sem termos comparáveis')
    overlaps=[]
    for r in refs:
        title=_text(r['title']);b=_tokens(title);doi=_text(r.get('doi') or r.get('id'),400)
        overlaps.append({'id':doi,'title':title,'jaccard':len(a&b)/len(a|b),'matched_terms':sorted(a&b)})
    overlaps.sort(key=lambda r:(-r['jaccard'],r['id']))
    return {'corpus_size':len(refs),'matches':overlaps[:20],'state':'novidade_nao_estabelecida','limitation':'Triagem lexical no corpus fornecido; ausência de coincidência não prova novidade.'}

def curiosity(data):
    q=questions(data);budget=data.get('budget',3)
    if type(budget) is not int or not 1<=budget<=4:raise ValueError('Orçamento de 1–4 propostas')
    tasks=[{'rank':i+1,**item,'state':'proposta','requires_review':True} for i,item in enumerate(q['questions'][:budget])]
    return {'queue':tasks,'budget':budget,'limitation':'Fila de propostas metodológicas; não realiza experimentos nem coleta dados sem autorização.'}

def temporal(data):
    t,y=vector(data['x'],'tempo',80),vector(data['y'],'observações',80)
    if len(t)!=len(y) or np.any(np.diff(t)<=0) or not np.allclose(np.diff(t),np.diff(t)[0],rtol=1e-6,atol=1e-10):
        raise ValueError('Série pareada, ordenada, sem lacunas e com intervalo constante')
    return rolling_forecast(y.tolist())

def counterfactual(data):
    d=prepare('causal',data)
    if data.get('assume_structural') is not True:raise ValueError('Confirme SCM linear aditivo e invariância do erro individual')
    t,z,y=map(np.asarray,(d['t'],d['z'],d['y']))
    idx=data.get('individual');target=float(data['treatment_new'])
    if type(idx) is not int or not 0<=idx<len(t) or not np.isfinite(target) or not t.min()<=target<=t.max():raise ValueError('Índice ou intervenção fora do domínio observado')
    co=np.linalg.lstsq(np.column_stack([np.ones(len(t)),t,z]),y,rcond=None)[0]
    cf=float(y[idx]+co[1]*(target-t[idx]))
    return {'individual':idx,'observed':float(y[idx]),'treatment_observed':float(t[idx]),'treatment_new':target,'counterfactual_model':cf,'difference':cf-float(y[idx]),'assumed_effect':float(co[1]),'limitation':'Abdução-intervenção-predição no SCM linear assumido. Não identifica contrafactual individual em dados observacionais sem hipóteses adicionais.'}

def cumulative(data):
    """Compare fixed family trained cumulatively vs initial-only on an untouched final set."""
    batches=data['batches']
    if not isinstance(batches,list) or not 2<=len(batches)<=8:raise ValueError('2–8 lotes cronológicos de treino, mais teste final independente')
    if data.get('confirm_holdout') is not True:raise ValueError('Confirme teste externo ao ajuste e aos lotes')
    def pair(d):
        x,y=vector(d['x'],'x',8),vector(d['y'],'y',8)
        if len(x)!=len(y):raise ValueError('Vetores pareados')
        return x,y
    train=[pair(b) for b in batches];xt,yt=pair(data['holdout'])
    if sum(len(x) for x,_ in train)+len(xt)>100_000:raise ValueError('Orçamento de observações excedido')
    rows=[]
    for i in range(len(train)):
        x=np.concatenate([a for a,_ in train[:i+1]]);y=np.concatenate([b for _,b in train[:i+1]])
        if len(np.unique(x))<2:raise ValueError('Treino exige ao menos dois níveis distintos')
        co=np.linalg.lstsq(np.column_stack([np.ones(len(x)),x]),y,rcond=None)[0]
        rows.append({'batch':i+1,'n_train':len(x),'rmse_holdout':rmse(yt,co[0]+co[1]*xt),'coefficients':co.tolist()})
    return {'curve':rows,'n_holdout':len(xt),'improvement':rows[0]['rmse_holdout']-rows[-1]['rmse_holdout'],'limitation':'Família fixa, comparação prospectiva de lotes fornecidos; não otimiza parâmetros a partir do teste, nem garante melhora.'}
