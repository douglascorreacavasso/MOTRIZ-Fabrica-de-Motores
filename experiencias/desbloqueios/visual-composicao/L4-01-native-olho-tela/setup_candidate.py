from pathlib import Path
import shutil,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;P=ROOT/'perfil'/'motores'/'olho-de-tela'/'0.1.0'
D={
'heat_cpu.py':BASE/'L2-01-heat-numpy-011'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.1'/'motor.py',
'contour_cpu.py':BASE/'L2-04-contorno-numpy-011'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.1'/'motor.py',
'layers_cpu.py':BASE/'L2-07-layers-numpy-011'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.1'/'motor.py',
'image_cpu.py':BASE/'L2-14-image-numpy-011'/'perfil'/'motores'/'medidor-de-imagem'/'0.1.1'/'motor.py',
'numpy_fallback.py':BASE/'L2-14-image-numpy-011'/'perfil'/'motores'/'medidor-de-imagem'/'0.1.1'/'numpy_fallback.py',
'cis_math.py':BASE/'L2-14-image-numpy-011'/'perfil'/'motores'/'medidor-de-imagem'/'0.1.1'/'cis_math.py',
'seg_cpu.py':BASE/'L2-07-layers-numpy-011'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.1'/'seg_cpu.py',
'background_pure.py':BASE/'L2-07-layers-numpy-011'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.1'/'background_pure.py',
'dilation_cpu.py':BASE/'L2-07-layers-numpy-011'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.1'/'dilation_cpu.py'}
for k,v in D.items():shutil.copyfile(v,P/k)
a=[[[230,100,70] if 12<=x<20 and 12<=y<20 else [30,40,50] for x in range(32)] for y in range(32)]
blank=[[[0,0,0] for x in range(16)] for y in range(16)]
c={'nome':'Olho de Tela','versao':'0.1.0','categoria':'visao','origem':'proprio','descricao':'Composição CPU quatro filhos de evidência visual em RGB fornecido, não captura tela, sem semântica ou homologação','entradas':[{'nome':'imagem','tipo':'lista','obrigatorio':True}],'saidas':[{'nome':'resultado','tipo':'objeto'}],'parametros':[],'linguagem':'Python','dependencias':['numpy'],'limites':{'ms_por_chamada':5000,'memoria_mb':256,'rede':False},'exemplos':[{'entrada':{'imagem':a},'esperado':{'estado':'fixture_candidate','area':64,'layer_mask_area':64,'foreground_preserved':True,'screen_capture':False,'homologado':False}},{'entrada':{'imagem':blank},'esperado':{'estado':'abster','screen_capture':False}}],'licenca':'própria do autor','nota_versao':'L4-01 composição nativa de alternativas CPU, não captura nem produção.'}
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')
