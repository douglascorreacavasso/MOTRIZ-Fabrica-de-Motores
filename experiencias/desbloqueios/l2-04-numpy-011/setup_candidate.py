from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'contorno-de-objeto'/'0.1.1';old=BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0'
c=json.loads((old/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['dependencias']=['numpy'];c['descricao']='CPU Otsu e componentes, polígono pixel-corner; sem profundidade, sem reconhecimento semântico.'
a=[[[230,230,230] if 4<=x<10 and 4<=y<10 else [0,0,0] for x in range(16)] for y in range(16)]
c['exemplos'].append({'entrada':{'imagem':a},'esperado':{'estado':'contorno_candidato','area':36,'bbox':[4,4,10,10],'depth_state':'not_supplied'}})
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
