from pathlib import Path
import ast,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'
src=BASE/'L4-16-19-specific'/'formula-source.py';h=hashlib.sha256(src.read_bytes()).hexdigest();assert h=='05c8acfa32a58e23a97f1a7c42c7a74b6b998ca8bf962c05cd37088cd48b23cf'
t=src.read_text(encoding='utf-8-sig');tree=ast.parse(t);names={'names_ok','compile_expr','evaluate','within','metrics','split','_fit','discover'};assign={'FUN','OPS','NAME','MAX_ROWS'}
selected=[]
for n in tree.body:
    if isinstance(n,ast.FunctionDef) and n.name in names:selected.append(ast.get_source_segment(t,n))
    elif isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in assign:selected.append(ast.get_source_segment(t,n))
assert len(selected)==len(names)+len(assign)
(ROOT/'formula_discover.py').write_text('import ast,math,itertools,re,keyword\nimport numpy as np\n\n'+'\n\n'.join(selected)+'\n',encoding='utf8')
# Reuse actual HEUREKA source by exact previous pinned hashes. Do not run native/PySR/DoWhy.
H=BASE/'L1-05-heureka-candidato';expected=json.loads((H/'receipt-l1-05.json').read_text(encoding='utf8'))['source_hashes_lf']
for n,sha in expected.items():assert hashlib.sha256((H/'heureka'/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==sha
# Exact review adapter from the published and locally tested L5-31 candidate.
D=BASE/'L5-31-planner-exact-replay';pins=json.loads((D/'source-pins.json').read_text(encoding='utf8'))
for sl,files in pins.items():
    v={'diafragma':'0.1.0','metron':'0.1.2','integrador-das-quatro-fabricas':'0.1.0'}[sl]
    a=D/'perfil'/'motores'/sl/v;b=P/'motores'/sl/v;b.mkdir(parents=True,exist_ok=True)
    for n,sha in files.items():
        c=a/n;assert hashlib.sha256(c.read_bytes()).hexdigest()==sha;shutil.copyfile(c,b/n)
m={'formula_source':h,'formula_excerpt':hashlib.sha256((ROOT/'formula_discover.py').read_bytes()).hexdigest(),'heureka_v1_0_0':expected,'review_adapter_sha256':hashlib.sha256((D/'planner_review.py').read_bytes()).hexdigest(),'registered_source_pins':pins}
(ROOT/'source-manifest.json').write_text(json.dumps(m,indent=2),encoding='utf8')
