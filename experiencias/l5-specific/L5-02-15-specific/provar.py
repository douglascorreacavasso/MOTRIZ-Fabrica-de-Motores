from pathlib import Path
import sys,json,ast,hashlib,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'deps-numpy-audit'));import numpy as np
def save(i,c,scope):
 r={'id':f'L5-{i}','checks':c,'pass_fixture':all(c.values()),'scope':scope,'consumer_modified':False};(ROOT/f'receipt-l5-{i}-specific.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
def do02():
 sys.path.insert(0,str(BASE/'L2-02-cis-calor-erro'/'perfil'/'motores'/'mapa-de-calor-do-erro'/'0.1.0'))
 from motor import executar
 x=np.zeros((24,24,3),np.uint8);y=x.copy();y[2:5,3:7]=200;r=executar({'original':x.tolist(),'reconstruida':y.tolist()})
 save('02',{'known_12_pixels':int(np.count_nonzero(r['mapa_erro']))==12,'different_shape_rejected':bool(executar({'original':x.tolist(),'reconstruida':y[:4].tolist()}).get('erro'))},'actual CIS source pure pixel difference; consumer unchanged; automation/image studio blocked')
def do13():
 ns={'np':np};p=BASE/'L2-17-criticos-refazer'/'criticos-source.py'
 for n in ast.parse(p.read_text(encoding='utf-8-sig')).body:
  if isinstance(n,ast.FunctionDef) and n.name=='c_duracao':exec(compile(ast.Module(body=[n],type_ignores=[]),'selected','exec'),ns)
 a=ns['c_duracao']({'dur':3},{'dur':3},{});b=ns['c_duracao']({'dur':5},{'dur':3},{})
 save('13',{'duration_identity':a[0]==1,'duration_diff':b[0]==0},'actual VID&A pure duration critic, no real media/generation, inherited blockers')
def do14_15():
 p=BASE/'L2-11-ritmo-sintetico'/'perfil'/'motores'/'ritmo-da-fala'/'0.1.0';sys.path.insert(0,str(p))
 from orfeu_sinal import describe
 from sinal_entonacao import frases
 t=np.arange(16000)/16000;x=.25*np.sin(2*np.pi*220*t)
 d=describe(x);save('14',{'rms':abs(d['rms']-.25/math.sqrt(2))<1e-5,'duration':d['duracao']==1},'actual ORFEU synthetic non-speech tone metrics; no model or musical generation')
 x[:3200]=0;x[-3200:]=0;f,en,f0=frases(x)
 save('15',{'one_pulse':len(f)==1,'timing':abs(f[0][0]*.01-.2)<.05 and abs(f[0][1]*.01-.8)<.05},'actual HEM technical energy timing of synthetic tone, no human voice/hypnosis/therapy or cloning; actual voice blocked')
if __name__=='__main__':do02();do13();do14_15()
