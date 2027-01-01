from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/revisao.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(side=0)
b=dict(opening=1,phase=.5)
c=dict(a,**b)
d=dict(phase=0)
e=dict(strike=0)
f=dict(d,**e)
rows=[
 ('lipArc','Arco do lábio','Espessuras em mm do centro à comissura.',[],[(a,dict(lower=10.3)),(dict(side=1),dict(upper=0,lower=0))]),
 ('syllable','Abertura silábica','Envelope contínuo de fala em mm.',[],[(b,dict(gap=11)),(dict(b,opening=0),dict(gap=0))]),
 ('mouthAction','Supermotor Articulação labial','Projeta a abertura no arco preservando as comissuras.',['lipArc','syllable'],[(c,dict(space=11,lower=10.3)),(dict(c,side=1),dict(space=0,upper=0))]),
 ('strideCurve','Percurso suave','Interpolação sem salto nas extremidades.',[],[(d,dict(distance=0)),(dict(phase=.5),dict(distance=.5))]),
 ('swordCurve','Arco do golpe','Intensidade do gesto de ataque.',[],[(e,dict(swing=0)),(dict(strike=.5),dict(swing=1))]),
 ('fieldAction','Supermotor Movimento de combate','Combina percurso e golpe em fases independentes.',['strideCurve','swordCurve'],[(f,dict(distance=0,swing=0)),(dict(phase=1,strike=.5),dict(distance=1,swing=1))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-revisao-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='revisao',tipo='supermotor' if key in ('mouthAction','fieldAction') else 'motor',sequencia=names))
Path('dados/player_revisao.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
