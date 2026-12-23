from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
OLD=BASE/'L2-14-medidor-imagem'/'perfil'/'motores'/'medidor-de-imagem'/'0.1.0'
P=ROOT/'perfil'/'motores'/'medidor-de-imagem'/'0.1.1'
# Exact pure functions selected, source unmodified. No cv2/PIL module import.
chunks=['import numpy as np\n']
for file,names in [('comparar_capturas.py',{'_medir'}),('cis_cor_texto.py',{'ciede2000','_dice'})]:
    text=(OLD/file).read_text(encoding='utf8')
    for n in ast.parse(text).body:
        if isinstance(n,ast.FunctionDef) and n.name in names:chunks.append(ast.get_source_segment(text,n))
(P/'cis_math.py').write_text('\n\n'.join(chunks)+'\n',encoding='utf8')
src=(OLD/'motor.py').read_text(encoding='utf8')
src=src.replace('from comparar_capturas import _medir\nfrom cis_cor_texto import _lab,ciede2000,_dice\nfrom nitidez3d import sharpness','from cis_math import _medir,ciede2000,_dice\nfrom numpy_fallback import rgb_lab,sharpness').replace('ciede2000(_lab(a[:,:,::-1]),_lab(b[:,:,::-1]))','ciede2000(rgb_lab(a),rgb_lab(b))')
assert 'from numpy_fallback' in src and '_lab(' not in src.replace('rgb_lab(','')
(P/'motor.py').write_text(src,encoding='utf8')
c=json.loads((OLD/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['dependencias']=['numpy'];c['descricao']+=' Alternativa NumPy sem OpenCV; tolerancias A/B documentadas.';c['nota_versao']='Candidato CPU guard-preserving, sem cv2; não homologação de imagens reais.'
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
