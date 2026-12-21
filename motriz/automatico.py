"""Modo Automático: transforma uma descrição em texto e/ou um fluxograma num motor completo, do zero.
Gera código (motor.py), contrato (motor.json), exemplos de regressão, descrição, nome, ícone e paleta.
Usa e alimenta o grafo: as palavras da descrição ficam ligadas aos conceitos escolhidos, então o reconhecimento melhora com o uso."""
import re, json, os, unicodedata, time, random
from . import contrato as C, design as D
def norm(t): return unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
CHAVES = {"percepcao": "imagem foto camera visao pixel cor olhar enxergar segmentar mascara", "padroes": "padrao padroes repeticao acaso raro anomalia sequencia ciclo",
 "series": "serie historico tempo temporal tendencia media movel valores numeros grafico", "fisica": "fisica forca gravidade colisao velocidade massa",
 "movimento": "movimento animacao andar pose esqueleto", "evolucao": "evoluir evolucao geracao populacao mutacao genetico",
 "ciencia": "hipotese experimento ciencia prova refutar", "risco": "risco perda exposicao seguranca", "validacao": "testar teste validar erro regressao",
 "otimizacao": "otimizar melhor custo minimo maximo alocar restricao", "memoria": "memoria lembrar historico guardar aprender continuo",
 "texto": "texto palavra frase escrever documento ler", "audio": "som audio musica voz", "emocao": "emocao sentimento humor feliz triste",
 "comercio": "venda preco produto cliente loja estoque marketing", "material": "material resistencia peca impressao", "previsao": "prever previsao futuro imaginar projecao",
 "vida": "celula organismo criatura vida", "robotica": "robo braco garra motor servo", "conhecimento": "grafo conhecimento conceito relacao rede",
 "design": "design icone paleta cores logo visual", "classificacao": "classificar categoria rotulo limiar decidir separar", "energia": "energia bateria consumo",
 "tempo": "agenda horario data prazo"}
NOMES = {"padroes": ["ECO", "VESTÍGIO", "RASTRO"], "series": ["MARÉ", "COMPASSO", "VETOR"], "classificacao": ["LIMIAR", "CRIVO", "TRIAGEM"],
 "design": ["PRISMA", "MATIZ", "AQUARELA"], "otimizacao": ["NORTE", "ÁPICE", "ROTA"], "texto": ["VERBO", "TINTA", "LÉXICO"],
 "emocao": ["PULSO", "AFETO"], "previsao": ["AUGÚRIO", "VÉSPERA"], "memoria": ["ÂNCORA", "ARQUIVO"], "comercio": ["BALCÃO", "FEIRA"]}
