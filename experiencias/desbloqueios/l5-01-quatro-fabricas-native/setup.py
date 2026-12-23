from pathlib import Path
import ast,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'integrador-das-quatro-fabricas'/'0.1.0';P.mkdir(parents=True,exist_ok=True)
manifest={}
def excerpt(path,out,names,header,assign=()):
    text=path.read_text(encoding='utf-8-sig');tree=ast.parse(text);selected=[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in names:selected.append(ast.get_source_segment(text,node))
        elif isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in assign:selected.append(ast.get_source_segment(text,node))
    assert len(selected)==len(names)+len(assign)
    p=P/out;p.write_text(header+'\n\n'+'\n\n'.join(selected)+'\n',encoding='utf8')
    manifest[out]={'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'excerpt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'functions':sorted(names)}
excerpt(BASE/'L3-03-babel-parcial'/'evidencia-source.py','rules_pure.py',{'identidade','grafo_validado'},'from collections import Counter\nimport json')
excerpt(BASE/'L4-16-19-specific'/'formula-source.py','formula_pure.py',{'names_ok','compile_expr','evaluate','within','metrics'},'import ast, math, re, keyword\nimport numpy as np',('FUN','OPS','NAME','MAX_ROWS'))
excerpt(BASE/'L4-32-35-fabricas'/'meta-source.py','meta_pure.py',{'tokens'},'import re, unicodedata')
R=BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1'
for n in ('p_v31.py','p_base.py'):
    a=R/n;shutil.copyfile(a,P/n);manifest[n]={'source_sha256':hashlib.sha256(a.read_bytes()).hexdigest(),'scope':'actual METIS recipe and digest'}
a=Path(sys.argv[1]).resolve()
assert hashlib.sha256(a.read_bytes()).hexdigest()=='4c9e76f83c5294724263ddc818c827ee348ee41bb6003cb3990b9dc13704bbc9'
shutil.copyfile(a,P/'diafragma.py');manifest['diafragma.py']={'source_sha256':hashlib.sha256(a.read_bytes()).hexdigest(),'scope':'N0 DIAFRAGMA 0.1.0 verified existing'}
(ROOT/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
def ex():
    nodes=[{'id':q} for q in ('input','formula','review')]
    edges=[{'source':'input','target':'formula','type':'declared'},{'source':'formula','target':'review','type':'declared'}]
    rows=[]
    for j,(part,vals) in enumerate((('treino',[-3,-2,-1]),('validacao',[0,1,2]),('teste',[3,4,5]))):
        for i,x in enumerate(vals):
            rows.append({'id':f'r{j}-{i}','grupo':f'g{j}-{i}','tempo':j*10+i+1,'particao':part,'x':[x],'target':2*x*x+3*x+1})
    return {'schema':'motriz.review.synthetic/1','nodes':nodes,'edges':edges,'names':['x'],'rows':rows,'cuts':[5,15],'expression':'2*x*x+3*x+1','expected_steps':['read','formula','review'],'observed_steps':['read','formula','review'],'label':'synthetic formula review'}
c={'nome':'Integrador das 4 Fabricas (review-only)','versao':'0.1.0','categoria':'padroes','origem':'fundido','descricao':'Regras, Formulas, Receitas, Metacognicao e DIAFRAGMA N0 em revisao de equacoes sinteticas com validacao/teste independentes. Sem criar ou rodar codigo gerado.','entradas':[{'nome':'schema','tipo':'texto','obrigatorio':True},{'nome':'nodes','tipo':'lista','obrigatorio':True},{'nome':'edges','tipo':'lista','obrigatorio':True},{'nome':'names','tipo':'lista','obrigatorio':True},{'nome':'rows','tipo':'lista','obrigatorio':True},{'nome':'cuts','tipo':'lista','obrigatorio':True},{'nome':'expression','tipo':'texto','obrigatorio':True},{'nome':'expected_steps','tipo':'lista','obrigatorio':True},{'nome':'observed_steps','tipo':'lista','obrigatorio':True},{'nome':'label','tipo':'texto','obrigatorio':True}],'saidas':[{'nome':'resultado','tipo':'objeto'}],'parametros':[],'linguagem':'Python','dependencias':['numpy'],'limites':{'ms_por_chamada':2500,'memoria_mb':256,'rede':False},'exemplos':[{'entrada':ex(),'esperado':{'state':'review_candidate','activated':False,'homologated':False,'code_generated':False}}],'licenca':'propria do autor','nota_versao':'Candidato L5-01, revisao numerica limitada, nao megazord completo.'}
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')