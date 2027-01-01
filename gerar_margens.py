from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/margens.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
a=dict(mood=1,stress=0)
b=dict(sound=2,phase=.5)
c=dict(a,**b)
d=dict(time=0,actor=0,stress=0)
e=dict(elapsed=0,active=1,mood=1)
f=dict(d,**e)
rows=[
 ('affect','Tensão facial','Modula olhos, arco e sorriso por tensão e humor.',[],[(a,dict(cheek=1,smile=6)),(dict(a,mood=-1),dict(brow=6))]),
 ('viseme','Vogais e pausas','Projeta a abertura e o arredondamento por classe de letra.',[],[(b,dict(jaw=9)),(dict(b,sound=1),dict(jaw=0))]),
 ('acting','Supermotor Atuação','Coordena expressão, lábios e queixo.',['affect','viseme'],[(c,dict(jaw=9)),(dict(c,sound=0),dict(smile=6))]),
 ('attention','Atenção mútua','Desvia o olhar sob pressão e regula a respiração.',[],[(d,dict(gaze=2)),(dict(d,stress=1),dict(breath=0))]),
 ('impulse','Resposta corporal','Atrasa o aceno de quem escuta.',[],[(e,dict(nod=0)),(dict(e,active=0,elapsed=.2),dict(lean=0))]),
 ('blocking','Supermotor Contracena','Compõe inclinação, respiração e reações.',['attention','impulse'],[(f,dict(tilt=2)),(dict(f,mood=-1),dict(tilt=-2))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-margens-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 limits=dict(actor=[0,1],time=[0,1e8],elapsed=[0,1e8],active=[0,1],mood=[-1,1],stress=[0,1],sound=[0,5],phase=[0,1])
 for field in cases[0][0]:
  low,high=limits[field]
  check='isFinite' if field in ('time','elapsed','mood','stress','phase') else 'isInteger'
  code+=f"  if(!Number.{check}(d.{field})||d.{field}<{low}||d.{field}>{high})throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='margens',tipo='supermotor' if key in ('acting','blocking') else 'motor',sequencia=names))
Path('dados/player_margens.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
