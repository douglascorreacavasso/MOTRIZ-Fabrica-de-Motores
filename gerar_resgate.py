from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/resgate.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
ray=dict(x=0,z=0,yaw=0,range=20,walls=[[0,-6,1,1]],targets=[[0,-9,1],[0,-4,1]])
blocked=dict(ray,targets=[[0,-9,1]])
cargo=dict(bag=[[3,10],[2,15]],capacity=5,inside=True,ready=True,damage=False,hold=1.75,dt=.25,health=30,remaining=5)
heavy=dict(cargo,capacity=4)
rows=[
 ('cover','Anteparo','Calcula a distância até a primeira cobertura retangular em um plano.',[],[(ray,dict(stop=5)),(dict(ray,x=3),dict(stop=20))]),
 ('intercept','Interseção','Resolve o primeiro contato de um raio com discos móveis na arena.',[],[(ray,dict(hit=1,distance=3)),(dict(ray,x=2),dict(hit=-1))]),
 ('horizon','Supermotor Horizonte','Limita o teste de interseção ao trecho livre antes da primeira parede.',['cover','intercept'],[(ray,dict(hit=1,blocked=False)),(blocked,dict(hit=-1,blocked=True))]),
 ('payload','Lastro','Soma a massa e o valor dos itens e modula a velocidade pela ocupação.',[],[(cargo,dict(mass=5,spare=0)),(heavy,dict(over=True))]),
 ('windowTime','Janela contínua','Exige permanência sem dano, interrupção ou saída da área.',[],[(cargo,dict(complete=True)),(dict(cargo,damage=True),dict(hold=0))]),
 ('harbor','Supermotor Ancoradouro','Libera o saldo após validar peso, sobrevivência, prazo, contrato e permanência.',['payload','windowTime'],[(cargo,dict(bank=25)),(heavy,dict(bank=0)),(dict(cargo,remaining=-1),dict(bank=0)),(dict(cargo,health=0),dict(complete=False))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-resgate-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 code+="  const num=x=>Number.isFinite(x)&&Math.abs(x)<=100000; const list=(a,n)=>Array.isArray(a)&&a.length<=512&&a.every(v=>Array.isArray(v)&&v.length===n&&v.every(num));\n"
 if key in ('cover','intercept','horizon'):code+="  if(![d.x,d.z,d.yaw,d.range].every(num)||d.range<0)throw Error();\n"
 if 'cover' in names:code+="  if(!list(d.walls,4)||d.walls.some(w=>w[2]<=0||w[3]<=0))throw Error();\n"
 if 'intercept' in names:code+="  if(!list(d.targets,3)||d.targets.some(t=>t[2]<=0))throw Error();\n"
 if 'payload' in names:code+="  if(!list(d.bag,2)||d.bag.some(b=>b[0]<0||b[1]<0)||!num(d.capacity)||d.capacity<1)throw Error();\n"
 if 'windowTime' in names:code+="  if(![d.inside,d.ready,d.damage].every(x=>typeof x==='boolean')||![d.dt,d.hold].every(num)||d.dt<0||d.dt>1||d.hold<0||d.hold>2)throw Error();\n"
 if key=='harbor':code+="  if(![d.health,d.remaining].every(num))throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='resgate',tipo='supermotor' if key in ('horizon','harbor') else 'motor',sequencia=names))
Path('dados/player_resgate.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
