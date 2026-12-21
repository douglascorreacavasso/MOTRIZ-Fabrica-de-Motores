"""Bancada de agentes de teste determinísticos, não modelos de IA independentes.
Cada ciclo executa todos os perfis; interrompe em falha para correção e reexecução.
"""
import argparse, json, random, tempfile, time, unittest, math
from pathlib import Path
from collections import Counter
import numpy as np
import mfo,mre,mrc,meta,fabrica
from mcrmeta.signals import valid_corr,detrend
from estresse_governanca import caso_regra,caso_receita

def exigir(c,msg):
    if not c: raise AssertionError(msg)
def math_agent(i,r):
    a,b=r.randint(-1000,1000),r.randint(-1000,1000);e=mfo.Expr('+',(mfo.X(),mfo.C(b)));exigir(e.avaliar([a])[0]==a+b,'aritmética');
    try:mfo.Expr('invalid_'+str(i),(mfo.X(),mfo.C(1)))
    except ValueError:return
    raise AssertionError('operador inválido')
def logic_agent(i,r):
    O,R,V=mre.Observacao,mre.Regra,mre.Verdade;obs=[O('a',r.choice([True,False]),'s'),O('b',True,'a'),O('b',False,'b'),O('c',None,'c')];terms=[(('a',True),('b',True)),(('c',True),)];m=mre.MotorRegras();x=m.avaliar(R('x',tuple(terms),'y'),obs);r.shuffle(obs);r.shuffle(terms);terms=[tuple(reversed(t)) for t in terms];exigir(m.avaliar(R('x',tuple(terms),'y'),obs)==x,'permutação lógica')
def govern_agent(i,r):exigir(caso_regra(i)['ok'],'governança de regra')
def planning_agent(i,r):exigir(caso_receita(i)['ok'],'governança de receita')
def pattern_agent(i,r):
    a=np.array([r.uniform(-5,5) for _ in range(8)]);exigir(abs(valid_corr(a,a)-1)<1e-10,'autocorrelação');exigir(valid_corr(a,-a)<-.99999,'anticorrelação');exigir(np.max(np.abs(detrend(np.arange(8)*r.random()+r.random())))<1e-10,'tendência')
def learning_agent(i,r):
    x=r.randint(-500,500);m=meta.Metacognicao();h,rel=m.resolver('mfo',[(x,x+1)]*(12+i%9));exigir(h is None and not m.exp['biblioteca']['mfo'] and rel['estado']=='nao_sei','falsa aprendizagem por duplicação')
def graph_agent(i,r):
    n=r.randrange(1,15); nodes=list(range(n));edges=[{'source':j,'target':j+1} for j in range(n-1)]+[{'source':0,'target':n+1}];g=fabrica.graph_profile({'nodes':nodes,'edges':edges});exigir(g['arestas_orfas']==1 and g['componentes_fracas']==1 and g['nos']==n,'integridade do grafo')
def mix_agent(i,r):
    rows=[{'modalidade':'texto','sha256':str(i),'estado':'observado','nome':'a','observacoes':{}},{'modalidade':'imagem','sha256':str(i),'estado':'observado','nome':'b','observacoes':{}}];x=fabrica.aggregate(rows);exigir(x['conteudos_unicos']==1 and x['fontes']==2 and x['diagnosticos'],'agregação/deduplicação')
def recipe_budget(i,r):
    calls=[0];
    def op(s):calls[0]+=1;return s+'x'
    ex=[(str(k),'impossivel') for k in range(5)];m=mrc.MotorReceitas(ops={'a':op,'b':lambda s:s+'y'});h=m.sintetizar(ex,max_estados=1);exigir(calls[0]==0 and h.estado=='rejeitado','limite de estados')
AGENTS=[math_agent,logic_agent,govern_agent,planning_agent,pattern_agent,learning_agent,graph_agent,mix_agent,recipe_budget]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ciclos',type=int,default=10000);ap.add_argument('--saida',default='RESULTADOS/bancada_mmc29.json');a=ap.parse_args();start=time.perf_counter();counts=Counter();fails=[];completed=0
    for i in range(a.ciclos):
        for f in AGENTS:
            try:f(i,random.Random(29110000+i*101+AGENTS.index(f)));counts[f.__name__]+=1
            except Exception as e:fails.append({'ciclo':i+1,'perfil':f.__name__,'erro':repr(e)})
        if fails:break
        completed+=1
    report={'ciclos_solicitados':a.ciclos,'ciclos_concluidos':completed,'perfis':len(AGENTS),'assertivas_por_perfil_concluido':dict(counts),'execucoes_perfil_aprovadas':sum(counts.values()),'falhas':fails,'segundos':round(time.perf_counter()-start,3),'metodo':'geradores determinísticos de casos; correções manuais entre execuções; não são 9 LLMs','limite':'não demonstra ausência universal de defeitos'};Path(a.saida).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False));raise SystemExit(bool(fails))
if __name__=='__main__':main()
