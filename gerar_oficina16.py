from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/oficina16.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(busy=0)
b=dict(occupied=0)
c=dict(a,**b)
d=dict(deadline=.5)
e=dict(quota=.5)
f=dict(d,**e)
rows=[
 ('release','Liberação de peça','Conclui o processamento antes da saída.',[],[(a,dict(ready=True)),(dict(busy=1),dict(ready=False))]),
 ('vacancy','Vaga na esteira','Verifica a posição seguinte.',[],[(b,dict(free=True)),(dict(occupied=1),dict(free=False))]),
 ('transfer','Supermotor Transferência na doca','Bloqueia a saída antes de sobrepor peças.',['release','vacancy'],[(c,dict(move=True,blocked=False)),(dict(c,occupied=1),dict(move=False,blocked=True))]),
 ('windowSize','Janela de expedição','Prazo em pulsos.',[],[(d,dict(ticks=30)),(dict(deadline=1),dict(ticks=60))]),
 ('batch','Pedido da doca','Demanda de peças.',[],[(e,dict(count=5)),(dict(quota=1),dict(count=10))]),
 ('tempo','Supermotor Ritmo da doca','Intervalo médio necessário para cumprir o pedido.',['windowSize','batch'],[(f,dict(interval=6)),(dict(f,deadline=1),dict(interval=12))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-oficina16-'+key.lower()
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
 catalog.append(dict(slug=slug,pilar='oficina16',tipo='supermotor' if key in ('transfer','tempo') else 'motor',sequencia=names))
Path('dados/player_oficina16.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
