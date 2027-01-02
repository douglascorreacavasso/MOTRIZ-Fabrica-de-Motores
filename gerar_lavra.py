from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/lavra.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
rows=[
 ('rendimento','Rendimento da pedreira','Produção manual, picareta ou perfuratriz.',[],[(dict(tool=0),{'yield':1}),(dict(tool=.5),{'yield':3}),(dict(tool=1),{'yield':6})]),
 ('espaco','Espaço de mineração','Calcula as vagas disponíveis na mochila.',[],[(dict(stock=0),dict(free=16)),(dict(stock=1),dict(free=0))]),
 ('extracao','Supermotor Lavra assistida','Limita a extração pela capacidade de armazenamento.',['rendimento','espaco'],[(dict(tool=1,stock=0),dict(amount=6)),(dict(tool=1,stock=.875),dict(amount=2)),(dict(tool=0,stock=1),dict(amount=0))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-lavra-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='lavra',tipo='supermotor' if key in ('extracao',) else 'motor',sequencia=names))
Path('dados/player_lavra.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
