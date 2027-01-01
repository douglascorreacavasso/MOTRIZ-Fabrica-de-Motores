from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/orla.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(grain=0,flush=0)
b=dict(grain=0,fiber=0)
c=dict(a,fiber=1)
d=dict(blink=0,worry=0,effort=0)
e=dict(phase=0,worry=0)
f=dict(d,phase=0)
rows=[
 ('dermis','Pigmentação local','Varia tom e rugosidade por grão e rubor.',[],[(a,dict(tone=.91)),(dict(a,flush=1),dict(red=.12))]),
 ('weave9','Fibra de âmbar','Cruza fibra e grão para produzir relevo.',[],[(b,dict(relief=0)),(dict(b,fiber=1),dict(sheen=.22))]),
 ('relief9','Supermotor Relevo de superfície','Mistura altura e pigmentação por região.',['dermis','weave9'],[(c,dict(height=.7)),(dict(c,flush=1),dict(height=0))]),
 ('gaze9','Alerta orbital','Varia abertura e inclinação interna com preocupação e esforço.',[],[(d,dict(upper=1)),(dict(d,blink=1),dict(upper=0))]),
 ('follow9','Arrasto de mechas','Calcula impulso e retorno secundário.',[],[(e,dict(lean=0)),(dict(e,phase=.5),dict(lean=1))]),
 ('acting9','Supermotor Reação em grupo','Coordena movimento secundário e sobrancelha.',['gaze9','follow9'],[(f,dict(brow=0)),(dict(f,worry=1),dict(brow=.24))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-orla-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 for field in cases[0][0]:
  low,high=0,1
  check='isFinite'
  code+=f"  if(!Number.{check}(d.{field})||d.{field}<{low}||d.{field}>{high})throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='orla',tipo='supermotor' if key in ('relief9','acting9') else 'motor',sequencia=names))
Path('dados/player_orla.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
