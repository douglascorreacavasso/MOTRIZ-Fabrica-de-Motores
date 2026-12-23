from pathlib import Path
import json,shutil
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'rastreio-de-objeto'/'0.1.1';OLD=BASE/'L2-03-ota-rastreio'/'perfil'/'motores'/'rastreio-de-objeto'/'0.1.0'
src=(OLD/'rastreio3d.py').read_text(encoding='utf8');assert 'from scipy.optimize import linear_sum_assignment' in src
(P/'rastreio3d.py').write_text(src.replace('from scipy.optimize import linear_sum_assignment','from assignment_cpu import linear_sum_assignment'),encoding='utf8')
shutil.copyfile(OLD/'motor.py',P/'motor.py')
c=json.loads((OLD/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['dependencias']=['numpy'];c['nota_versao']='Alternativa independente min-cost finita 200x200, sem SciPy; IDs hipóteses geométricas; empates determinísticos.'
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
