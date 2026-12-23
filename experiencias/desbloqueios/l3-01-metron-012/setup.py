from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
P=ROOT/'perfil'/'motores'/'metron'/'0.1.2';P.mkdir(parents=True,exist_ok=True)
sources={
'legacy_receipts.py':('L3-01-metron-candidato','metron','0.1.1','motor.py'),
'metron_base.py':('L3-01-metron-candidato','metron','0.1.1','metron_base.py'),
'p_num.py':('L3-01-metron-candidato','metron','0.1.1','p_num.py'),
'p_grafo.py':('L3-01-metron-candidato','metron','0.1.1','p_grafo.py'),
'audio_cpu.py':('L2-12-medidor-audio','medidor-de-audio','0.1.0','motor.py'),
'orfeu_sinal.py':('L2-12-medidor-audio','medidor-de-audio','0.1.0','orfeu_sinal.py'),
'video_cpu.py':('L2-13-medidor-video','medidor-de-video','0.1.0','motor.py'),
'criticos_puros.py':('L2-13-medidor-video','medidor-de-video','0.1.0','criticos_puros.py'),
'image_cpu.py':('L2-14-image-numpy-011','medidor-de-imagem','0.1.1','motor.py'),
'cis_math.py':('L2-14-image-numpy-011','medidor-de-imagem','0.1.1','cis_math.py'),
'numpy_fallback.py':('L2-14-image-numpy-011','medidor-de-imagem','0.1.1','numpy_fallback.py'),
'silhouette_cpu.py':('L2-15-3d-numpy-candidate','medidor-de-3d','0.1.0','motor.py'),
'projection_pure.py':('L2-15-3d-numpy-candidate','medidor-de-3d','0.1.0','projection_pure.py')}
hashes={}
for n,(r,s,v,f) in sources.items():
    a=BASE/r/'perfil'/'motores'/s/v/f
    shutil.copyfile(a,P/n);hashes[n]=hashlib.sha256(a.read_bytes()).hexdigest()
(ROOT/'source-manifest.json').write_text(json.dumps(hashes,indent=2))
a=BASE/'L3-01-metron-candidato'/'perfil'/'motores'/'metron'/'0.1.1'/'motor.json'
c=json.loads(a.read_text(encoding='utf8'));c['versao']='0.1.2';c['descricao']='METRON anterior e composicao real de quatro medidores CPU de fixtures sinteticas declaradas, sem captura ou homologacao.'
c['nota_versao']='Nucleo de execucao multimodal de escopo restrito; nao OCR/voz/colisao/metric registration.'
c['limites_honestos']=['Somente matrizes e sinais sinteticos declarados; sem reconhecimento, dispositivos ou arquivos.','Silhueta ortografica, nao metrologia nem colisao.','Video sem rastreamento nesta interface.']
c['exemplos'].append({'entrada':{'tipo':'multimodal_sintetico','dado':{}},'esperado':{'estado':'incompleto','homologado':False}})
c['limites']['ms_por_chamada']=5000
(P/'motor.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf8')

