"""ARIADNE 0.1.1; independent public source metadata only."""
import baseline
from urllib.parse import urlsplit
import p_url
def executar(entrada,parametros=None):
 try:
  if not isinstance(entrada,dict): raise ValueError("entrada precisa ser objeto")
  items=entrada.get("itens"); edges=entrada.get("feito_de"); root=entrada.get("peca")
  if not isinstance(items,list) or not 1<=len(items)<=64 or not all(isinstance(i,dict) and isinstance(i.get("id"),str) and i["id"].strip() for i in items): raise ValueError("itens invalidos")
  ids=[i["id"] for i in items]
  if len(set(ids))!=len(ids): raise ValueError("id duplicado")
  out=baseline.executar(entrada,parametros)
  if "erro" in out:return out
  parents={b for a,b in edges}
  leaf=set(out["ordem"])-parents
  byurl={}
  for obj in items:
   k=obj["id"]
   if k not in leaf:continue
   lic=obj.get("licenca")
   if not isinstance(lic,str) or not lic.strip() or lic.strip().casefold() in {"unknown","desconhecida","nao informado","não informado","n/a","?"}:
    if lic:out["problemas"].append(k+": licenca nao declarada")
   u=obj.get("url")
   if isinstance(u,str):
    try:
     p=urlsplit(u)
     if any(c.isspace() or ord(c)<32 or ord(c)==127 for c in u):raise ValueError()
     port=p.port
     canon=p_url.canonical_url(u)
     if isinstance(lic,str) and lic.strip():byurl.setdefault(canon,set()).add(lic.strip().casefold())
    except (ValueError,TypeError):out["problemas"].append(k+": URL sintaticamente invalida")
  for u,ls in sorted(byurl.items()):
   if len(ls)>1:out["problemas"].append("declaracoes de licenca inconsistentes: "+u)
  out["problemas"]=list(dict.fromkeys(out["problemas"]))
  out["pode_publicar"]=not out["problemas"]
  return out
 except (ValueError,TypeError,KeyError) as exc:return {"erro":str(exc)}

