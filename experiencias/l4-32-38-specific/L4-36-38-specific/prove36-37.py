from pathlib import Path
import sys,json,math,ast,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'L2-25-contador-tentativas')]
sys.path.append(r'C:\Python314\Lib\site-packages');sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from auditoria_temporal import placar
def save(i,c,scope,extra={}):
 r={'id':f'L4-{i}','checks':c,'pass_fixture':all(c.values()),'scope':scope,**extra};(ROOT/f'receipt-l4-{i}.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
def do36():
 ns={'math':math}
 p=BASE/'L3-13-kairos'/'astral-source.py'
 for n in ast.parse(p.read_text(encoding='utf-8-sig')).body:
  if isinstance(n,ast.FunctionDef) and n.name in ('juliano','jd_de'):exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_date','exec'),ns)
 a=ns['jd_de'](2000,1,1,0);b=ns['jd_de'](2000,1,1,6);c=ns['jd_de'](2000,1,2,0)
 save('36',{'quarter_day':b-a==.25,'one_day':c-a==1,'calendar_scope':ns['juliano'](1582,10,4) and not ns['juliano'](1582,10,15)},'ASTRAL pure calendar arithmetic only, prior KAIRÓS MRC/MRCF mathematical receipt, no personal data or astrology prediction')
def do37():
 p=BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0';sys.path.insert(0,str(p))
 from motor import executar
 a=np.zeros((64,64,3),np.uint8);a[12:36,18:38]=200
 r=executar({'imagem':a.tolist()})
 save('37',{'contour':r['estado']=='contorno_candidato','known_area':r['area']==480,'four_corners':len(r['nos'])>=4},'OCROTA/IRIS/SCAN3D contour actual on artificial rectangle only, MRCF curvature connection unverified, no manuscript reading/decipherment or hidden content')
do36();do37()