# ---------- blocos de operação (o "código" que o modo automático sabe escrever) ----------
BLOCOS = {
 "entrada": dict(chaves="ler entrada receber dados carregar", parametros=[], codigo='''
def etapa_entrada(e, p):
    v = e.get("valores"); t = e.get("texto")
    if v is None and t is None: raise ValueError("informe 'valores' (lista de números) ou 'texto'")
    if v is not None:
        if not isinstance(v, list) or not v or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
            raise ValueError("'valores' precisa ser uma lista de números")
        e["valores"] = [float(x) for x in v]
    if t is not None and not isinstance(t, str): raise ValueError("'texto' precisa ser texto")
    return e'''),
 "filtrar": dict(chaves="filtrar limpar remover outlier ruido", parametros=[{"nome": "desvios_corte", "padrao": 3.0, "faixa": [1.0, 6.0], "efeito": "quantos desvios-padrão para considerar ponto fora da curva"}], codigo='''
def etapa_filtrar(e, p):
    v = e.get("valores") or []
    if len(v) > 2:
        m = sum(v)/len(v); dp = (sum((x-m)**2 for x in v)/len(v))**.5 or 1
        e["valores"] = [x for x in v if abs(x-m) <= p["desvios_corte"]*dp] or v
    return e'''),
 "normalizar": dict(chaves="normalizar escala padronizar", parametros=[], codigo='''
def etapa_normalizar(e, p):
    v = e.get("valores") or []
    if v:
        a, b = min(v), max(v); e["valores"] = [(x-a)/(b-a) if b > a else 0.0 for x in v]
    return e'''),
 "suavizar": dict(chaves="suavizar media movel alisar", parametros=[{"nome": "janela", "padrao": 3, "faixa": [1, 30], "efeito": "tamanho da média móvel"}], codigo='''
def etapa_suavizar(e, p):
    v = e.get("valores") or []; j = max(1, int(p["janela"]))
    e["valores"] = [sum(v[max(0,i-j+1):i+1])/len(v[max(0,i-j+1):i+1]) for i in range(len(v))]
    return e'''),
 "tendencia": dict(chaves="tendencia prever projecao proximo previsao inclinacao", parametros=[], codigo='''
def etapa_tendencia(e, p):
    v = e.get("valores") or []; n = len(v)
    if n >= 2:
        xm = (n-1)/2; ym = sum(v)/n
        inc = sum((i-xm)*(y-ym) for i, y in enumerate(v)) / (sum((i-xm)**2 for i in range(n)) or 1)
        e["resultado"]["inclinacao"] = round(inc, 6); e["resultado"]["proximo"] = round(ym + inc*(n-xm), 6)
    return e'''),
 "acaso": dict(chaves="acaso padrao significancia aleatorio permutacao chance", parametros=[{"nome": "permutacoes", "padrao": 200, "faixa": [50, 2000], "efeito": "quantas embaralhadas para comparar com o acaso"}], codigo='''
def etapa_acaso(e, p):
    import random
    v = e.get("valores") or []
    if len(v) < 4: e["resultado"]["p_valor"] = 1.0; return e
    def autocorr(s):
        m = sum(s)/len(s); d = sum((x-m)**2 for x in s) or 1
        return sum((s[i]-m)*(s[i+1]-m) for i in range(len(s)-1))/d
    real = autocorr(v); r = random.Random(7); maior = 0; s = v[:]
    for _ in range(int(p["permutacoes"])):
        r.shuffle(s); maior += autocorr(s) >= real
    e["resultado"]["autocorrelacao"] = round(real, 6); e["resultado"]["p_valor"] = round((maior+1)/(int(p["permutacoes"])+1), 6)
    e["resultado"]["padrao_real"] = e["resultado"]["p_valor"] < 0.05
    return e'''),
 "contar": dict(chaves="contar frequencia quantidade ocorrencias", parametros=[], codigo='''
def etapa_contar(e, p):
    itens = e.get("tokens") or e.get("valores") or []
    f = {}
    for x in itens: f[str(x)] = f.get(str(x), 0) + 1
    e["resultado"]["frequencias"] = dict(sorted(f.items(), key=lambda kv: -kv[1])[:20])
    return e'''),
 "estatistica": dict(chaves="estatistica media resumo desvio minimo maximo", parametros=[], codigo='''
def etapa_estatistica(e, p):
    v = e.get("valores") or []
    if v:
        m = sum(v)/len(v)
        e["resultado"].update(media=round(m, 6), minimo=min(v), maximo=max(v), desvio=round((sum((x-m)**2 for x in v)/len(v))**.5, 6), n=len(v))
    return e'''),
 "classificar": dict(chaves="classificar limiar decidir rotulo separar aprovar", parametros=[{"nome": "limiar", "padrao": 0.5, "faixa": [0.0, 1.0], "efeito": "ponto de corte entre as classes"}], codigo='''
def etapa_classificar(e, p):
    v = e.get("valores") or []
    base = e["resultado"].get("media", sum(v)/len(v) if v else 0)
    e["resultado"]["classe"] = "alto" if base >= p["limiar"] else "baixo"
    e["resultado"]["classes"] = ["alto" if x >= p["limiar"] else "baixo" for x in v]
    return e'''),
 "agrupar": dict(chaves="agrupar grupos cluster segmentar juntar", parametros=[{"nome": "grupos", "padrao": 2, "faixa": [1, 8], "efeito": "quantos grupos"}], codigo='''
def etapa_agrupar(e, p):
    v = sorted(e.get("valores") or []); k = max(1, min(int(p["grupos"]), len(v)))
    if not v: return e
    c = [v[int(i*(len(v)-1)/max(1,k-1))] for i in range(k)] if k > 1 else [sum(v)/len(v)]
    for _ in range(20):
        g = [[] for _ in c]
        for x in v: g[min(range(len(c)), key=lambda i: abs(x-c[i]))].append(x)
        c = [sum(z)/len(z) if z else c[i] for i, z in enumerate(g)]
    e["resultado"]["centros"] = [round(x, 6) for x in c]
    return e'''),
 "ordenar": dict(chaves="ordenar ranking classificar maiores menores top", parametros=[{"nome": "top", "padrao": 5, "faixa": [1, 50], "efeito": "quantos itens no ranking"}], codigo='''
def etapa_ordenar(e, p):
    v = e.get("valores") or []
    e["resultado"]["ranking"] = sorted(v, reverse=True)[:int(p["top"])]
    return e'''),
 "tokenizar": dict(chaves="texto palavras tokenizar frases dividir", parametros=[], codigo='''
def etapa_tokenizar(e, p):
    import re
    e["tokens"] = re.findall(r"[a-zà-ú0-9]+", (e.get("texto") or "").lower())
    e["resultado"]["palavras"] = len(e["tokens"])
    return e'''),
 "sentimento": dict(chaves="sentimento emocao humor positivo negativo", parametros=[{"nome": "peso_negativo", "padrao": 1.0, "faixa": [0.2, 3.0], "efeito": "força das palavras negativas"}], codigo='''
POS = set("bom boa otimo otima feliz alegre amor gostei excelente lindo forte ganho sucesso".split())
NEG = set("ruim pessimo triste raiva odio medo fraco perda erro problema dor".split())
def etapa_sentimento(e, p):
    t = e.get("tokens") or (e.get("texto") or "").lower().split()
    s = sum(w in POS for w in t) - p["peso_negativo"]*sum(w in NEG for w in t)
    e["resultado"]["sentimento"] = round(s/(len(t) or 1), 6)
    e["resultado"]["humor"] = "positivo" if s > 0 else ("negativo" if s < 0 else "neutro")
    return e'''),
 "paleta": dict(chaves="paleta cores cor design harmonia", parametros=[{"nome": "saturacao", "padrao": 0.7, "faixa": [0.1, 1.0], "efeito": "intensidade das cores"}], codigo='''
def etapa_paleta(e, p):
    import colorsys
    v = e.get("valores") or [210.0]
    h = v[0] % 360
    def cor(hh, l):
        r, g, b = colorsys.hls_to_rgb((hh % 360)/360, l, p["saturacao"]); return "#%02x%02x%02x" % (round(r*255), round(g*255), round(b*255))
    e["resultado"]["paleta"] = [cor(h, .16), cor(h, .4), cor(h, .62), cor(h+30, .55), cor(h+180, .6)]
    return e'''),
 "otimizar": dict(chaves="otimizar melhor escolher maximo minimo", parametros=[], codigo='''
def etapa_otimizar(e, p):
    v = e.get("valores") or []
    if v: e["resultado"]["melhor_indice"] = max(range(len(v)), key=lambda i: v[i]); e["resultado"]["melhor_valor"] = max(v)
    return e'''),
}
def _detectar_conceitos(texto, banco=None):
    n = norm(texto); pont = {}
    for c, ks in CHAVES.items():
        for k in ks.split():
            if re.search(r"\b" + k, n): pont[c] = pont.get(c, 0) + 1
    if banco:  # palavras que o grafo aprendeu
        for r in banco.q("""SELECT n2.nome conceito, n1.nome palavra, a.peso FROM arestas a JOIN nos n1 ON n1.id=a.origem
                            JOIN nos n2 ON n2.id=a.destino WHERE a.tipo='indica' AND n1.tipo='palavra'"""):
            if re.search(r"\b" + re.escape(r["palavra"]) + r"\b", n): pont[r["conceito"]] = pont.get(r["conceito"], 0) + 0.3 * r["peso"]
    return sorted(pont, key=lambda c: -pont[c]) or ["geral"], pont
