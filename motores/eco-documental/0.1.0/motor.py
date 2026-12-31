"""ECO DOCUMENTAL: compara texto e estrutura declarados sem acessar arquivos."""
import hashlib,json,re,unicodedata
TOKEN=re.compile(r"\w+|[^\w\s]",re.UNICODE)
def normal(t):return " ".join(unicodedata.normalize("NFKC",t).casefold().split())
def sha(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()
def ler(d):
    if not isinstance(d,dict):raise ValueError("documento precisa ser objeto")
    secs=d.get("secoes")
    if not isinstance(secs,list) or not 1<=len(secs)<=512:raise ValueError("1–512 seções")
    if not isinstance(d.get("extracao_completa"),bool):raise ValueError("declarar extracao_completa")
    norm=[];total=0
    for s in secs:
        if not isinstance(s,dict) or not isinstance(s.get("titulo"),str) or len(s["titulo"])>1000 or not isinstance(s.get("texto"),str):
            raise ValueError("seção inválida")
        total+=len(s["titulo"])+len(s["texto"])
        if total>500000:raise ValueError("limite de 500 mil caracteres")
        norm.append((normal(s["titulo"]),normal(s["texto"])))
    token=[TOKEN.findall(x[1]) for x in norm]
    nt=sum(map(len,token))
    if nt>100000:raise ValueError("limite de 100 mil tokens")
    return norm,token,nt,d["extracao_completa"]
def shingles(token):
    q=set()
    for sec in token:
        if len(sec)<3:
            if sec:q.add(("short",*sec))
        else:
            q.update(tuple(sec[i:i+3]) for i in range(len(sec)-2))
    return q
def calcular(e):
    a,ta,na,ca=ler(e.get("doc_a"));b,tb,nb,cb=ler(e.get("doc_b"))
    ha=sha(json.dumps(a,ensure_ascii=False,separators=(",",":")));hb=sha(json.dumps(b,ensure_ascii=False,separators=(",",":")))
    hda=[x[0] for x in a];hdb=[x[0] for x in b]
    sa,sb=shingles(ta),shingles(tb);inter=len(sa&sb);uniao=len(sa|sb)
    j=inter/uniao if uniao else None
    coa=inter/len(sa) if sa else None;cob=inter/len(sb) if sb else None
    avisos=[]
    if not ca or not cb:avisos.append("extracao_incompleta_declarada")
    if min(na,nb)<10:avisos.append("texto_curto")
    if not sa or not sb:avisos.append("texto_vazio")
    if min(na,nb)<10 or not sa or not sb:estado="evidencia_insuficiente"
    elif ha==hb:estado="conteudo_normalizado_declarado_igual" if ca and cb else "trecho_normalizado_declarado_igual"
    elif max(coa,cob)>=.8:estado="candidato_conteudo_parcial"
    else:estado="divergente_nesta_comparacao"
    def redond(v):return round(v,6) if v is not None else None
    return {"estado":estado,"sha256_normalizado_a":ha,"sha256_normalizado_b":hb,"titulos_ordenados_iguais":hda==hdb,"secoes_a":len(a),"secoes_b":len(b),"tokens_a":na,"tokens_b":nb,"jaccard_trigramas":redond(j),"cobertura_textual_a":redond(coa),"cobertura_textual_b":redond(cob),"avisos":avisos,"autoriza_exclusao":False,"equivalencia_integral_comprovada":False}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
