from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/ramal.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(time=0,actor=0)
b=dict(elapsed=0,units=30)
c=dict(a,**b,mood=1)
d=dict(trust=2,delta=2)
e=dict(mask=1,add=2)
f=dict(d,**e,threshold=2,need=3)
rows=[
 ('blinkCycle','Olhar','Coordena as pálpebras e o desvio do olhar.',[],[(a,dict(lid=0)),(dict(a,time=1.57),dict(lid=1))]),
 ('articulation','Dicção visual','Alterna abertura e repouso da mandíbula durante uma fala escrita.',[],[(b,dict(speaking=True)),(dict(b,elapsed=4),dict(jaw=0,speaking=False))]),
 ('performancePose','Supermotor Expressão','Combina olhar, fala, respiração e inclinação emocional.',['blinkCycle','articulation'],[(c,dict(tilt=3)),(dict(c,mood=-1),dict(tilt=-3))]),
 ('affinity','Vínculo','Limita o saldo de confiança entre -3 e 3.',[],[(d,dict(trust=3)),(dict(d,delta=-2),dict(trust=0))]),
 ('testimony','Depoimento','Preserva indícios e detecta novidades.',[],[(e,dict(mask=3,newFacts=2)),(dict(e,add=1),dict(newFacts=0))]),
 ('consequence','Supermotor Consequência','Libera alternativas pela combinação de confiança e indícios.',['affinity','testimony'],[(f,dict(unlocked=True)),(dict(f,need=4),dict(unlocked=False))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-ramal-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 limits=dict(actor=[0,2],time=[0,1e8],elapsed=[0,1e8],units=[0,2000],mood=[-1,1],mask=[0,65535],add=[0,65535],need=[0,65535],trust=[-3,3],delta=[-6,6],threshold=[-3,3])
 for field in cases[0][0]:
  low,high=limits[field]
  check='isFinite' if field in ('time','elapsed','mood') else 'isInteger'
  code+=f"  if(!Number.{check}(d.{field})||d.{field}<{low}||d.{field}>{high})throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='ramal',tipo='supermotor' if key in ('performancePose','consequence') else 'motor',sequencia=names))
Path('dados/player_ramal.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
