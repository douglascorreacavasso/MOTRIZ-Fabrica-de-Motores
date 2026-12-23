from pathlib import Path
import shutil,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
P=ROOT/'perfil'/'motores'/'medidor-de-video'/'0.1.1';P.mkdir(parents=True,exist_ok=True)
V=BASE/'L2-13-medidor-video'/'perfil'/'motores'/'medidor-de-video'/'0.1.0'
T=BASE/'L2-03-track-numpy-011'/'perfil'/'motores'/'rastreio-de-objeto'/'0.1.1'
D={n:V/n for n in ('criticos_puros.py','motor.py')};D.update({n:T/n for n in ('rastreio3d.py','assignment_cpu.py')})
hashes={}
for n,a in D.items():shutil.copyfile(a,P/n);hashes[n]=hashlib.sha256(a.read_bytes()).hexdigest()
(ROOT/'source-manifest.json').write_text(json.dumps(hashes,indent=2))
c=json.loads((V/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.1';c['descricao']='Medidor de video anterior com associacao geometrica de caixas sinteticas executada sem SciPy. Nao usa camera ou reconhecimento.'
c['nota_versao']='Substitui apenas o solucionador opcional SciPy pela alternativa CPU validada; preserva metricas e reset no corte.'
c['dependencias']=['numpy']
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')

