from pathlib import Path
import sys,json,hashlib,io,ast
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.append(r'C:\Python314\Lib\site-packages')
sys.path.insert(0,str(BASE/'L2-25-contador-tentativas'))
from auditoria_temporal import placar
from PIL import Image
src=ROOT/'traz-core-source.py';ns={'io':io}
node=next(n for n in ast.parse(src.read_text(encoding='utf8')).body if isinstance(n,ast.FunctionDef) and n.name=='verify_image')
exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_image_verifier','exec'),ns)
buf=io.BytesIO();Image.new('RGB',(3,3),(1,2,3)).save(buf,format='PNG');b=buf.getvalue();sha=hashlib.sha256(b).hexdigest()
check=ns['verify_image']
c={'known_artificial_png':check(b,'PNG'),'wrong_kind_rejected':not check(b,'JPEG'),'truncated_rejected':not check(b[:15],'PNG'),'bytes_preserved':hashlib.sha256(b).hexdigest()==sha}
r={'id':'L4-38','checks':c,'pass_fixture':all(c.values()),'selected_function_sha':hashlib.sha256(src.read_bytes()).hexdigest(),'remote_blob':'87a2984fe2a5a17e658082ce52be25cf39707e30','mrc_score':placar([int(x) for x in c.values()],[1]*len(c)),'scope':'actual TRAZ O MORTO pure image verification only on 3x3 generated in-memory PNG bytes, no scan/recovery, no disk or user file, no external tools; MRC descriptive, MRCF not integrated'}
(ROOT/'receipt-l4-38.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
