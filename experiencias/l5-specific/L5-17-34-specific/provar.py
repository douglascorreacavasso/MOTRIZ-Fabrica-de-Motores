from pathlib import Path
import sys,json,hashlib,ast,io
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'deps-numpy-audit')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
def save(i,c,scope):
 r={'id':f'L5-{i}','checks':c,'pass_fixture':all(c.values()),'scope':scope,'consumer_modified':False};(ROOT/f'receipt-l5-{i}-specific.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
def do17():
 from segmentacao import analisar
 x=np.zeros((100,100),np.uint8);x[5:15,5:10]=1;x[20:30,10:15]=1;x[45:99,40:42]=1;x[2,90]=1
 before=hashlib.sha256(x.tobytes()).hexdigest();r=analisar(x,h_ref=10);classes=[q['tipo'] for q in r['componentes']]
 save('17',{'conservation':r['pixels_catalogados']==r['pixels_tinta']==int(x.sum()),'two_glyph_candidates':classes.count('texto_candidato')==2,'structure_and_speck':classes.count('estrutura')==1 and classes.count('micro')==1,'input_unchanged':hashlib.sha256(x.tobytes()).hexdigest()==before},'actual ESCRIBA segmentation on artificial marks, no book/page data, OCR or translation; app and model untouched')
def do31():
 sys.path.insert(0,str(BASE/'fonte-motriz-050'));from motriz import contrato as C
 p=BASE/'L2-22-tour-guiado'/'perfil'/'motores'/'tour-guiado'/'0.1.0';con=C.ler(str(p));r=C.rodar(str(p),[{'entrada':{'steps':['a','b'],'pos':0,'action':'next'},'parametros':{}}]);out=r['resultados'][0]
 save('31',{'contract':not C.validar(con),'native_candidate':out['ok'] and out['saida']['pos']==1 and not out['saida']['executed_action']},'actual MOTRIZ native pure candidate contract; no promotion, no autoconserto/creativity integration')
def do33():
 from PIL import Image
 ns={'io':io};p=BASE/'L4-36-38-specific'/'traz-core-source.py';n=next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='verify_image');exec(compile(ast.Module(body=[n],type_ignores=[]),'selected','exec'),ns)
 buf=io.BytesIO();Image.new('RGB',(4,4),(2,4,6)).save(buf,format='JPEG');a=buf.getvalue()
 save('33',{'synthetic_jpeg':ns['verify_image'](a,'JPEG'),'wrong_format':not ns['verify_image'](a,'PNG')},'TRAZ pure image verifier on generated in-memory image only; no disk scan/recovery, audio integration not authorized')
def do34():
 p=BASE/'L2-22-tour-guiado'/'perfil'/'motores'/'tour-guiado'/'0.1.0';sys.path.insert(0,str(p));from motor import executar
 r=executar({'steps':['synthetic exercise A','review'],'pos':0,'action':'next'})
 save('34',{'static_tour':r['pos']==1,'no_action':not r['executed_action']},'actual Tour candidate static neutral fixture, Neurobica prior artificial counts, no personal assessment or clinical recommendations')
for f in (do17,do31,do33,do34):f()
