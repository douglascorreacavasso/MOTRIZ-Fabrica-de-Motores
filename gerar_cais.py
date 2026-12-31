from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/cais.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(x=0,y=0)
b=dict(h=.5,left=0,right=0,up=0,down=0,base=.8)
c=dict(a,base=.8)
d=dict(tick=10,wind=10,recover=12)
e=dict(prev=0,target=1,seconds=0,rate=19)
f=dict(d,**e)
rows=[
 ('twill','Sarja','Altura de fio com ligamento diagonal.',[],[(a,dict(height=.885)),(dict(a,x=8),dict(height=.82))]),
 ('finishThread','Acabamento','Converte altura e vizinhança em normal, rugosidade e tom.',[],[(b,dict(rough=204)),(dict(b,h=1),dict(tone=250))]),
 ('textile','Supermotor Tecelagem','Amostra a sarja periódica e calcula os três mapas.',['twill','finishThread'],[(c,dict(rough=182,tone=240)),(dict(c,x=8),dict(rough=186,tone=235))]),
 ('stroke','Extensão','Sincroniza preparação, impacto e retorno.',[],[(d,dict(impact=True)),(dict(d,tick=0),dict(extension=0))]),
 ('guardBlend','Transição','Suaviza postura em função do tempo.',[],[(e,dict(guard=0)),(dict(e,prev=1),dict(guard=1))]),
 ('boxing','Supermotor Manopla','Calcula ângulos de ombro e cotovelo no instante do golpe.',['stroke','guardBlend'],[(f,dict(impact=True,extension=1)),(dict(f,tick=0),dict(impact=False,extension=0))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-cais-'+key.lower()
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
 for field,limit in dict(x=99999,y=99999,h=1,left=1,right=1,up=1,down=1,base=1,prev=1,target=1,seconds=10,rate=100,tick=10000,wind=10000,recover=10000).items():
  if field in fields:code+=f"  if(d.{field}<0||d.{field}>{limit})throw Error();\n"
 if 'wind' in fields:code+="  if(d.wind<=0||d.recover<=0)throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='cais',tipo='supermotor' if key in ('textile','boxing') else 'motor',sequencia=names))
Path('dados/player_cais.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