def _bloco_para(rotulo):
    n = norm(rotulo); melhor, pts = None, 0
    for b, d in BLOCOS.items():
        s = sum(1 for k in d["chaves"].split() if re.search(r"\b" + k, n))
        if s > pts: melhor, pts = b, s
    return melhor
def planejar(descricao="", fluxograma=None, banco=None):
    """Devolve o plano (sem gravar nada): etapas, conceito, contrato, nome e paleta."""
    etapas = []; avisos = []
    if fluxograma and fluxograma.get("nos"):
        ordem = _ordem_topologica(fluxograma)
        for no in ordem:
            b = _bloco_para(no.get("rotulo", ""))
            if b: etapas.append({"bloco": b, "rotulo": no.get("rotulo")})
            else: etapas.append({"bloco": None, "rotulo": no.get("rotulo")}); avisos.append(f"etapa '{no.get('rotulo')}' não reconhecida: vira etapa livre (passa os dados adiante) para você completar na Bancada")
    else:
        n = norm(descricao); achados = []
        for b, d in BLOCOS.items():
            pos = [m.start() for k in d["chaves"].split() for m in re.finditer(r"\b" + k, n)]
            if pos: achados.append((min(pos), b))
        etapas = [{"bloco": b, "rotulo": b} for _, b in sorted(achados)]
    if not etapas or etapas[0]["bloco"] != "entrada": etapas.insert(0, {"bloco": "entrada", "rotulo": "entrada"})
    blocos = [e["bloco"] for e in etapas if e["bloco"]]
    if "sentimento" in blocos or "contar" in blocos and "tokenizar" not in blocos and "texto" in norm(descricao):
        if "tokenizar" not in blocos: etapas.insert(1, {"bloco": "tokenizar", "rotulo": "tokenizar"})
    usa_texto = any(e["bloco"] in ("tokenizar", "sentimento") for e in etapas)
    conceitos, pont = _detectar_conceitos(descricao + " " + " ".join(str(e["rotulo"]) for e in etapas), banco)
    conceito = conceitos[0]
    existentes = [m["paleta"] and json.loads(m["paleta"]).get("matiz") for m in banco.q("SELECT paleta FROM motores")] if banco else []
    pal = D.paleta(conceito, [x for x in existentes if x is not None], banco)
    usados = {m["nome"] for m in banco.q("SELECT nome FROM motores")} if banco else set()
    nome = next((x for x in NOMES.get(conceito, []) if x not in usados), None) or (conceito.upper()[:8] + "-" + str(random.Random(len(usados)).randint(10, 99)))
    params = []; vistos = set()
    for e in etapas:
        for p in (BLOCOS[e["bloco"]]["parametros"] if e["bloco"] else []):
            if p["nome"] not in vistos: params.append(p); vistos.add(p["nome"])
    entradas = [{"nome": "texto", "tipo": "texto", "obrigatorio": True}] if usa_texto else [{"nome": "valores", "tipo": "lista_numeros", "obrigatorio": True}]
    return {"etapas": etapas, "conceito": conceito, "conceitos": conceitos[:4], "pontuacao": pont, "paleta": pal, "nome": nome,
            "parametros": params, "entradas": entradas, "avisos": avisos}
