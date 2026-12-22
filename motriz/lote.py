"""Ativação em lote: transforma motores EXTRAÍDOS que são Python puro em motores executáveis e provados.
Segurança em duas camadas: (1) pelo AST, o módulo não pode importar biblioteca de janela/servidor/processo/rede, nem chamar
exec/eval/__import__/input, e no nível do módulo só pode definir funções, classes e constantes; (2) o adaptador instala uma
guarda (audit hook do Python) que BLOQUEIA gravar/apagar arquivo, abrir processo e rede durante a execução.
Cada chamada roda isolada (python -I) com tempo limite.
Os exemplos gerados são de REGRESSÃO (caracterização): registram o que o código faz hoje, não provam que está certo."""
import ast, json, os, re, time, warnings
from . import contrato as C, extrator as X, provas as P
# bibliotecas que abrem janela, servidor ou processo: o motor não roda isolado com elas
BLOQUEADAS = {"tkinter", "PyQt5", "PyQt6", "PySide2", "PySide6", "wx", "pygame", "kivy", "webview", "customtkinter", "flask", "fastapi", "uvicorn",
              "http", "socketserver", "socket", "subprocess", "multiprocessing", "ctypes", "winreg", "win32api", "win32con", "pyautogui",
              "keyboard", "mouse", "pynput", "selenium", "playwright", "requests", "urllib3", "aiohttp", "websocket", "websockets", "smtplib",
              "ftplib", "telnetlib", "paramiko", "asyncio", "threading", "signal", "cv2", "torch", "tensorflow"}
PROIBIDO = {"exec", "eval", "compile", "__import__", "input", "breakpoint", "exit", "quit"}
def analisar(arq):
    """Devolve (ok, motivo). ok=True só para módulo puro de cálculo."""
    try:
        src = open(arq, encoding="utf-8", errors="ignore").read()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); t = ast.parse(src)
    except Exception as e: return False, f"não compila: {type(e).__name__}"
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in BLOQUEADAS: return False, f"importa {a.name}"
        elif isinstance(n, ast.ImportFrom):
            if n.level: return False, "depende de outros arquivos do programa (import relativo)"
            if (n.module or "").split(".")[0] in BLOQUEADAS: return False, f"importa {n.module}"
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in PROIBIDO: return False, f"chama {n.func.id}()"
    for n in t.body:
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.Pass)): continue
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant): continue
        if isinstance(n, ast.If) and "__name__" in ast.unparse(n.test): continue
        if isinstance(n, ast.Try) and all(isinstance(x, (ast.Import, ast.ImportFrom)) for x in n.body): continue
        return False, f"executa código ao importar (linha {n.lineno})"
    return True, "puro"
def _valores(nome):
    n = (nome or "").lower()
    if re.search(r"(texto|text|frase|palavra|nome|name|str|msg|mensagem|token|query|codigo|word|s)$", n): return ["Motor de teste do MOTRIZ com dez palavras e números 3 7 11.", "abc"]
    if re.search(r"(valores|values|serie|series|dados|data|lista|list|numeros|numbers|xs|ys|seq|vetor|vector|arr|array|pesos|weights|amostra|sample|v)$", n): return [[3, 1, 4, 1, 5, 9, 2, 6, 5, 3], [0.5, 0.25, 0.125]]
    if re.search(r"(matriz|matrix|grid|mat|m)$", n): return [[[1, 2], [3, 4]]]
    if re.search(r"^(p|a|b|c|q|ponto|point|origem|destino|pos|v1|v2|centro|center)$", n): return [[0.0, 1.0], [1.0, 2.0, 3.0]]
    if re.search(r"(dict|config|cfg|params|opcoes|options|estado|state|obj|item)$", n): return [{"a": 1, "b": 2}]
    if re.search(r"(flag|ativo|enabled|bool|usar|use)$", n): return [True]
    return [3, 0.5, [3, 1, 4, 1, 5], "abc"]
def gerar_entradas(c, maximo=6):
    """Combinações de entradas plausíveis pelo NOME de cada argumento obrigatório."""
    obrig = [e["nome"] for e in c.get("entradas", []) if e.get("obrigatorio", True)]
    if not obrig: return [{}]
    opcoes = [_valores(n) for n in obrig]; out = []
    for k in range(max(len(o) for o in opcoes)):
        out.append({n: o[min(k, len(o) - 1)] for n, o in zip(obrig, opcoes)})
    for v in ([3, 1, 4, 1, 5], 3, "abc", [[0, 1], [2, 3]]): out.append({n: v for n in obrig})
    vistos = []; [vistos.append(e) for e in out if e not in vistos]
    return vistos[:maximo]
