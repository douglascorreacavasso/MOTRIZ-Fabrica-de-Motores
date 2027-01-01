from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/trinca.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(cover=0)
b=dict(power=.5)
c=dict(a,**b)
d=dict(workers=.5)
e=dict(stock=.5)
f=dict(d,**e)
rows=[
 ('ward','Cobertura do terreno','Fração de dano recebida.',[],[(a,dict(factor=1)),(dict(cover=1),dict(factor=.5))]),
 ('forceScale','Escala de ataque','Converte força em pontos.',[],[(b,dict(raw=10)),(dict(power=1),dict(raw=20))]),
 ('clash','Supermotor Impacto protegido','Aplica cobertura e arredonda o dano final.',['ward','forceScale'],[(c,dict(damage=10)),(dict(c,cover=1),dict(damage=5))]),
 ('harvest','Jornada de coleta','Produção por alocação normalizada.',[],[(d,dict(income=4)),(dict(workers=1),dict(income=8))]),
 ('supply','Inventário de vila','Converte estoque normalizado em unidades.',[],[(e,dict(available=100)),(dict(stock=0),dict(available=0))]),
 ('reserve','Supermotor Celeiro','Combina produção e limite do estoque.',['harvest','supply'],[(f,dict(total=104)),(dict(f,stock=1),dict(total=200))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-trinca-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='trinca',tipo='supermotor' if key in ('clash','reserve') else 'motor',sequencia=names))
Path('dados/player_trinca.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
