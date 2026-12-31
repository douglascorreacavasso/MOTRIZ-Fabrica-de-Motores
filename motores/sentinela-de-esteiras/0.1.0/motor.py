"""Verificação estática de plano multiesteiras; nunca chama motores ou comandos."""
import hashlib,json,re
from collections import defaultdict
ID=re.compile(r"[A-Za-z0-9_-]{1,80}")
HASH=re.compile(r"[0-9a-f]{64}")
TYPES={"numero","inteiro","texto","booleano","objeto","lista","lista_numeros","qualquer"}
def identificador(x):return isinstance(x,str) and ID.fullmatch(x) is not None
def hval(x):return isinstance(x,str) and HASH.fullmatch(x) is not None
def nint(x):return type(x) is int and 0<=x<=10**8
def portas(d):
    return isinstance(d,dict) and len(d)<=32 and all(identificador(k) and isinstance(v,str) and v in TYPES for k,v in d.items())
def tipo(orig,dest):return orig==dest or dest=="qualquer" or orig=="inteiro" and dest=="numero" or orig=="lista_numeros" and dest=="lista"
def hash_plano(p):
    return hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def verificar(e):
    p=e.get("plano");receb=e.get("evidencias",[])
    if not isinstance(p,dict) or set(p)!={"nos","conexoes","externas","limites"} or not isinstance(receb,list) or len(receb)>128:raise ValueError("plano ou evidências inválidos")
    nodes=p["nos"];edges=p["conexoes"];ext=p["externas"];lim=p["limites"]
    if not isinstance(nodes,list) or not 1<=len(nodes)<=128 or not isinstance(edges,list) or len(edges)>1024 or not isinstance(ext,dict) or len(ext)>64 or not isinstance(lim,dict) or set(lim)!={"ms","memoria_mb"} or not all(nint(v) for v in lim.values()):
        raise ValueError("estrutura ou limites inválidos")
    if any(not identificador(k) or not isinstance(v,dict) or set(v)!={"tipo","sha256"} or not isinstance(v["tipo"],str) or v["tipo"] not in TYPES or not hval(v["sha256"]) for k,v in ext.items()):raise ValueError("entradas externas inválidas")
    ns={};erros=[]
    campos={"id","esteira","motor","versao","entradas","saidas","recursos_exclusivos","custo_ms","memoria_mb","juncao"}
    for n in nodes:
        if not isinstance(n,dict) or set(n)!=campos or not all(identificador(n[x]) for x in ("id","esteira","motor")) or not isinstance(n["versao"],str) or not re.fullmatch(r"\d{1,8}\.\d{1,8}\.\d{1,8}",n["versao"]) or not portas(n["entradas"]) or not portas(n["saidas"]) or not isinstance(n["recursos_exclusivos"],list) or len(n["recursos_exclusivos"])>32 or not all(identificador(r) for r in n["recursos_exclusivos"]) or len(set(n["recursos_exclusivos"]))!=len(n["recursos_exclusivos"]) or not all(nint(n[k]) for k in ("custo_ms","memoria_mb")) or n["juncao"] not in ("nenhuma","todos"):
            raise ValueError("nó inválido")
        if n["id"] in ns:raise ValueError("nó duplicado")
        ns[n["id"]]=n
    deps={k:set() for k in ns};inps={k:{} for k in ns}
    for i,a in enumerate(edges):
        if not isinstance(a,dict) or set(a)!={"origem","saida","destino","entrada"} or (a["origem"]!="@entrada" and not identificador(a["origem"])) or not all(identificador(a[k]) for k in ("saida","destino","entrada")):
            erros.append({"codigo":"conexao_invalida","indice":i});continue
        ori,so,dst,en=[a[k] for k in ("origem","saida","destino","entrada")]
        if dst not in ns or en not in ns[dst]["entradas"] or ori==dst:
            erros.append({"codigo":"destino_invalido","indice":i});continue
        t=ext.get(so,{}).get("tipo") if ori=="@entrada" else ns.get(ori,{}).get("saidas",{}).get(so)
        if t is None:erros.append({"codigo":"origem_invalida","indice":i});continue
        if en in inps[dst]:
            erros.append({"codigo":"porta_destino_ocupada","indice":i});continue
        inps[dst][en]=(ori,so)
        if ori!="@entrada":deps[dst].add(ori)
        if not tipo(t,ns[dst]["entradas"][en]):erros.append({"codigo":"tipos_incompativeis","indice":i})
    for k,n in sorted(ns.items()):
        ausentes=sorted(set(n["entradas"])-set(inps[k]))
        if ausentes:erros.append({"codigo":"entradas_sem_vinculo","no":k,"portas":ausentes})
        rails={ns[a]["esteira"] for a in deps[k]}
        # Junção obrigatória quando portas dependem de duas ou mais esteiras distintas.
        if len(rails)>=2 and n["juncao"]!="todos":erros.append({"codigo":"juncao_implicita","no":k})
        if n["juncao"]=="todos" and len(rails)<2:erros.append({"codigo":"juncao_sem_multiplas_esteiras","no":k})
    ordem=[];feitos=set();ancestral={}
    while len(feitos)<len(ns):
        camada=sorted(k for k in ns if k not in feitos and deps[k]<=feitos)
        if not camada:erros.append({"codigo":"ciclo","nos":sorted(set(ns)-feitos)});break
        ordem.append(camada)
        for k in camada:
            ancestral[k]=set(deps[k])
            for d in deps[k]:ancestral[k]|=ancestral[d]
        feitos.update(camada)
    if len(feitos)==len(ns):
        keys=sorted(ns)
        for i,a in enumerate(keys):
            for b in keys[i+1:]:
                if a in ancestral[b] or b in ancestral[a]:continue
                compartilhados=sorted(set(ns[a]["recursos_exclusivos"])&set(ns[b]["recursos_exclusivos"]))
                if compartilhados:erros.append({"codigo":"conflito_exclusivo_sem_ordem","nos":[a,b],"recursos":compartilhados})
    custo=sum(n["custo_ms"] for n in nodes);mem=sum(n["memoria_mb"] for n in nodes)
    if custo>lim["ms"]:erros.append({"codigo":"limite_tempo_declarado_excedido"})
    if mem>lim["memoria_mb"]:erros.append({"codigo":"limite_memoria_conservador_excedido"})
    digest=hash_plano(p)
    ev={};problemas=[]
    for i,r in enumerate(receb):
        if not isinstance(r,dict) or set(r)!={"no","sha256_plano","entradas","saidas"} or not identificador(r["no"]) or r["no"] not in ns or not hval(r["sha256_plano"]) or not isinstance(r["entradas"],dict) or not isinstance(r["saidas"],dict):
            problemas.append({"codigo":"recibo_invalido","indice":i});continue
        k=r["no"]
        if k in ev:problemas.append({"codigo":"recibo_duplicado","no":k});continue
        if r["sha256_plano"]!=digest or set(r["entradas"])!=set(ns[k]["entradas"]) or set(r["saidas"])!=set(ns[k]["saidas"]) or not all(hval(v) for v in list(r["entradas"].values())+list(r["saidas"].values())):
            problemas.append({"codigo":"recibo_desvinculado_ou_incompleto","no":k});continue
        ev[k]=r
    conferidos=set()
    # Só compara recibos se a estrutura inteira for válida; não confere efetiva execução.
    if not erros:
        for camada in ordem:
            for k in camada:
                if k not in ev:continue
                if not deps[k]<=conferidos:
                    problemas.append({"codigo":"recibos_ancestrais_ausentes","no":k});continue
                esperado={en:(ext[so]["sha256"] if ori=="@entrada" else ev[ori]["saidas"][so]) for en,(ori,so) in inps[k].items()}
                if ev[k]["entradas"]!=esperado:problemas.append({"codigo":"hash_entrada_divergente","no":k});continue
                conferidos.add(k)
    return {"plano_valido":not erros,"erros_plano":erros,"sha256_plano":digest,"camadas_declaradas":ordem,"limites_declarados":{"tempo_serial_ms":custo,"memoria_soma_mb":mem},"recibos_consistentes_declarados":not erros and not problemas and len(conferidos)==len(ns),"problemas_recibos":problemas,"recibos_conferidos":sorted(conferidos),"recibos_pendentes":sorted(set(ns)-conferidos),"execucao_confirmada":False,"autoriza_execucao":False}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:
        e=entrada.get("dados",entrada)
        if not isinstance(e,dict):raise ValueError("dados inválidos")
        return verificar(e)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
