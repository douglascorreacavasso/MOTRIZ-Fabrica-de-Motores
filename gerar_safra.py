from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/safra.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(rain=0)
b=dict(moisture=0)
c=dict(a,**b)
d=dict(stage=.5)
e=dict(heat=0)
f=dict(d,**e)
rows=[
 ('rainfall','Chuva por canteiro','Aporte de água.',[],[(a,dict(added=0)),(dict(rain=1),dict(added=2))]),
 ('soil','Umidade retida','Reserva do solo.',[],[(b,dict(held=0)),(dict(moisture=.5),dict(held=1))]),
 ('irrigation','Supermotor Irrigação da horta','Combina umidade e chuva, limitando saturação.',['rainfall','soil'],[(c,dict(water=0,grows=False)),(dict(c,rain=1,moisture=1),dict(water=2,grows=True))]),
 ('ripening','Estágio de cultivo','Converte o ciclo em etapas de jogo.',[],[(d,dict(steps=2)),(dict(stage=1),dict(steps=4))]),
 ('dryHeat','Secagem diária','Perda de umidade por calor.',[],[(e,dict(loss=1)),(dict(heat=1),dict(loss=2))]),
 ('season','Supermotor Ciclo da horta','Calcula o estágio e a perda diária para a simulação.',['ripening','dryHeat'],[(f,dict(steps=2,loss=1)),(dict(f,stage=1,heat=1),dict(steps=4,loss=2))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-safra-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='safra',tipo='supermotor' if key in ('irrigation','season') else 'motor',sequencia=names))
Path('dados/player_safra.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
