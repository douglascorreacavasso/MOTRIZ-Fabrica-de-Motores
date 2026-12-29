"""INSPIRA: combinador de contratos de capacidade; nunca executa ações propostas."""
import hashlib,json,re
H=re.compile(r"^[0-9a-f]{64}$")
def _digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def _tokens(v,cap=64):
 if type(v) is not list or len(v)>cap or any(type(x) is not str or not 1<=len(x)<=100 for x in v) or len(v)!=len(set(v)):raise ValueError("lista de tipos/ids inválida")
 return frozenset(v)
def executar(entrada,parametros=None):
 try:
  if type(entrada) is not dict or set(entrada)!={'inicio','objetivo','operacoes','existentes','bloqueadas'}:raise ValueError("contrato de entrada")
  initial,goal=_tokens(entrada['inicio']),_tokens(entrada['objetivo'])
  if not goal or goal<=initial:raise ValueError("objetivo já atingido ou vazio")
  blocked=_tokens(entrada['bloqueadas']); prior=entrada['existentes']
  if type(prior) is not list or len(prior)>100:raise ValueError("histórico inválido")
  for x in prior:_tokens(x,8)
  seen={tuple(x) for x in prior}
  rows=entrada['operacoes']
  if type(rows) is not list or not 1<=len(rows)<=24:raise ValueError("catálogo inválido")
  ops={}
  for o in rows:
   if type(o) is not dict or set(o)!={'id','requer','produz','recibo','evidencia'}:raise ValueError("operação inválida")
   key=o['id'];_tokens([key])
   if key in ops or type(o['recibo']) is not str or not H.fullmatch(o['recibo']) or o['evidencia'] not in ('fixture','recibo_sintetico_conferido'):raise ValueError("identidade/evidência inválida")
   req,prod=_tokens(o['requer']),_tokens(o['produz'])
   if not prod:raise ValueError("saída sem tipo")
   ops[key]=(req,prod,o['recibo'],o['evidencia'])
  if not blocked<=set(ops):raise ValueError("bloqueios fora do catálogo")
  if any(not set(x)<=set(ops) for x in prior):raise ValueError("histórico fora do catálogo")
  p=parametros or {}; maxdepth=p.get('profundidade',6)
  if type(maxdepth) is not int or not 2<=maxdepth<=8:raise ValueError("profundidade inválida")
  # BFS determinístico. Caminhos estritamente crescentes; jamais repetir operação.
  def sufficient(seq):
   f=initial
   for k in seq:
    req,prod,_,_=ops[k]
    if not req<=f:return False
    f=f|prod
   return goal<=f
  frontier=[(initial,())]; out=[]; explored=0; truncated=False
  while frontier and len(out)<12:
   facts,path=frontier.pop(0);explored+=1
   if explored>4096:truncated=True;break
   if goal<=facts:
    if path not in seen and not any(sufficient(path[:i]+path[i+1:]) for i in range(len(path))):
     out.append({'passos':list(path),'evidencias':[ops[k][2] for k in path],'tipos_finais':sorted(facts),'id':_digest(path),'situacao':'candidata_nao_executada'})
    continue
   if len(path)>=maxdepth:continue
   for key,(req,prod,_,_) in sorted(ops.items()):
    if key not in blocked and key not in path and req<=facts and not prod<=facts:
     if len(frontier)>=4096:truncated=True;break
     frontier.append((facts|prod,path+(key,)))
  return {'candidatas':out,'total':len(out),'abstencao':not out,'exploradas':explored,'busca_limitada':truncated or bool(frontier),'execucao':False}
 except (ValueError,TypeError,KeyError) as exc:return {'erro':str(exc)}


