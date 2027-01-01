from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/sal.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(blink=0,pain=0,focus=0)
b=dict(pain=0,focus=0,joy=0)
c=dict(a,joy=0)
d=dict(phase=0)
e=dict(pain=1,guard=0)
f=dict(e,phase=0)
rows=[
 ('orbital','Órbita dinâmica','Abertura ocular e inclinação por esforço.',[],[(a,dict(open=1)),(dict(a,blink=1),dict(open=0))]),
 ('labial','Tensão de combate','Abertura labial, cantos e narinas.',[],[(b,dict(gap=0)),(dict(b,joy=1),dict(corner=1))]),
 ('mask3d','Supermotor Máscara 3D','Coordena olhos, boca, queixo e maçãs.',['orbital','labial'],[(c,dict(chin=0)),(dict(c,joy=1),dict(cheek=.004))]),
 ('lunge','Estocada','Prepara, avança e recupera a postura.',[],[(d,dict(reach=0)),(dict(d,phase=.17),dict(wind=1))]),
 ('recoil','Absorção','Amortece o recuo sob proteção.',[],[(e,dict(back=1)),(dict(e,guard=1),dict(brace=.45))]),
 ('duelPose','Supermotor Duelo','Combina torção, avanço e absorção.',['lunge','recoil'],[(f,dict(offset=-.24)),(dict(f,guard=1),dict(twist=.45))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-sal-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='sal',tipo='supermotor' if key in ('mask3d','duelPose') else 'motor',sequencia=names))
Path('dados/player_sal.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
