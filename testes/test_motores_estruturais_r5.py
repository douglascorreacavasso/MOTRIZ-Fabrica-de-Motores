"""Synthetic independent tests for two structural motor candidates; no live data."""
import pathlib,sys,json,runpy,random,itertools,unittest

def run():
    root=pathlib.Path(__file__).resolve().parents[1]
    native=runpy.run_path(str(root/"motriz"/"contrato.py"))
    rng=random.Random(20270101)
    def call(case): return {"entrada":{"dados":case},"parametros":{}}
    def row(a,b,i): return {"anterior":a,"posterior":b,"evidencia":f"p{i}"}
    def preqcase(n,ed,done,q):
     return {"tarefas":list(map(str,range(n))),"dependencias":[row(str(a),str(b),i) for i,(a,b) in enumerate(ed)],"comprovadas":[{"tarefa":str(i),"recibo":f"r{i}"} for i in done],"consulta":list(map(str,q))}
    def oracle1(d):
     ns=d['tarefas']; n=len(ns); index={v:i for i,v in enumerate(ns)}
     g={(e['anterior'],e['posterior']):e['evidencia'] for e in d['dependencias']}
     reach=[[False]*n for _ in range(n)]
     for a,b in g: reach[index[a]][index[b]]=True
     for k in range(n):
      for i in range(n):
       for j in range(n): reach[i][j]=reach[i][j] or (reach[i][k] and reach[k][j])
     a,b=map(index.get,d['consulta']); ab=reach[a][b]; ba=reach[b][a]
     rel='contradicao' if ab and ba else 'anterior' if ab else 'posterior' if ba else 'indeterminado'
     cycled=any(reach[i][i] for i in range(n))
     # independent topological condition based on edges from remaining set, repeated exhaustive scans
     remain=set(ns); layers=[]
     while remain:
      layer=sorted(v for v in remain if not any((u,v) in g for u in remain))
      if not layer:break
      layers.append(layer);remain-=set(layer)
     declared={r['tarefa'] for r in d['comprovadas']}; valid=set()
     for group in layers:
      for v in group:
       if v in declared and all(u in valid for u in ns if (u,v) in g):valid.add(v)
     rejected=declared-valid
     ready=sorted(v for v in ns if v not in valid and all(u in valid for u in ns if (u,v) in g)) if not cycled and not rejected else []
     return rel,cycled,layers,remain,valid,rejected,ready,g
    cases1=[
    preqcase(4,[(0,1),(1,2)],[],(0,2)),
    preqcase(3,[(0,1),(1,0),(1,2)],[],(0,1)),
    preqcase(3,[(0,0),(0,1)],[],(0,2)),
    preqcase(4,[(0,1),(1,2)],[0,2],(0,2)),
    preqcase(4,[(0,1),(1,2)],[0,1],(0,2)),
    preqcase(4,[],[],(0,3)),
    ]
    for t in range(220):
     n=rng.randint(2,8); ed=[(a,b) for a in range(n) for b in range(n) if a!=b and rng.random()<.14 and (t%3 or a<b)]; done=[a for a in range(n) if rng.random()<.2]; q=rng.sample(range(n),2)
     cases1.append(preqcase(n,ed,done,q))
    # Large chain stressing bounded input, independent oracle not cubic on large case
    max1=preqcase(128,[(a,a+1) for a in range(127)],list(range(127)),(0,127))
    invalid1=[{"tarefas":[]},{"tarefas":["a","a"]},{"tarefas":["a","b"],"dependencias":[row("a","z",0)]},{"tarefas":["a","b"],"dependencias":[row("a","b",0),row("a","b",1)]},{"tarefas":["a","b"],"consulta":["a","a"]},{"tarefas":["a","b"],"comprovadas":[{"tarefa":"a","recibo":"r1"},{"tarefa":"a","recibo":"r2"}]},{"tarefas":["a","b"],"comprovadas":[{"tarefa":"a","recibo":None}]}]
    def validate1(case,sol):
     rel,cyc,layers,un,valid,rejected,ready,g=oracle1(case)
     a,b=case['consulta']; query=sol["consulta"]
     def validpath(p,s,t):
      if not p:return False
      return p[0]['de']==s and p[-1]['para']==t and all(g.get((x['de'],x['para']))==x['evidencia'] for x in p) and all(x['para']==y['de'] for x,y in zip(p,p[1:]))
     witness=sol.get('ciclo_testemunha',[]); edges=sol.get('arestas_ciclo',[])
     cycle_ok=not witness if not cyc else len(witness)>=2 and witness[0]==witness[-1] and len(edges)==len(witness)-1 and all(g.get((x,y))==e['evidencia'] and e['de']==x and e['para']==y for x,y,e in zip(witness,witness[1:],edges))
     return (sol["estado"]==('ciclo' if cyc else 'evidencia_inconsistente' if rejected else 'consistente') and
        sol["camadas"]==layers and set(sol["fora_da_ordenacao"])==un and set(sol["comprovadas_declaradas_consistentes"])==valid and set(sol["comprovadas_inconsistentes"])==rejected and sol["prontas"]==ready and cycle_ok and query['estado']==rel and
        (validpath(query['cadeia_ab'],a,b) if rel in ('anterior','contradicao') else query['cadeia_ab']==[]) and
        (validpath(query['cadeia_ba'],b,a) if rel in ('posterior','contradicao') else query['cadeia_ba']==[]) and not sol['recibos_autenticados'] and not sol['executou'])
    def execute(slug,cases):
     p=root/'motores'/slug/'0.1.0'; manifest=json.loads((p/'motor.json').read_text(encoding='utf8'))
     assert not native['validar'](manifest)
     r=native['rodar'](str(p),[call(d) for d in cases],30)
     assert 'erro_carga' not in r,r
     assert len(r['resultados'])==len(cases) and all(x['ok'] for x in r['resultados']),r
     return r
    r1=execute('diagnostico-precedencia-evidencia',cases1+[max1]+invalid1)
    s1=[x['saida']['resultado'] for x in r1['resultados']]
    checks1=[validate1(c,s) for c,s in zip(cases1,s1)]
    sm=s1[len(cases1)]
    maxcheck=sm['camadas']==[[str(i)] for i in range(128)] and sm['prontas']==['127'] and len(sm['consulta']['cadeia_ab'])==127
    invalids1=[x['estado']=='entrada_invalida' for x in s1[len(cases1)+1:]]
    baseline1=[]
    for c in cases1:
     ab,ba=c['consulta']; e={(x['anterior'],x['posterior']) for x in c['dependencias']}
     naive='contradicao' if (ab,ba) in e and (ba,ab) in e else 'anterior' if (ab,ba) in e else 'posterior' if (ba,ab) in e else 'indeterminado'
     baseline1.append(naive==oracle1(c)[0])
    # Constraint independent exhaustive product, enumerate at most 4^5 combinations in random cases.
    def oracle2(c):
     dd=c['dominios']; keys=list(dd)
     results=[]
     for p in itertools.product(*(dd[k] for k in keys)):
      m=dict(zip(keys,p))
      if all(len({m[k] for k in g})==len(g) for g in c.get('grupos',[])):results.append(m)
     return 'impossivel' if not results else 'unica' if len(results)==1 else 'multipla',results
    def cs(dd,gg,budget=2000):return {'dominios':dd,'grupos':gg,'orcamento':budget}
    cases2=[
     cs({'a':['1'],'b':['1','2']},[['a','b']]),
     cs({'a':['1','2'],'b':['1','2']},[['a','b']]),
     cs({'a':['1'],'b':['1']},[['a','b']]),
     cs({'a':['1','2'],'b':['1','2'],'c':['1','2']},[['a','b','c']]),
     cs({'a':[]},[]),
     cs({'a':['1']},[]),
     cs({'a':['1','2'],'b':['2','3'],'c':['1','3']},[['a','b'],['b','c'],['c','a']]),
    ]
    for t in range(220):
     n=rng.randint(1,5); names=list(map(str,range(n))); vals=list('abcd'); dd={k:[x for x in vals if rng.random()<.58] for k in names}
     gg=[rng.sample(names,rng.randint(2,n)) for _ in range(rng.randint(0,4))] if n>=2 else []
     cases2.append(cs(dd,gg))
    limited=cs({'a':['1','2'],'b':['1','2']},[['a','b']],1)
    # 4x4 Latin puzzle supplied as general constraint input; a known square and 1 cell blank.
    latin=[list("1234"),list("2341"),list("3412"),list("4123")]
    latdom={f"{r}:{c}": ([latin[r][c]] if (r,c)!=(2,1) else list("1234")) for r in range(4) for c in range(4)}
    latgroups=[[f"{r}:{c}" for c in range(4)] for r in range(4)]+[[f"{r}:{c}" for r in range(4)] for c in range(4)]
    latin_case=cs(latdom,latgroups)
    invalid2=[{'dominios':{}},{'dominios':{'a':['1','1']}},{'dominios':{'a':['1']},'grupos':[['a','z']]},{'dominios':{'a':['1'],'b':['1']},'grupos':[['a','a']]},{'dominios':{'a':['1']},'orcamento':True},{'dominios':{'a':['1']},'orcamento':5001}]
    r2=execute('restricoes-unicidade-finita',cases2+[limited,latin_case]+invalid2)
    s2=[x['saida']['resultado'] for x in r2['resultados']]
    checks2=[]; greedy_valid=[]; baseline2=[]
    for c,s in zip(cases2,s2):
     expected,sols=oracle2(c)
     correct=s['estado']==expected and all(x in sols for x in s['solucoes']) and len({json.dumps(x,sort_keys=True) for x in s['solucoes']})==min(len(sols),2) and (s['busca_completa']==(len(sols)<2)) and not s['executou']
     checks2.append(correct)
     # Simple single-choice greedy baseline (no backtracking/uniqueness proof).
     if all(c['dominios'].values()):
      choice={k:sorted(v)[0] for k,v in c['dominios'].items()}
      g=choice in sols
     else:g=False
     greedy_valid.append(g)
     baseline2.append(('unica' if g else 'impossivel')==expected)
    ls=s2[len(cases2)]; lcheck=ls['estado']=='inconclusiva' and ls['limite_atingido'] and not ls['busca_completa']
    latres=s2[len(cases2)+1]; latcheck=latres['estado']=='unica' and latres['solucoes']==[{f"{r}:{c}":latin[r][c] for r in range(4) for c in range(4)}]
    invalids2=[x['estado']=='entrada_invalida' for x in s2[len(cases2)+2:]]

    assert all(checks1) and maxcheck and all(invalids1) and all(checks2) and lcheck and latcheck and all(invalids2), "Independent oracle mismatch"
    sys.path.insert(0,str(root))
    from motriz import provas
    for slug in ("diagnostico-precedencia-evidencia","restricoes-unicidade-finita"):
        result=provas.rodar_provas(str(root/"motores"/slug/"0.1.0"))
        assert result["aprovado"], result
    print(json.dumps({"precedence":len(cases1)+1+len(invalid1),"finite_constraints":len(cases2)+2+len(invalid2),"ptsa":12,"reference_direct_edge":sum(baseline1),"reference_greedy":sum(baseline2)},sort_keys=True))

class TestStructuralMotors(unittest.TestCase):
    def test_native_contract_executors_and_independent_oracles(self):
        run()

if __name__ == "__main__":
    unittest.main()