def _ordem_topologica(f):
    nos = {n["id"]: n for n in f["nos"]}; ent = {k: 0 for k in nos}
    for a, b in f.get("arestas", []):
        if b in ent: ent[b] += 1
    fila = [k for k in nos if ent[k] == 0]; out = []
    while fila:
        k = fila.pop(0); out.append(nos[k])
        for a, b in f.get("arestas", []):
            if a == k and b in ent:
                ent[b] -= 1
                if ent[b] == 0: fila.append(b)
    return out + [nos[k] for k in nos if nos[k] not in out]
def gerar_codigo(plano):
    usados = []; partes = ['"""Motor gerado pelo MOTRIZ (modo automático). Edite à vontade: a fábrica prova cada versão antes de ativar."""']
    for e in plano["etapas"]:
        if e["bloco"] and e["bloco"] not in usados: usados.append(e["bloco"]); partes.append(BLOCOS[e["bloco"]]["codigo"].strip("\n"))
    livres = [e for e in plano["etapas"] if not e["bloco"]]
    for i, e in enumerate(livres):
        partes.append(f'''def etapa_livre_{i}(e, p):
    """{e["rotulo"]} — etapa livre: complete aqui. Por enquanto só passa os dados adiante."""
    return e''')
    seq = []; li = 0
    for e in plano["etapas"]:
        if e["bloco"]: seq.append(f'etapa_{e["bloco"]}')
        else: seq.append(f"etapa_livre_{li}"); li += 1
    padroes = {p["nome"]: p["padrao"] for p in plano["parametros"]}
    partes.append(f'''ETAPAS = [{", ".join(seq)}]
PADRAO = {json.dumps(padroes, ensure_ascii=False)}
def executar(entrada, parametros=None):
    p = dict(PADRAO); p.update(parametros or {{}})
    if not isinstance(entrada, dict): return {{"erro": "entrada precisa ser um objeto"}}
    e = dict(entrada); e["resultado"] = {{}}
    try:
        for f in ETAPAS: e = f(e, p)
    except (ValueError, TypeError) as x:
        return {{"erro": str(x)}}
    return {{"resultado": e["resultado"], "etapas": [f.__name__.replace("etapa_", "") for f in ETAPAS]}}''')
    return "\n\n".join(partes) + "\n"
