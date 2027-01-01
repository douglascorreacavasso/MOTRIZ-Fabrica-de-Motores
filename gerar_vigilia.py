from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/vigilia.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(blink=0,pain=0,alarm=0)
b=dict(pain=0,alarm=0,joy=1)
c=dict(a,joy=1)
d=dict(progress=0,danger=1)
e=dict(energy=1,ally=.4)
f=dict(d,**e)
rows=[
 ('lidArc','Arco palpebral','Coordena pálpebras superiores e inferiores em milímetros.',[],[(a,dict(top=6)),(dict(a,blink=1),dict(bottom=0))]),
 ('lipArc','Comissura móvel','Regula cantos e separação dos lábios.',[],[(b,dict(lift=5)),(dict(b,joy=0),dict(part=1))]),
 ('mimic','Supermotor Mímica orbital e labial','Coordena abertura, dobra, arco e boca.',['lidArc','lipArc'],[(c,dict(arch=0)),(dict(c,alarm=1),dict(arch=4))]),
 ('pulseZone','Alerta de zona','Calcula urgência pelo avanço da onda.',[],[(d,dict(urgent=False)),(dict(d,progress=.7),dict(urgent=True))]),
 ('aidChoice','Prioridade de resgate','Verifica saúde do aliado e reserva de energia.',[],[(e,dict(heal=True)),(dict(e,energy=.4),dict(heal=False))]),
 ('partyPlan','Supermotor Coordenação de dupla','Ordena esquiva, cura e ataque.',['pulseZone','aidChoice'],[(f,dict(cast=False)),(dict(f,progress=.9),dict(evade=True))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-vigilia-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='vigilia',tipo='supermotor' if key in ('mimic','partyPlan') else 'motor',sequencia=names))
Path('dados/player_vigilia.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
