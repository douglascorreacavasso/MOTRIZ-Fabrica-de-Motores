"""Receitas de marketing V1: evidência anotada, estrutura abstrata e fatos próprios.
Não coleta páginas, não copia anúncios e não infere sucesso comercial."""
import hashlib
import json
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

TECNICAS={
    "demonstração": ("demonstracao",["apresentar produto","demonstrar fato confirmado","chamada para ação"]),
    "faq": ("faq",["pergunta sobre atributo confirmado","resposta factual","chamada para ação"]),
    "oferta": ("oferta",["apresentar produto","informar condição comercial confirmada","chamada para ação"]),
    "educativo": ("educativo",["introduzir necessidade","explicar fato confirmado","chamada para ação"]),
    "comparação": ("comparacao",["declarar critério","apresentar dados equivalentes verificados","chamada para ação"]),
}
def canonical_url(value):
    if not isinstance(value,str) or len(value)>2048:raise ValueError("URL inválida.")
    p=urlsplit(value.strip())
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:
        raise ValueError("Use fonte HTTP(S) sem credenciais.")
    # Fragmento e identificadores de campanhas não constituem nova evidência.
    query=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith("utm_") and k.lower() not in ("fbclid","gclid")]
    host=p.hostname.lower()
    if ":" in host:host="["+host+"]"
    if p.port and p.port!=(443 if p.scheme=="https" else 80):host+=":"+str(p.port)
    return urlunsplit((p.scheme,host,p.path or "/",urlencode(sorted(query)), ""))

def texto(d,key,limite):
    v=d.get(key)
    if not isinstance(v,str) or not v.strip() or len(v)>limite:
        raise ValueError("Campo inválido: "+key)
    return v.strip()

def pesquisar(d):
    if not isinstance(d,dict) or d.get("tipo")!="pesquisa_estrategica":
        raise ValueError("Tipo de solicitação inválido.")
    produto=d.get("produto")
    if not isinstance(produto,dict):raise ValueError("Informe os fatos do produto.")
    fatos=produto.get("fatos")
    if not isinstance(fatos,list) or not 1<=len(fatos)<=20:
        raise ValueError("Informe de 1 a 20 fatos confirmados.")
    fatos=[texto({"f":v},"f",300) for v in fatos]
    p={"id":texto(produto,"id",128),"revisao":texto(produto,"revisao",128),
       "nome":texto(produto,"nome",160),"fatos":fatos,"cta":texto(produto,"cta",160)}
    refs=d.get("referencias")
    if not isinstance(refs,list) or not 1<=len(refs)<=500:raise ValueError("Informe 1 a 500 referências anotadas.")
    grupos={k:set() for k in TECNICAS}
    for ref in refs:
        if not isinstance(ref,dict):raise ValueError("Referência inválida.")
        url=canonical_url(ref.get("url"))
        ts=ref.get("tecnicas")
        if not isinstance(ts,list) or not 1<=len(ts)<=10:raise ValueError("Técnicas inválidas.")
        for t in ts:
            if not isinstance(t,str) or t.strip().casefold() not in TECNICAS:raise ValueError("Técnica não cadastrada.")
            grupos[t.strip().casefold()].add(url)
    receitas=[]
    for t,urls in grupos.items():
        if not urls:continue
        slug,steps=TECNICAS[t]
        # Comparação exige dados adicionais; oferta exige condição confirmada.
        restricoes=["Não copiar texto ou arte da referência.","Revisar os fatos antes da divulgação."]
        if slug=="comparacao":restricoes.append("Comparação requer critérios e dados equivalentes; não gerar superioridade.")
        if slug=="oferta":restricoes.append("Não inventar preço, desconto ou prazo.")
        receitas.append({"id":slug,"versao":"1","tecnica":t,"etapas":steps,"fontes":sorted(urls),
                         "referencias_distintas":len(urls),"estado":"hipotese","restricoes":restricoes})
    receitas.sort(key=lambda r:(-r["referencias_distintas"],r["id"]))
    payload={"tipo":"ResearchPack","schema_version":"1.0","produto":p,"receitas":receitas,
             "limite":"Referências anotadas pelo operador; frequência não prova eficácia. Sem coleta externa."}
    payload["pack_id"]=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return payload
