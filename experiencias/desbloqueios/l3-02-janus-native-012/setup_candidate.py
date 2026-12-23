from pathlib import Path
import json,shutil
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'janus'/'0.1.2';OLD=BASE/'L3-02-janus-candidato'/'perfil'/'motores'/'janus'/'0.1.1';VIS=BASE/'L4-01-native-olho-tela'/'perfil'/'motores'/'olho-de-tela'/'0.1.0'
for name in ('janus_base.py','p_caixa.py','p_txt.py'):shutil.copyfile(OLD/name,P/name)
shutil.copyfile(OLD/'motor.py',P/'janus_011.py')
for name in ('heat_cpu.py','contour_cpu.py','numpy_fallback.py','cis_math.py'):shutil.copyfile(VIS/name,P/name)
c=json.loads((OLD/'motor.json').read_text(encoding='utf8'));c['versao']='0.1.2';c['dependencias']=['numpy'];c['descricao']='JANUS legado e composição CPU de par RGB fornecido; não captura.'
# Original required list fields remain: new visual test supplies empty placeholder lists; wrapper derives boxes.
c['entradas'].append({'nome':'visual_pair','tipo':'objeto','obrigatorio':False,'descricao':'duas imagens RGB artificiais alinhadas'})
a=[[[200,200,200] if 4<=x<12 and 4<=y<12 else [0,0,0] for x in range(16)] for y in range(16)]
c['exemplos'].append({'entrada':{'original':[],'copia':[],'visual_pair':{'original':a,'copia':a}},'esperado':{'igual':True,'visual_review':False,'visual_state':'cpu_children_native_candidate','screen_capture':False}})
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
