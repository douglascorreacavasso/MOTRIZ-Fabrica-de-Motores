from pathlib import Path
import ast,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'rastreio-geometrico'/'0.1.1';P.mkdir(parents=True,exist_ok=True)
S=BASE/'L2-05-geometria'/'perfil'/'motores'/'rastreio-geometrico'/'0.1.0'
parts=[];hashes={}
for filename,target in [('linhas.py','quinas'),('metric_rules_v18.py','surface_boundaries')]:
    f=S/filename;t=f.read_text(encoding='utf-8-sig');node=next(x for x in ast.parse(t).body if isinstance(x,ast.FunctionDef) and x.name==target);parts.append(ast.get_source_segment(t,node));hashes[filename]=hashlib.sha256(f.read_bytes()).hexdigest()
f=S/'modelagem.py';t=f.read_text(encoding='utf-8-sig');cl=next(x for x in ast.parse(t).body if isinstance(x,ast.ClassDef) and x.name=='Malha')
methods=[ast.get_source_segment(t,x) for x in cl.body if isinstance(x,ast.FunctionDef) and x.name in ('__init__','normais_faces')]
parts.append('class Malha:\n'+'\n'.join('    '+x for x in methods));hashes['modelagem.py']=hashlib.sha256(f.read_bytes()).hexdigest()
(P/'mesh_puros.py').write_text('import math\nimport numpy as np\n\n'+'\n\n'.join(parts),encoding='utf8')
(ROOT/'source-manifest.json').write_text(json.dumps(hashes,indent=2))
c=json.loads((S/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['descricao']='Quinas e fronteiras exatas do motor anterior, linhas ortogonais de raster binario sintetico; nao LSD geral nem rastreio temporal.'
c['dependencias']=['numpy'];c['nota_versao']='Extracao AST apenas funcoes puras SCAN3D/OTA, sem importar cv2. Alternativa ortogonal limitada.'
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
