from pathlib import Path
import ast,json,shutil
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'filtros-em-camadas'/'0.1.1';OLD=BASE/'L2-07-camadas'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.0'
shutil.copyfile(BASE/'L2-04-contorno-numpy-011'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.1'/'motor.py',P/'seg_cpu.py')
s=(OLD/'background_v14.py').read_text(encoding='utf8');n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='background')
f=ast.get_source_segment(s,n).replace('cv2.dilate(m.astype(np.uint8),np.ones((2*margin+1,2*margin+1),np.uint8))==0','valid_background(m,margin)')
assert 'cv2' not in f
(P/'background_pure.py').write_text('import numpy as np\nfrom dilation_cpu import valid_background\n\n'+f+'\n',encoding='utf8')
c=json.loads((OLD/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['dependencias']=['numpy'];c['nota_versao']='Candidato CPU Otsu/dilatação independente, ajuste OTA preservado. Não ativa.'
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
