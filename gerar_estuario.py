from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/estuario.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(build=0)
b=dict(front=0)
c=dict(a,**b)
d=dict(depth=0)
e=dict(ratio=1,contrast=0)
f=dict(d,**e)
rows=[
 ('neckFit','Decote elíptico','Calcula raios em mm por porte.',[],[(a,dict(rx=76)),(dict(a,build=1),dict(rz=90))]),
 ('throatDrop','Desnível frontal','Baixa a borda junto à garganta.',[],[(b,dict(drop=0)),(dict(b,front=1),dict(drop=52))]),
 ('collarFit','Supermotor Folga cervical','Coordena largura e queda da gola em mm.',['neckFit','throatDrop'],[(c,dict(y=-136)),(dict(c,front=1),dict(y=-188))]),
 ('chinShade','Sombra submentoniana','Suaviza a luz sob a mandíbula.',[],[(d,dict(occlusion=0)),(dict(d,depth=1),dict(occlusion=.38))]),
 ('softLight','Luz bilateral','Adapta iluminação a estatísticas de retrato.',[],[(e,dict(fill=1.4)),(dict(e,ratio=0),dict(fill=0))]),
 ('portraitLight','Supermotor Retrato fotométrico','Combina luz bilateral com oclusão de proximidade.',['chinShade','softLight'],[(f,dict(gain=1)),(dict(f,depth=1),dict(gain=.62))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-estuario-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='estuario',tipo='supermotor' if key in ('collarFit','portraitLight') else 'motor',sequencia=names))
Path('dados/player_estuario.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
