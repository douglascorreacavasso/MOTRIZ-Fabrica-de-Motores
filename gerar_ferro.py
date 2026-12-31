from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/ferro.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(cycle=0,pace=1)
b=dict(reach=0,height=.89)
c=dict(a,height=.83,offset=0)
d=dict(guard=9,dash=0,energy=16)
e=dict(dx=0,dz=1,yaw=0,range=1,arc=1)
f=dict(d,**e)
rows=[
 ('support','Apoio','Divide a passada em apoio linear e balanço com elevação suave.',[],[(a,dict(reach=.23)),(dict(a,pace=0),dict(lift=0))]),
 ('legIK','Joelho','Resolve dois segmentos de 445 mm com compensação do tornozelo.',[],[(b,dict(hip=0)),(dict(b,height=1),dict(limited=True))]),
 ('stride','Supermotor Passada','Compõe apoio, altura do quadril e alcance articular.',['support','legIK'],[(c,dict(limited=False)),(dict(c,height=1),dict(limited=True))]),
 ('timing','Janela de guarda','Distingue esquiva, aparo, bloqueio e quebra de guarda a 60 Hz.',[],[(d,dict(response='parry')),(dict(d,guard=10),dict(response='block'))]),
 ('arcHit','Setor de corte','Testa alcance e direção do ataque no chão.',[],[(e,dict(contact=True)),(dict(e,dz=-1),dict(contact=False))]),
 ('duel','Supermotor Riposta','Aplica defesa e custo de vigor apenas quando o golpe alcança o alvo.',['arcHit','timing'],[(f,dict(response='parry',cost=5)),(dict(f,dz=2),dict(response='miss',cost=0))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-ferro-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 fields=list(cases[0][0])
 code+="  if(!"+json.dumps(fields)+".every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();\n"
 for field,limit in dict(pace=1,height=2,range=100,arc=3.141593,dash=10000,energy=10000).items():
  if field in fields:code+=f"  if(d.{field}<0||d.{field}>{limit})throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='ferro',tipo='supermotor' if key in ('stride','duel') else 'motor',sequencia=names))
Path('dados/player_ferro.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
