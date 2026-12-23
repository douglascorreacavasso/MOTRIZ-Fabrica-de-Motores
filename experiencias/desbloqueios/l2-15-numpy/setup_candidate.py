from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'medidor-de-3d'/'0.1.0'
src=(BASE/'L2-15-medidor-3d'/'render.py').read_text(encoding='utf8');chunks=['import numpy as np\nimport math']
for n in ast.parse(src).body:
    if isinstance(n,ast.FunctionDef) and n.name in ('matriz_vista','projetar','_encaixar'):chunks.append(ast.get_source_segment(src,n))
(P/'projection_pure.py').write_text('\n\n'.join(chunks)+'\n',encoding='utf8')
ref=[[1 if 4<=x<12 and 4<=y<12 else 0 for x in range(16)] for y in range(16)]
c={'nome':'Medidor de 3D','versao':'0.1.0','categoria':'visao','origem':'proprio','descricao':'União de triângulos projetados ortogonalmente, ajuste aparente, matriz binária; não colisão nem registro métrico','entradas':[{'nome':n,'tipo':'lista','obrigatorio':True} for n in ('vertices','faces','reference')],'saidas':[{'nome':'resultado','tipo':'objeto'}],'parametros':[],'linguagem':'Python','dependencias':['numpy'],'limites':{'ms_por_chamada':5000,'memoria_mb':256,'rede':False},'exemplos':[{'entrada':{'vertices':[[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],'faces':[[0,1,2],[0,2,3]],'reference':ref},'esperado':{'scope':'orthographic_auto_fit_not_metric_registration','collision_status':'not_in_native_candidate'}}],'licenca':'própria do autor','nota_versao':'Candidato L2-15 NumPy, escopo visual.'}
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