def _limpa(s):
    try: t = json.dumps(s, ensure_ascii=False, sort_keys=True)
    except Exception: return None
    if re.search(r"object at 0x|<function |<generator ", t) or len(t) > 20000: return None
    return s
def ativar_um(fab, sl, ativar=True):
    r = {"slug": sl}
    v0, p0 = fab.versao_pasta(sl); c0 = C.ler(p0)
    if c0.get("origem") != "extraido" or c0.get("linguagem") != "Python" or not c0.get("funcao_principal"): return r | {"etapa": "fora", "motivo": "não é extraído Python com função principal"}
    if os.path.exists(os.path.join(p0, "motor.py")): return r | {"etapa": "fora", "motivo": "já executável"}
    if any(json.loads(v["contrato"] or "{}").get("sandbox") for v in fab.b.q("SELECT contrato FROM versoes WHERE slug=?", (sl,))):
        return r | {"etapa": "fora", "motivo": "já tem versão da ativação em lote (candidata)"}
    arq_o = c0["arquivo_original"].replace("\\", "/")  # contrato gravado no Windows usa "\\"
    fonte = os.path.join(p0, "fonte", arq_o.rsplit("/", 1)[-1])
    if not os.path.exists(fonte): fonte = os.path.join(p0, "fonte", *arq_o.split("/"))
    ok, motivo = analisar(fonte)
    if not ok: return r | {"etapa": "impuro", "motivo": motivo}
    # 1) adaptador numa pasta temporária de teste, 2) caracterização, 3) nova versão candidata com exemplos, 4) provas, 5) ativa se aprovada
    import tempfile, shutil
    with tempfile.TemporaryDirectory() as tmp:
        t = os.path.join(tmp, "m"); shutil.copytree(p0, t); okA, msg = X.gerar_adaptador(t, guarda=True)
        if not okA: return r | {"etapa": "adaptador", "motivo": msg}
        ents = gerar_entradas(c0)
        res = C.rodar(t, [{"entrada": e, "parametros": {}} for e in ents], limite_s=20)
    if "erro_carga" in res: return r | {"etapa": "carga", "motivo": res["erro_carga"][-160:]}
    exs = []
    for e, x in zip(ents, res["resultados"]):
        s = x.get("saida")
        if x.get("ok") and isinstance(s, dict) and "erro" not in s and _limpa(s) is not None and x.get("ms", 0) < 2000: exs.append({"entrada": e, "esperado": s})
    if not exs: return r | {"etapa": "sem_saida", "motivo": "nenhuma entrada gerada produziu saída válida", "tentativas": len(ents)}
    def tipo(v):
        if isinstance(v, bool): return "booleano"
        if isinstance(v, (int, float)): return "numero"
        if isinstance(v, str): return "texto"
        if isinstance(v, dict): return "objeto"
        if isinstance(v, list): return "lista_numeros" if v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) else "lista"
        return "qualquer"
    def mudar(c, pasta):
        for e in c.get("entradas", []):  # o tipo de cada entrada passa a ser o que funcionou nos exemplos
            vs = {tipo(x["entrada"][e["nome"]]) for x in exs if e["nome"] in x["entrada"]}
            if len(vs) == 1: e["tipo"] = vs.pop()
            elif vs <= {"lista", "lista_numeros"}: e["tipo"] = "lista"
        c["exemplos"] = exs[:4]; c["exemplos_tipo"] = "regressão (caracterização automática do MOTRIZ: o que o código faz hoje, não prova de correção)"
        c["sandbox"] = True; c["nota_versao"] = "adaptador com guarda + exemplos de regressão gerados pela ativação em lote"; C.gravar(pasta, c); X.gerar_adaptador(pasta, guarda=True)
    nv = fab.nova_versao(sl, v0, mudar, "ativação em lote (adaptador + regressão)")
    _, pn = fab.versao_pasta(sl, nv); pr = P.rodar_provas(pn)
    fab.b.x("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,?)", (sl, nv, time.time(), json.dumps(pr, ensure_ascii=False), int(pr["aprovado"])))
    mm = fab.b.no("motor", c0["nome"]); fab.b.liga(mm, fab.b.no("evento", "prova aprovada" if pr["aprovado"] else "prova reprovada"), "teve", 1)
    falhas = [x["prova"] for x in pr["provas"] if x["ok"] is False]
    if pr["aprovado"] and ativar: fab.ativar(sl, nv); return r | {"etapa": "ativado", "versao": nv, "exemplos": len(exs)}
    return r | {"etapa": "aprovado" if pr["aprovado"] else "reprovado", "versao": nv, "exemplos": len(exs), "falhas": falhas}
