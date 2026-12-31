from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/estandarte.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
flat=dict(pixels=[128]*4,width=2,strength=2,base=.5)
step=dict(flat,pixels=[0,255,0,255])
a=dict(x=1,y=2,role=1,hp=12,max=18,atk=14)
b=dict(a,x=2,role=0)
c=dict(a,x=3,role=2)
army=dict(self=a,allies=[a,b,c],foes=[c,b],defense=0)
pair=dict(army,allies=[a,b,b])
rows=[
 ('slope','Declive','Converte diferenças centrais de altura em normais tangentes RGBA.',[],[(flat,dict(normal={'0':128,'1':128,'2':255})),(step,dict(normal={'0':14}))]),
 ('grain','Grão','Estima rugosidade com desvio local e luminância.',[],[(flat,dict(mean=128)),(dict(flat,base=1),dict(mean=255))]),
 ('patina','Supermotor Pátina','Calcula normais e rugosidade com medição de relevo em cada material.',['slope','grain'],[(flat,dict(mean=128,relief=0)),(step,dict(relief=4))]),
 ('formation','Formação','Calcula diversidade e bônus de proteção dos combatentes vivos.',[],[(army,dict(power=4,armor=0)),(pair,dict(power=0,armor=3))]),
 ('priority','Prioridade','Pondera distância, função e fração de vida para escolher o alvo.',[],[(army,dict(target=1)),(dict(army,foes=[c]),dict(target=0))]),
 ('banner','Supermotor Estandarte','Combina composição, seleção de alvo e defesa para resolver um ataque.',['formation','priority'],[(army,dict(target=1,damage=14)),(pair,dict(damage=10)),(dict(pair,defense=90),dict(damage=1))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-estandarte-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 code+="  const num=x=>Number.isFinite(x)&&x>=0&&x<=10000;\n"
 if key in ('slope','grain','patina'):
  code+="  if(!Array.isArray(d.pixels)||!d.pixels.length||d.pixels.length>524288||!Number.isInteger(d.width)||d.width<2||d.pixels.length%d.width||!d.pixels.every(n=>num(n)&&n<=255))throw Error();\n"
  if 'slope' in names:code+="  if(!num(d.strength)||d.strength>8)throw Error();\n"
  if 'grain' in names:code+="  if(!num(d.base)||d.base>1)throw Error();\n"
 else:
  code+="  const unit=a=>[a.x,a.y,a.hp,a.max,a.atk].every(num)&&[0,1,2,3].includes(a.role)&&a.max>0&&a.hp>0&&a.hp<=a.max;const team=t=>Array.isArray(t)&&t.length&&t.length<=64&&t.every(unit);\n"
  if 'formation' in names:code+="  if(!team(d.allies))throw Error();\n"
  if 'priority' in names:code+="  if(!unit(d.self)||!team(d.foes))throw Error();\n"
  if key=='banner':code+="  if(!num(d.defense))throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='estandarte',tipo='supermotor' if key in ('patina','banner') else 'motor',sequencia=names))
Path('dados/player_estandarte.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
