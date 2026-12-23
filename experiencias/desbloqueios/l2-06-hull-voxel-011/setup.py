from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'replica-3d-por-angulos'/'0.1.1';P.mkdir(parents=True,exist_ok=True)
S=BASE/'L2-06-replica-angulos'/'perfil'/'motores'/'replica-3d-por-angulos'/'0.1.0'/'scan3d'
rows=[];hashes={}
for file,names in [('render.py',{'matriz_vista'}),('reconstrucao.py',{'Vista','_dentro','_carvar'})]:
    a=S/file;t=a.read_text(encoding='utf-8-sig');tree=ast.parse(t);n=[ast.get_source_segment(t,x) for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names];assert len(n)==len(names);rows+=n;hashes[file]=hashlib.sha256(a.read_bytes()).hexdigest()
(P/'scan_puros.py').write_text('import numpy as np\nimport math\n_P={"folga_px":0.0}\n\n'+'\n\n'.join(rows)+'\n',encoding='utf8')
(ROOT/'source-manifest.json').write_text(json.dumps(hashes,indent=2))
m=[[int(13<=x<=17 and 13<=y<=17) for x in range(32)] for y in range(32)]
v=[{'mascara':m,'yaw':0,'pixels_per_unit':1,'cx':15,'cy':15},{'mascara':m,'yaw':90,'pixels_per_unit':1,'cx':15,'cy':15}]
c={'nome':'Replica 3D por Angulos (casca voxel)','versao':'0.1.1','categoria':'visao','origem':'proprio','descricao':'Casca visual de mascaras sinteticas calibradas; malha de fronteira voxel, sem superfices invisiveis ou malha suave.','entradas':[{'nome':'origem','tipo':'texto','obrigatorio':True},{'nome':'vistas','tipo':'lista','obrigatorio':True},{'nome':'grid_min','tipo':'lista','obrigatorio':True},{'nome':'grid_shape','tipo':'lista','obrigatorio':True}],'saidas':[{'nome':'resultado','tipo':'objeto'}],'parametros':[],'linguagem':'Python','dependencias':['numpy'],'limites':{'ms_por_chamada':5000,'memoria_mb':256,'rede':False},'exemplos':[{'entrada':{'origem':'sintetica','vistas':v,'grid_min':[-4,-4,-4],'grid_shape':[9,9,9]},'esperado':{'estado':'voxel_shell','count':125,'watertight':True,'homologado':False}}],'licenca':'propria do autor','nota_versao':'Alternativa delimitada ao mesh marching-cubes, nao substitui o SCAN3D completo.'}
(P/'motor.json').write_text(json.dumps(c,indent=2),encoding='utf8')

