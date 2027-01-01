from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/palco.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(width=375,height=812,large=0)
b=dict(rgb=0)
c=dict(a,**b)
d=dict(reduced=0,load=0)
e=dict(seed=0,phase=0,radius=30)
f=dict(d,phase=.5,radius=30)
rows=[
 ('touchSize','Alvo tátil','Dimensiona ações a partir de tela e preferência.',[],[(a,dict(size=44)),(dict(a,large=1),dict(size=48))]),
 ('contrastInk','Contraste','Seleciona tinta clara ou escura pela luminância relativa.',[],[(b,dict(ink='#ffffff')),(dict(rgb=16777215),dict(ink='#000000'))]),
 ('consoleFit','Supermotor Painel','Calcula contraste, espaçamento e capacidade da faixa.',['touchSize','contrastInk'],[(c,dict(gap=6,size=44)),(dict(c,width=900),dict(gap=10))]),
 ('motionBudget','Orçamento de movimento','Limita partículas conforme carga e movimento reduzido.',[],[(d,dict(count=12)),(dict(d,reduced=1),dict(count=0))]),
 ('sparkPath','Trajetória de partícula','Integra dispersão radial, queda e opacidade.',[],[(e,dict(x=0)),(dict(e,phase=1),dict(alpha=0))]),
 ('feedbackBurst','Supermotor Resposta','Distribui trajetórias respeitando preferência e carga.',['motionBudget','sparkPath'],[(f,dict(count=12)),(dict(f,load=1),dict(count=3))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-palco-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 fields=list(cases[0][0])
 code+="  if(!"+json.dumps(fields)+".every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();\n"
 for field,limit in dict(width=50000,height=50000,large=1,rgb=16777215,reduced=1,load=1,phase=1,radius=4096,seed=4096).items():
  if field in fields:code+=f"  if(d.{field}<0||d.{field}>{limit})throw Error();\n"
 code+="  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='palco',tipo='supermotor' if key in ('consoleFit','feedbackBurst') else 'motor',sequencia=names))
Path('dados/player_palco.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
