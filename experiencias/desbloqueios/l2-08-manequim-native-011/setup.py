from pathlib import Path
import shutil,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'manequim-de-movimento'/'0.1.1';P.mkdir(parents=True,exist_ok=True)
V=BASE/'L2-08-manequim'/'perfil'/'motores'/'manequim-de-movimento'/'0.1.0'
T=BASE/'L2-03-track-numpy-011'/'perfil'/'motores'/'rastreio-de-objeto'/'0.1.1'
D={'motor.py':V/'motor.py','assignment_cpu.py':T/'assignment_cpu.py','rastreio3d.py':T/'rastreio3d.py'}
hashes={}
for n,a in D.items():shutil.copyfile(a,P/n);hashes[n]=hashlib.sha256(a.read_bytes()).hexdigest()
(ROOT/'source-manifest.json').write_text(json.dumps(hashes,indent=2))
c=json.loads((V/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['descricao']='Marcadores geometria virtual de eixo unico e ligacao planar; nao pose humana, sem camera, sem motor fisico.';c['dependencias']=['numpy'];c['nota_versao']='Substitui a dependencia SciPy pelo solucionador CPU validado; preserva contrato e abstencao.'
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
