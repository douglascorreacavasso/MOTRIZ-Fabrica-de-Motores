from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/asa.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(x=-10,y=0,vx=20,vy=0)
b=dict(x=3,y=4,r=5)
c=dict(a,r=1)
rows=[
 ('closestStep','Aproximação','Calcula o instante de menor separação no intervalo de um passo.',[],[(a,dict(t=.5)),(dict(a,vx=0),dict(t=0))]),
 ('radiusCheck','Raio de contato','Verifica a distância quadrática até o centro do alvo.',[],[(b,dict(hit=True)),(dict(b,r=4),dict(hit=False))]),
 ('sweep','Supermotor Varredura','Detecta cruzamento entre projétil e alvo em movimento relativo.',['closestStep','radiusCheck'],[(c,dict(hit=True)),(dict(c,y=2),dict(hit=False))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-asa-'+key.lower()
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
 if 'r' in fields:code+="  if(d.r<0)throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='asa',tipo='supermotor' if key=='sweep' else 'motor',sequencia=names))
Path('dados/player_asa.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
