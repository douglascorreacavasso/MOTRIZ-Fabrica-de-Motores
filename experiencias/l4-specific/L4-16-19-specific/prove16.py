from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1'))
from p_v31 import conformidade
steps=['review_demo','check_demo','finish_demo'];a=conformidade({'variantes':[steps],'observado':steps});b=conformidade({'variantes':[steps],'observado':['review_demo','finish_demo']})
r={'id':'L4-16','checks':{'exact_sequence':a['conforme'],'missing_one':b['distancia']==1 and not b['conforme'],'steps_preserved':steps==['review_demo','check_demo','finish_demo']},'scope':'actual recipe conformity of artificial sequence only; HERMES/APRENDIZ physical/screen action blocked, no capture or clicks'}
r['pass_fixture']=all(r['checks'].values());(ROOT/'receipt-l4-16-specific.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
