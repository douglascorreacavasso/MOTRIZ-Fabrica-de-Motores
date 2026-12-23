from pathlib import Path
import sys,json,ast,hashlib,math,importlib.util
from typing import Iterable
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'deps-numpy-audit'));import numpy as np
def save(i,c,scope):
 r={'id':f'L6-{i}','checks':c,'pass_fixture':all(c.values()),'scope':scope,'whole_system_tested':False,'activated':False};(ROOT/f'receipt-l6-{i}-specific.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
def funcs(p,names,ns):
 for n in ast.parse(p.read_text(encoding='utf-8-sig')).body:
    if isinstance(n,ast.FunctionDef) and n.name in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'selected','exec'),ns)
 return ns
def do01():
 ns=funcs(BASE/'L3-23-veredito'/'util-source.py',{'media'},{'Iterable':Iterable})
 ps=funcs(BASE/'L2-24-leitor-datasheet'/'pesquisador-source.py',{'canonical_url'},{'urlsplit':urlsplit,'urlunsplit':urlunsplit,'parse_qsl':parse_qsl,'urlencode':urlencode})
 labels=['https://example.invalid/a','https://example.invalid/a?utm_demo=x']
 save('01',{'mean_fixed':ns['media']([2,4,6])==4,'fictional_label_dedup':len({ps['canonical_url'](u) for u in labels})==1},'actual pure MARKETRON arithmetic and Pesquisador label normalization, synthetic only; no marketing persuasion, publication, targeting, market search or integration')
def do06():
 p=BASE/'L2-11-ritmo-sintetico'/'perfil'/'motores'/'ritmo-da-fala'/'0.1.0';sys.path.insert(0,str(p))
 from orfeu_sinal import describe
 ns=funcs(BASE/'L2-17-criticos-refazer'/'criticos-source.py',{'c_duracao'},{'np':np})
 t=np.arange(8000)/16000;x=.3*np.sin(2*np.pi*300*t);d=describe(x)
 a=ns['c_duracao']({'dur':d['duracao']},{'dur':.5},{});b=ns['c_duracao']({'dur':d['duracao']},{'dur':2},{});sys.path.remove(str(p))
 save('06',{'same_duration':a[0]==1,'mismatch':b[0]<1},'actual ORFEU synthetic sine tone duration compared with VID&A pure critic; image studio blocked, no real media, speech or generation')
def do07():
 p=BASE/'L5-01-4fabricas'/'provar.py';s=importlib.util.spec_from_file_location('four',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 task={'nodes':[{'id':'input'},{'id':'output'}],'edges':[{'source':'input','target':'output','type':'declared'}],'X':[1,2,3,4],'target':[1,4,9,16],'expression':'x*x','expected_steps':['read','check'],'observed_steps':['read','check'],'label':'Synthetic square formula'}
 a=m.evaluate(task);b=m.evaluate(dict(task,target=[2,4,6,8]))
 save('07',{'four_factories_square':a['state']=='review_candidate' and a['metric']['acerto']==1,'wrong_target_fails':b['state']=='review_failure','no_activation':not a['activated']},'four actual factory component adapter on new artificial formula, no research/claim/training, CAIN and App Mega paths blocked, no betting')
def do08():
 n=funcs(BASE/'L3-23-veredito'/'stats-source.py',{'p_ajustado_bh'},{'math':math})
 q=n['p_ajustado_bh']([.02,.2]);save('08',{'known_bh':all(abs(a-b)<1e-12 for a,b in zip(q,[.04,.2]))},'abstract arithmetic only; no Feitiço/HEM therapy/voice, no astrology, paranormal claims, lottery or wagering')
def do09():
 p=BASE/'L3-05-metis-candidato'/'perfil'/'motores'/'metis'/'0.1.1';sys.path.insert(0,str(p));from p_v31 import conformidade
 a=conformidade({'variantes':[['choose_sample','review','save_demo']], 'observado':['choose_sample','review']})
 save('09',{'missing_step':a['distancia']==1 and not a['conforme']},'recipe sequence synthetic only; ORIGAMI and Artezão complete geometry/physical paths blocked; no craft fabrication')
for f in (do01,do06,do07,do08,do09):f()
