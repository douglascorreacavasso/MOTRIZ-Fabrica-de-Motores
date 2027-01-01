from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/farol.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(distance=.4,reach=.4)
b=dict(progress=.5,armor=0)
c=dict(a,**b)
d=dict(phase=0)
e=dict(radius=0)
f=dict(d,**e)
rows=[
 ('watchRange','Vigia de raio','Confere alcance inclusive no limite.',[],[(a,dict(inside=True)),(dict(a,distance=.6),dict(inside=False))]),
 ('danger','Risco de travessia','Prioriza avanço com desempate por armadura.',[],[(b,dict(priority=.5)),(dict(b,armor=1),dict(priority=.51))]),
 ('sentry','Supermotor Vigia do farol','Ordena alvos dentro de alcance.',['watchRange','danger'],[(c,dict(score=.5)),(dict(c,distance=.9),dict(score=-1))]),
 ('parabola','Elevação do morteiro','Normaliza altura do projétil.',[],[(d,dict(height=0)),(dict(phase=.5),dict(height=1))]),
 ('blast','Queda radial','Calcula potência conforme afastamento do centro.',[],[(e,dict(power=1)),(dict(radius=.5),dict(power=.75))]),
 ('mortar','Supermotor Tiro de área','Combina arco e atenuação da explosão.',['parabola','blast'],[(f,dict(height=0,power=1)),(dict(phase=.5,radius=1),dict(height=1,power=0))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-farol-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 for field in cases[0][0]:
  low,high=0,1
  check='isFinite'
  code+=f"  if(!Number.{check}(d.{field})||d.{field}<{low}||d.{field}>{high})throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='farol',tipo='supermotor' if key in ('sentry','mortar') else 'motor',sequencia=names))
Path('dados/player_farol.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
