from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'criticos-de-video'/'0.1.0';P.mkdir(parents=True,exist_ok=True)
SRC=BASE/'L2-17-criticos-refazer'/'criticos-source.py';text=SRC.read_text(encoding='utf-8-sig');tree=ast.parse(text);names={'_eventos','c_tempo_trocas','c_cortes','c_duracao','c_movimento_total'}
selected=[ast.get_source_segment(text,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(selected)==len(names)
(P/'criticos_puros.py').write_text('import numpy as np\n\n'+'\n\n'.join(selected)+'\n',encoding='utf8')
(ROOT/'source-manifest.json').write_text(json.dumps({'source_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'selected':sorted(names)},indent=2))
a={'dif':[0,2,40,0,3],'fps':4,'events':[.5]};static={'dif':[0,0,0,0,0],'fps':4,'events':[]}
c={'nome':'Criticos de Video (fixture)','versao':'0.1.0','categoria':'video','origem':'proprio','descricao':'Quatro metricas de aconselhamento sobre numeros artificiais. Nao gera video nem executa a sugestao.','entradas':[{'nome':'origem','tipo':'texto','obrigatorio':True},{'nome':'target','tipo':'objeto','obrigatorio':True},{'nome':'candidate','tipo':'objeto','obrigatorio':True}],'saidas':[{'nome':'resultado','tipo':'objeto'}],'parametros':[],'linguagem':'Python','dependencias':['numpy'],'limites':{'ms_por_chamada':2000,'memoria_mb':256,'rede':False},'exemplos':[{'entrada':{'origem':'sintetica','target':a,'candidate':a},'esperado':{'refazer':False,'homologado':False}},{'entrada':{'origem':'sintetica','target':static,'candidate':static},'esperado':{'refazer':False,'homologado':False}}],'licenca':'propria do autor','nota_versao':'Correcoes de pareamento um-a-um e igualdade estatica; limiar nao calibrado em midia real.'}
(P/'motor.json').write_text(json.dumps(c,indent=2),encoding='utf8')
