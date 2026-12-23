from pathlib import Path
import json,shutil
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.1';OLD=BASE/'L2-01-calor-bordas'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.0'
shutil.copyfile(BASE/'L2-14-image-numpy-011'/'perfil'/'motores'/'medidor-de-imagem'/'0.1.1'/'numpy_fallback.py',P/'numpy_fallback.py')
c=json.loads((OLD/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['dependencias']=['numpy'];c['capacidades']=['contraste_local','gradiente','nitidez'];c['descricao']='Alternativa CPU NumPy: contraste, borda e nitidez; profundidade/orientacao abstêm, sem semântica.'
a=[[[230,230,230] if 4<=x<12 and 4<=y<12 else [0,0,0] for x in range(16)] for y in range(16)];c['exemplos'].append({'entrada':{'imagem':a},'esperado':{'shape':[16,16],'mode':'visual_evidence_not_semantic','depth_edge_count':None}})
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
