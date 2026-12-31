from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/vigia.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
base=dict(map=['.....','..#..','.....'],from_=5,to=9,face=[1,0],range=6,noise=4,alert=0,hidden=False,post=10,last=6,memory=0)
base['from']=base.pop('from_')
clear=dict(base,to=6,noise=0)
hidden=dict(clear,hidden=True)
loud=dict(base,noise=6)
rows=[
 ('sight','Facho','Interseção de células com o raio de visão e oclusão de cantos.',[],[(base,dict(visible=False)),(clear,dict(visible=True)),(dict(clear,face=[-1,0]),dict(visible=False))]),
 ('path','Passagem','Busca de menor caminho em quatro direções sem atravessar divisórias.',[],[(base,dict(distance=6)),(clear,dict(distance=1,step=6)),(dict(base,map=['..#..']*3),dict(distance=-1,step=5))]),
 ('echo','Reverberação','Alcance de ruído pelos corredores transitáveis.',['path'],[(base,dict(heard=False)),(loud,dict(heard=True))]),
 ('suspicion','Suspeita','Integra exposição, som, contato e recuperação por turno.',[],[(dict(base,visible=True,heard=False,close=False),dict(alert=54,caught=False)),(dict(base,visible=False,heard=False,close=True),dict(alert=100,caught=True))]),
 ('sentry','Supermotor Sentinela','Compõe visão, propagação e evidência acumulada.',['sight','path','echo','suspicion'],[(hidden,dict(alert=0)),(clear,dict(alert=54)),(loud,dict(alert=16))]),
 ('tracker','Supermotor Rastro','Seleciona entre investigação, memória e patrulha e calcula o próximo passo.',['sight','path','echo','suspicion','sentry'],[(base,dict(step=10,memory=0)),(loud,dict(target=9,memory=3)),(dict(base,memory=2),dict(step=6,memory=1))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-vigia-'+key
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
  const w=d.map[0].length;
  if(!Array.isArray(d.map)||d.map.length>48||w<2||w>48||!d.map.every(s=>typeof s==='string'&&s.length===w))throw Error();
  const cell=i=>Number.isInteger(i)&&i>=0&&i<w*d.map.length&&d.map[Math.floor(i/w)][i%w]!=='#';
  const num=x=>Number.isFinite(x)&&x>=0&&x<=100;
  if(!cell(d.from)||!cell(d.to))throw Error();
"""
 if 'sight' in names:code+="  if(!num(d.range)||!Array.isArray(d.face)||!['1,0','0,1','-1,0','0,-1'].includes(d.face.join(',')))throw Error();\n"
 if 'echo' in names:code+="  if(!num(d.noise))throw Error();\n"
 if 'suspicion' in names:code+="  if(!num(d.alert)||typeof d.hidden!=='boolean')throw Error();\n"
 if key=='suspicion':code+="  if(![d.visible,d.heard,d.close].every(v=>typeof v==='boolean'))throw Error();\n"
 if key=='tracker':code+="  if(!cell(d.post)||!cell(d.last)||!num(d.memory))throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='vigia',tipo='supermotor' if key in ('sentry','tracker') else 'motor',sequencia=names))
Path('dados/player_vigia.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
