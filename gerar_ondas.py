from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/ondas.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
shot=dict(x=100,y=310,dx=400,dy=0,r=5)
base=dict(x=300,y=310,dx=0,dy=0,r=4,shots=[shot],range=45,phase=1,life=3,charge=94,immune=False)
side=dict(base,shots=[dict(shot,y=325)])
clear=dict(base,shots=[])
blocked=dict(base,shots=[dict(shot,x=300)])
rows=[
 ('sweep','Varredura relativa','Testa o segmento relativo dos dois corpos para impedir atravessamento entre quadros.',[],[(base,dict(hits=[0],near=[])),(side,dict(hits=[],near=[0])),(clear,dict(hits=[]))]),
 ('capacitor','Capacitor de passagem','Converte rasantes inéditos em carga limitada e cancela o bônus em caso de impacto.',[],[(dict(charge=94,hits=[],near=[0]),dict(ready=True)),(dict(charge=0,hits=[1],near=[0]),dict(gained=0))]),
 ('exits','Rotas de evasão','Testa dezesseis direções e repouso contra as trajetórias previstas e limites da arena.',['sweep'],[(blocked,dict(safe=[])),(dict(clear,range=0),dict(safe=[dict(dx=0,dy=0,graze=0)]*17))]),
 ('tempo','Cadência de cerco','Ajusta intervalo, densidade e velocidade à pressão local, fase e vida.',[],[(dict(count=0,life=1,phase=0),dict(thin=True,speed=101)),(dict(count=17,life=3,phase=2),dict(thin=False,speed=191))]),
 ('aegis','Supermotor Égide','Integra colisão contínua, rasantes e imunidade com teto de um dano por passo.',['sweep','capacitor'],[(base,dict(damage=1,charge=94)),(side,dict(damage=0,ready=True)),(dict(base,immune=True),dict(damage=0))]),
 ('lighthouse','Supermotor Farol','Projeta rotas, regula a próxima onda e recomenda uma direção com poucos rasantes.',['sweep','exits','tempo'],[(blocked,dict(count=0,thin=True)),(clear,dict(count=17,thin=False))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-ondas-'+key
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
  const num=x=>Number.isFinite(x)&&Math.abs(x)<=1e6;
  const body=b=>[b.x,b.y,b.dx,b.dy,b.r].every(num)&&b.r>=0;
  if(!d||typeof d!=='object')throw Error();
"""
 if 'sweep' in names:code+="  if(!body(d)||!Array.isArray(d.shots)||d.shots.length>2048||!d.shots.every(body))throw Error();\n"
 if key=='capacitor':code+="  if(!Array.isArray(d.hits)||!Array.isArray(d.near))throw Error();\n"
 if 'capacitor' in names:code+="  if(!num(d.charge)||d.charge<0||d.charge>100)throw Error();\n"
 if 'exits' in names:code+="  if(!num(d.range)||d.range<0)throw Error();\n"
 if 'tempo' in names:code+="  if(![0,1,2].includes(d.phase)||!num(d.life)||d.life<1)throw Error();\n"
 if key=='tempo':code+="  if(!Number.isInteger(d.count)||d.count<0||d.count>17)throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='ondas',tipo='supermotor' if key in ('aegis','lighthouse') else 'motor',sequencia=names))
Path('dados/player_ondas.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
