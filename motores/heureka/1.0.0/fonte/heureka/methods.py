"""Additional offline scientific operations; fixed, auditable numerical contracts."""
import numpy as np
from .engines import vector


def paired(data,minimum=12):
    x,y=vector(data['x'],'x',minimum),vector(data['y'],'y',minimum)
    if len(x)!=len(y):raise ValueError('Vetores pareados')
    return x,y


def questions(data):
    """Prioritize methodological questions from measurements, not generated facts."""
    x,y=paired(data);n=len(x)*3//4
    train,test=x[:n],x[n:]
    spread=float(np.ptp(train));outside=float(np.mean((test<train.min())|(test>train.max())))
    repeated=1-len(np.unique(train))/n
    a=np.column_stack([np.ones(n),train])
    resid=y[:n]-a@np.linalg.lstsq(a,y[:n],rcond=None)[0]
    variability=float(np.std(y[:n]))
    ratio=float(np.std(resid)/variability) if variability>0 else 0.
    items=[
      {'question':'As previsões se mantêm fora da faixa já observada?','priority':outside,'evidence':'fração de teste fora do intervalo de treino','action':'medir observações independentes na faixa de extrapolação'},
      {'question':'A dispersão residual indica um modelo insuficiente?','priority':min(1.,ratio),'evidence':'desvio residual / desvio observado no treino','action':'pré-registrar família alternativa e avaliá-la em novas observações'},
      {'question':'A relação é estável com mais valores distintos?','priority':float(repeated),'evidence':'fração de valores repetidos no treino','action':'amostrar novos níveis de x; preservar réplicas como blocos'},
      {'question':'A amostra disponível é suficiente para a precisão desejada?','priority':min(1.,30/n),'evidence':'heurística 30/n (não cálculo de potência)','action':'definir precisão-alvo e calcular tamanho amostral'}]
    return {'questions':sorted(items,key=lambda v:-v['priority']),'train_n':n,'test_n':len(test),
            'train_span':spread,'limitation':'Prioridade heurística baseada em dados; não descoberta de fatos ou garantia de novidade.'}


def optimize(data):
    """Fit a quadratic on training data and rank an explicit finite candidate set."""
    x,y=paired(data);n=len(x)*3//4;grid=vector(data['candidates'],'candidatos',2)
    if len(grid)>10000 or data.get('direction','min') not in ('min','max'):raise ValueError('Candidatos/direção inválidos')
    lo,hi=float(x[:n].min()),float(x[:n].max())
    if hi<=lo or len(np.unique(x[:n]))<3:raise ValueError('Treino exige 3 pontos distintos')
    if np.any(grid<lo) or np.any(grid>hi):raise ValueError('Candidatos devem estar dentro do domínio de treino')
    center=(lo+hi)/2;scale=(hi-lo)/2
    def design(v):
        t=(v-center)/scale;return np.column_stack([np.ones(len(t)),t,t*t])
    co=np.linalg.lstsq(design(x[:n]),y[:n],rcond=None)[0];pred=design(grid)@co;test=design(x[n:])@co
    i=int(np.argmin(pred) if data.get('direction','min')=='min' else np.argmax(pred))
    return {'candidate':float(grid[i]),'predicted_objective':float(pred[i]),'evaluated_candidates':len(grid),
            'rmse_test':float(np.sqrt(np.mean((test-y[n:])**2))),'train_n':n,'test_n':len(test),
            'candidates':grid.tolist(),'predictions':pred.tolist(),'limitation':'Ótimo previsto entre candidatos de domínio observado; confirmar por experimento prospectivo.'}


def uncertainty(data):
    """Seeded percentile nonparametric bootstrap for IID sample mean."""
    y=vector(data['y'],'y',12);rep=data.get('replicates',1000);seed=data.get('seed',42);confidence=data.get('confidence',.95)
    if data.get('assume_iid') is not True:raise ValueError('Confirme observações independentes e identicamente distribuídas')
    if type(rep) is not int or not 100<=rep<=10000 or type(seed) is not int or not 0<=seed<2**32 or isinstance(confidence,bool) or not .5<=float(confidence)<=.99 or len(y)*rep>20_000_000:
        raise ValueError('Orçamento de reamostragem ou confiança inválidos')
    rng=np.random.default_rng(seed);means=[]
    for start in range(0,rep,64):
        indices=rng.integers(0,len(y),size=(min(64,rep-start),len(y)))
        means.extend(y[indices].mean(axis=1))
    tail=(1-float(confidence))/2;lo,hi=np.quantile(means,[tail,1-tail])
    return {'estimate':float(y.mean()),'interval':[float(lo),float(hi)],'confidence':float(confidence),'replicates':rep,'seed':seed,
            'standard_error_bootstrap':float(np.std(means,ddof=1)),'limitation':'Bootstrap percentil da média sob IID; não se aplica automaticamente a séries temporais ou amostras dependentes.'}


def counterexamples(data):
    """Test a pre-specified tolerance in held-out observations."""
    x,y=paired(data);n=len(x)*3//4
    tol=float(data['tolerance'])
    if not np.isfinite(tol) or tol<=0:raise ValueError('Tolerância positiva e finita obrigatória')
    a=np.column_stack([np.ones(n),x[:n]])
    if len(np.unique(x[:n]))<2:raise ValueError('Treino linear exige 2 valores distintos')
    coef=np.linalg.lstsq(a,y[:n],rcond=None)[0];p=coef[0]+coef[1]*x[n:]
    r=y[n:]-p;bad=np.flatnonzero(np.abs(r)>tol)
    return {'tolerance':tol,'test_n':len(r),'count':len(bad),'counterexamples':[{'index':int(n+i),'x':float(x[n+i]),'observed':float(y[n+i]),'predicted':float(p[i]),'residual':float(r[i])} for i in bad],
            'limitation':'Contraexemplos empíricos à tolerância pré-especificada do ajuste linear; não refutação de toda hipótese científica.'}
