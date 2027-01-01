from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/alameda.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(supply=.5)
b=dict(housing=1)
c=dict(a,**b)
d=dict(rain=.5)
e=dict(green=.25)
f=dict(d,**e)
rows=[
 ('taps','Rede de água','Unidades atendidas por abastecimento.',[],[(a,dict(water=30)),(dict(supply=1),dict(water=60))]),
 ('homes','Oferta residencial','Unidades de moradia construídas.',[],[(b,dict(beds=60)),(dict(housing=0),dict(beds=0))]),
 ('settlement','Supermotor Ocupação urbana','Limita a ocupação pela água e pelas moradias.',['taps','homes'],[(c,dict(capacity=30)),(dict(c,housing=.25),dict(capacity=15))]),
 ('runoff','Carga pluvial','Demanda de drenagem.',[],[(d,dict(load=30)),(dict(rain=1),dict(load=60))]),
 ('gardens','Jardins de chuva','Capacidade de retenção.',[],[(e,dict(absorbed=15)),(dict(green=0),dict(absorbed=0))]),
 ('drainage','Supermotor Drenagem urbana','Calcula o excedente após retenção em áreas verdes.',['runoff','gardens'],[(f,dict(excess=15)),(dict(f,green=1),dict(excess=0))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-alameda-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='alameda',tipo='supermotor' if key in ('settlement','drainage') else 'motor',sequencia=names))
Path('dados/player_alameda.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
