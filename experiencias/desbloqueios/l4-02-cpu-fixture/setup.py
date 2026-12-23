from pathlib import Path
import shutil,hashlib,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'olho-de-camera'/'0.1.0'
P.mkdir(parents=True,exist_ok=True)
D={
'heat_cpu.py':('L2-01-heat-numpy-011','mapa-de-calor-e-bordas','0.1.1','motor.py'),
'contour_cpu.py':('L2-04-contorno-numpy-011','contorno-de-objeto','0.1.1','motor.py'),
'tracker_cpu.py':('L2-03-track-numpy-011','rastreio-de-objeto','0.1.1','motor.py'),
'assignment_cpu.py':('L2-03-track-numpy-011','rastreio-de-objeto','0.1.1','assignment_cpu.py'),
'rastreio3d.py':('L2-03-track-numpy-011','rastreio-de-objeto','0.1.1','rastreio3d.py'),
'numpy_fallback.py':('L2-14-image-numpy-011','medidor-de-imagem','0.1.1','numpy_fallback.py')}
hashes={}
for n,(r,s,v,f) in D.items():
    a=BASE/r/'perfil'/'motores'/s/v/f;shutil.copyfile(a,P/n);hashes[n]=hashlib.sha256(a.read_bytes()).hexdigest()
(ROOT/'source-manifest.json').write_text(json.dumps(hashes,indent=2))
c={'nome':'Olho de Camera (fixture sintetica)','versao':'0.1.0','categoria':'visao','origem':'proprio','descricao':'Composicao CPU de tres filhos, formas artificiais geradas internamente. Nao captura camera, sonar ou pessoas.','entradas':[{'nome':'sequence','tipo':'lista','obrigatorio':True}],'saidas':[{'nome':'resultado','tipo':'objeto'}],'parametros':[],'linguagem':'Python','dependencias':['numpy'],'limites':{'ms_por_chamada':4000,'memoria_mb':256,'rede':False},'exemplos':[{'entrada':{'sequence':[[16,16,4],[18,16,4],None]},'esperado':{'ids':[[1],[1],[]],'camera_used':False,'sonar_state':'unsupported','homologado':False}},{'entrada':{'sequence':[None]},'esperado':{'ids':[[]],'camera_used':False,'homologado':False}}],'licenca':'propria do autor','nota_versao':'L4-02 candidato CPU do fixture geometrico, nao VOTRA GrabCut ou hardware.'}
(P/'motor.json').write_text(json.dumps(c,indent=2),encoding='utf8')