def exemplos_sinteticos(plano, n=8, semente=11):
    r = random.Random(semente); ex = []
    for i in range(n):
        if plano["entradas"][0]["nome"] == "texto":
            pal = "bom otimo feliz ruim triste erro amor problema produto cliente venda dia".split()
            ex.append({"entrada": {"texto": " ".join(r.choice(pal) for _ in range(r.randint(4, 12)))}})
        else:
            base = r.uniform(0, 10); ex.append({"entrada": {"valores": [round(base + r.gauss(0, 1) + 0.3 * k, 3) for k in range(r.randint(8, 20))]}})
    return ex
def construir(raiz_motores, descricao="", fluxograma=None, nome=None, banco=None, autor="MOTRIZ · modo automático"):
    plano = planejar(descricao, fluxograma, banco)
    if nome: plano["nome"] = nome.strip().upper()
    sl = C.slug(plano["nome"]); versao = "0.1.0"; pasta = os.path.join(raiz_motores, sl, versao)
    if os.path.exists(pasta): raise ValueError(f"já existe um motor '{plano['nome']}'")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "motor.py"), "w", encoding="utf-8") as f: f.write(gerar_codigo(plano))
    objetivo = descricao.strip().split(".")[0][:220] if descricao.strip() else "fluxo desenhado no fluxograma"
    desc = (f"{plano['nome']} é um motor de {plano['conceito']} gerado do zero: {objetivo}. "
            f"Fluxo: {' → '.join(e['rotulo'] for e in plano['etapas'])}.")
    c = {"nome": plano["nome"], "versao": versao, "categoria": plano["conceito"], "descricao": desc, "objetivo": objetivo,
         "entradas": plano["entradas"], "saidas": [{"nome": "resultado", "tipo": "objeto"}, {"nome": "etapas", "tipo": "lista"}],
         "parametros": plano["parametros"], "capacidades": [e["bloco"] for e in plano["etapas"] if e["bloco"]],
         "dependencias": ["python>=3.10 (só biblioteca padrão)"], "limites": {"ms_por_chamada": 500, "memoria_mb": 256, "rede": False},
         "origem": "automatico", "autor": autor, "fluxograma": fluxograma or {}, "paleta": plano["paleta"],
         "licenca": "própria do autor (Douglas Corrêa Cavasso)"}
    # exemplos de regressão: roda a própria versão 0.1.0 e grava o esperado (garante que versões futuras não quebrem)
    C.gravar(pasta, c)
    ent = exemplos_sinteticos(plano); r = C.rodar(pasta, [{"entrada": e["entrada"], "parametros": C.parametros_padrao(c)} for e in ent])
    if "resultados" in r:
        c["exemplos"] = [{"entrada": e["entrada"], "esperado": x["saida"].get("resultado", {}), "tipo": "regressão (gerado)"}
                         for e, x in zip(ent, r["resultados"]) if x["ok"] and "resultado" in x["saida"]]
        for ex in c["exemplos"]: ex["esperado"] = {"resultado": ex["esperado"]}
    C.gravar(pasta, c)
    svg = D.icone_svg(plano["conceito"], plano["paleta"])
    with open(os.path.join(pasta, "icone.svg"), "w", encoding="utf-8") as f: f.write(svg)
    if banco: aprender(banco, sl, c, descricao, plano)
    return sl, versao, pasta, c, plano, svg
def aprender(banco, sl, c, descricao, plano):
    """Faz o grafo crescer: motor, conceito, blocos, cor e as palavras da descrição ligadas ao conceito."""
    m = banco.no("motor", c["nome"], {"slug": sl}, 0); cn = banco.no("conceito", plano["conceito"], None, 0.5)
    banco.liga(m, cn, "é_do_conceito")
    for b in c["capacidades"]: banco.liga(m, banco.no("capacidade", b, None, 0.2), "usa_bloco")
    banco.liga(cn, banco.no("design:cor", plano["paleta"]["familia"], None, 0.2), "combina_com", 0.5)
    stop = set("de da do das dos para com que um uma o a os as e em no na por ele ela seu sua motor quero deve ser como".split())
    for w in set(re.findall(r"[a-z]{4,}", norm(descricao))) - stop:
        banco.liga(banco.no("palavra", w, None, 0.1), cn, "indica", 0.3)
