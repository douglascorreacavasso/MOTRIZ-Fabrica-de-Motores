"""PROTEU 0.1.1; symbolic document recipes; never executes actions."""
import baseline
def executar(entrada,parametros=None):
 if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
 roles=entrada.get("papeis");new=entrada.get("novo");trans=entrada.get("traducao")
 if not isinstance(roles,list) or not isinstance(new,dict) or not isinstance(trans,dict) or not isinstance(entrada.get("demonstracoes"),list):return {"erro":"contrato incompleto ou tipos invalidos"}
 def stop(m):return {"transferiu":False,"motivo":m,"passos":[]}
 def value(s):return isinstance(s,str) and bool(s.strip()) and len(s)<=256 and not any(ord(c)<32 for c in s)
 if not isinstance(roles,list) or not roles or not all(value(x) for x in roles) or len(set(roles))!=len(roles):return stop("papeis invalidos")
 if not isinstance(new,dict) or set(new)!=set(roles) or not all(value(x) for x in new.values()) or len(set(new.values()))!=len(new):return stop("vinculos de destino invalidos")
 if not isinstance(trans,dict) or not all(value(k) and value(v) for k,v in trans.items()):return stop("mapeamento de destino invalido")
 # Native model retains the independent last demonstration; never refit on holdout.
 return baseline.executar(entrada,parametros)

