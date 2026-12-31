from pathlib import Path
import sys,json,time,re
sys.path.insert(0,str(Path.cwd()))
from motriz import provas
source=Path('dados/cronicas.js').read_text(encoding='utf8')
functions=dict(re.findall(r'function (\w+)(.*?\n\})',source,re.S))
dark=dict(rgb=[[0,0,0]]*4,width=2)
contrast=dict(rgb=[[0,0,0],[255,255,255]]*2,width=2)
base=dict(times=[31,10,27,44],claim=[0,2],order=[1,2,0,3],required=[1,2],answer=1,correct=1,mode=0)
wrong=dict(base,order=[0,1,2,3])
pair=dict(base,order=[2,0],mode=2)
rows=[
 ('spectrum','Janela tonal','Percentis de luminância e fração de extremos de uma imagem.',[],[(dark,dict(high=0,clipped=1)),(contrast,dict(high=255,low=0))]),
 ('textureField','Trama local','Energia média das diferenças RGB entre vizinhos horizontais e verticais.',[],[(dark,dict(detail=0)),(contrast,dict(detail=128))]),
 ('prism','Supermotor Prisma','Combina distribuição tonal e textura para dosar ganho, contraste e halo.',['spectrum','textureField'],[(dark,dict(gain=1.09,halo=.86)),(contrast,dict(halo=.35))]),
 ('sequence','Linha de tempo','Localiza inversões nas evidências e distingue sequências parciais.',[],[(base,dict(ordered=True,complete=True)),(wrong,dict(ordered=False,errors=[1]))]),
 ('counterproof','Contraprova','Exige ambos os documentos para contradizer uma afirmação de precedência.',[],[(pair,dict(contradiction=True)),(dict(pair,order=[1,0]),dict(contradiction=False,supported=False))]),
 ('verdict','Supermotor Acareação','Cruza cronologia, pares de prova e hipótese de acordo com o objetivo.',['sequence','counterproof'],[(base,dict(solved=True)),(dict(base,answer=0),dict(solved=False)),(dict(wrong,mode=1),dict(solved=False)),(pair,dict(solved=True)),(dict(pair,order=[2,0,3]),dict(solved=False))])]
catalog=[]
for key,name,desc,deps,cases in rows:
 slug='player-cronicas-'+key.lower()
 folder=Path('motores')/slug/'1.0.0'
 folder.mkdir(exist_ok=True,parents=True)
 names=deps+[key]
 code='\n'.join('function '+k+functions[k] for k in names)
 code+="""
export function executar({dados:d}={}){
 try{
"""
 if key in ('prism','spectrum','textureField'):
  code+="  if(!Array.isArray(d.rgb)||!d.rgb.length||d.rgb.length>65536||!d.rgb.every(v=>Array.isArray(v)&&v.length===3&&v.every(n=>Number.isFinite(n)&&n>=0&&n<=255)))throw Error();\n"
  if key!='spectrum':code+="  if(!Number.isInteger(d.width)||d.width<1||d.rgb.length%d.width)throw Error();\n"
 else:
  code+="  if(!Array.isArray(d.times)||d.times.length<2||d.times.length>256||!d.times.every(Number.isFinite)||new Set(d.times).size!==d.times.length)throw Error();\n  const valid=a=>Array.isArray(a)&&a.every(n=>Number.isInteger(n)&&n>=0&&n<d.times.length)&&new Set(a).size===a.length;\n  if(!valid(d.order))throw Error();\n"
  if key!='sequence':code+="  if(!valid(d.claim)||d.claim.length!==2)throw Error();\n"
  if key=='verdict':code+="  if(!valid(d.required)||!d.required.length||![d.mode,d.answer,d.correct].every(n=>[0,1,2].includes(n)))throw Error();\n"
 code+="  return "+key+"(d);\n }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}\n}\n"
 (folder/'motor.mjs').write_text(code,encoding='utf8')
 contract=dict(nome='PLAYER · '+name,versao='1.0.0',categoria='simulacao',origem='proprio',programa='PLAYER -  criar jogos',descricao=desc,entradas=[dict(nome='dados',tipo='objeto',obrigatorio=True)],saidas=[dict(nome=k,tipo='qualquer') for k in sorted(set().union(*(c.keys() for _,c in cases)))],parametros=[],dependencias=['node>=22.15'],limites=dict(ms_por_chamada=100,memoria_mb=256,rede=False),exemplos=[dict(entrada={'dados':d},esperado=e) for d,e in cases])
 (folder/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 proof=provas.rodar_provas(str(folder.resolve()))
 assert proof['aprovado'],proof
 proof['quando']=time.time()
 (folder/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 catalog.append(dict(slug=slug,pilar='cronicas',tipo='supermotor' if key in ('prism','verdict') else 'motor',sequencia=names))
Path('dados/player_cronicas.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
