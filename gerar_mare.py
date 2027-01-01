from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/mare.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(state=0,bit=2,need=1)
b=dict(state=1,bit=2)
c=dict(state=0,needs=[0,1,2],goal=4)
d=dict(c,requests=0)
rows=[
 ('available','Pré-requisito','Calcula as condições ausentes e impede repetição.',[],[(a,dict(missing=1)),(dict(a,state=1),dict(ready=True))]),
 ('grant','Aquisição','Registra o item sem apagar descobertas.',[],[(b,dict(next=3)),(dict(b,state=2),dict(next=2))]),
 ('discovery','Supermotor Descoberta','Valida e concede uma descoberta em uma transição.',['available','grant'],[(a,dict(next=0)),(dict(a,state=1),dict(next=3))]),
 ('routes','Rotas narrativas','Percorre estados em largura e busca uma rota mínima até o objetivo.',[],[(c,dict(solvable=True,states=4)),(dict(c,needs=[2,1,2]),dict(solvable=False))]),
 ('hintLevel','Nível da pista','Graduar de orientação indireta a instrução explícita.',[],[(dict(requests=0),dict(level=0)),(dict(requests=4),dict(level=2))]),
 ('guide','Supermotor Guia','Seleciona o próximo passo possível e o grau de ajuda.',['routes','hintLevel'],[(d,dict(action=0,steps=3)),(dict(d,state=1),dict(action=1,steps=2))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-mare-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 fields=[k for k in cases[0][0] if k!='needs']
 code+="  const valid=x=>Number.isInteger(x)&&x>=0&&x<4096;\n"
 code+="  if(!"+json.dumps(fields)+".every(k=>valid(d[k])))throw Error();\n"
 if 'bit' in fields:code+="  if(!d.bit||(d.bit&(d.bit-1)))throw Error();\n"
 if 'goal' in fields:code+="  if(!Array.isArray(d.needs)||!d.needs.length||d.needs.length>10||!d.needs.every(valid)||!d.goal)throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='mare',tipo='supermotor' if key in ('discovery','guide') else 'motor',sequencia=names))
Path('dados/player_mare.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
