from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/barcas.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(queue=.5)
b=dict(seats=.25)
c=dict(a,**b)
d=dict(sales=.5)
e=dict(cost=.25)
f=dict(d,**e)
rows=[
 ('waiting','Fila do cais','Demanda por travessia.',[],[(a,dict(n=50)),(dict(queue=1),dict(n=100))]),
 ('berths','Lotação das barcas','Capacidade disponível.',[],[(b,dict(n=3)),(dict(seats=1),dict(n=12))]),
 ('boarding','Supermotor Embarque insular','Embarca até o limite de lugares e conserva a fila.',['waiting','berths'],[(c,dict(boarded=3,left=47)),(dict(c,queue=0),dict(boarded=0,left=0))]),
 ('tickets','Bilhetes da frota','Receita por travessia.',[],[(d,dict(value=24)),(dict(sales=1),dict(value=48))]),
 ('sailing','Despesa de navegação','Custo operacional por linha.',[],[(e,dict(value=10)),(dict(cost=1),dict(value=40))]),
 ('margin','Supermotor Resultado da linha','Calcula o saldo operacional incluindo viagens deficitárias.',['tickets','sailing'],[(f,dict(net=14)),(dict(f,sales=0),dict(net=-10))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-barcas-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='barcas',tipo='supermotor' if key in ('boarding','margin') else 'motor',sequencia=names))
Path('dados/player_barcas.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
