from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/ilha.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(tick=60,delay=30,duration=60,initial=20)
b=dict(x=3,z=4,radius=5)
c=dict(a,x=11,z=0)
rows=[
 ('closingRing','Cerco','Calcula raio e fase da zona segura com período inicial de espera.',[],[(a,dict(radius=10)),(dict(a,tick=0),dict(radius=20))]),
 ('exposure','Margem de segurança','Mede a distância assinada até o limite de uma área circular.',[],[(b,dict(outside=False)),(dict(b,x=5),dict(outside=True))]),
 ('storm','Supermotor Vendaval','Combina fechamento, margem e dano periódico a 60 Hz.',['closingRing','exposure'],[(c,dict(damage=4)),(dict(c,x=10),dict(damage=0))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-ilha-'+key.lower()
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
 code+="  if(['tick','delay','duration'].some(k=>k in d&&(!Number.isInteger(d[k])||d[k]<0))||d.duration===0||d.radius<0||d.initial<0)throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='ilha',tipo='supermotor' if key=='storm' else 'motor',sequencia=names))
Path('dados/player_ilha.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
