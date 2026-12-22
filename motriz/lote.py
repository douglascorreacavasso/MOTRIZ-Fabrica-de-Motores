"""Ativação em lote: transforma motores EXTRAÍDOS que são Python em motores executáveis e provados.
Segurança em duas camadas: (1) pelo AST, o módulo não pode importar biblioteca de janela/servidor/processo/rede, nem chamar
exec/eval/__import__/input; código solto no nível do módulo é REMOVIDO numa cópia saneada (o original fica guardado);
(2) o adaptador instala uma guarda (audit hook do Python) que BLOQUEIA gravar/apagar arquivo, abrir processo e rede.
Entradas: lidas do próprio código (anotações, valores padrão, docstring e como cada argumento é usado no corpo).
Arquivos vizinhos: se o módulo importa outros arquivos do mesmo programa, eles são trazidos junto (e também verificados).
Os exemplos gerados são de REGRESSÃO (caracterização): registram o que o código faz hoje, não provam que está certo."""
import ast, json, os, re, time, warnings, shutil, tempfile
from . import contrato as C, extrator as X, provas as P
BLOQUEADAS = {"tkinter", "PyQt5", "PyQt6", "PySide2", "PySide6", "wx", "pygame", "kivy", "webview", "customtkinter", "flask", "fastapi", "uvicorn",
              "http", "socketserver", "socket", "subprocess", "multiprocessing", "ctypes", "winreg", "win32api", "win32con", "pyautogui",
              "keyboard", "mouse", "pynput", "selenium", "playwright", "requests", "urllib3", "aiohttp", "websocket", "websockets", "smtplib",
              "ftplib", "telnetlib", "paramiko", "asyncio", "signal", "torch", "tensorflow", "pyttsx3", "sounddevice", "pyaudio"}
PROIBIDO = {"exec", "eval", "compile", "__import__", "input", "breakpoint", "exit", "quit"}
# cv2 só entra sem janela, câmera ou gravação (gravar em C escapa da guarda do Python)
CV2_PROIBIDO = {"imshow", "namedWindow", "waitKey", "VideoCapture", "VideoWriter", "imwrite", "destroyAllWindows", "setMouseCallback", "createTrackbar"}
CHAMADAS_SEGURAS = {"re.compile", "dict", "set", "list", "tuple", "frozenset", "namedtuple", "collections.namedtuple", "logging.getLogger",
                    "defaultdict", "collections.defaultdict", "OrderedDict", "Counter", "TypeVar", "field", "object", "float", "int", "str",
                    "math.sqrt", "math.radians", "np.array", "numpy.array", "Enum", "range", "frozenset", "Path"}
def _ler(arq):
    src = open(arq, encoding="utf-8", errors="ignore").read()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); return src, ast.parse(src)
def _nome_chamada(n):
    try: return ast.unparse(n.func)
    except Exception: return ""
def analisar(arq):
    """(ok, motivo, saneamento). saneamento = linhas do nível do módulo que serão removidas na cópia saneada."""
    try: src, t = _ler(arq)
    except Exception as e: return False, f"não compila: {type(e).__name__}", []
    usa_cv2 = False
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in BLOQUEADAS: return False, f"importa {a.name}", []
                usa_cv2 |= a.name == "cv2"
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and (n.module or "").split(".")[0] in BLOQUEADAS: return False, f"importa {n.module}", []
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in PROIBIDO: return False, f"chama {n.func.id}()", []
    if usa_cv2:
        for n in ast.walk(t):
            if isinstance(n, ast.Attribute) and n.attr in CV2_PROIBIDO: return False, f"usa cv2.{n.attr} (janela/câmera/gravação)", []
    remover = []
    for n in t.body:
        if _top_ok(n): continue
        remover.append(n.lineno)
    return True, "puro" if not remover else "saneado", remover
def _top_ok(n):
    if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Pass)): return True
    if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant): return True
    if isinstance(n, ast.If) and "__name__" in ast.unparse(n.test): return True
    if isinstance(n, ast.Try) and all(isinstance(x, (ast.Import, ast.ImportFrom, ast.Assign, ast.Pass)) for x in n.body): return True
    if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        v = getattr(n, "value", None)
        return v is None or all(_nome_chamada(c).split("(")[0] in CHAMADAS_SEGURAS or _nome_chamada(c).endswith(("compile", "getLogger", "namedtuple"))
                                for c in ast.walk(v) if isinstance(c, ast.Call))
    return False
def sanear(arq):
    """Grava uma cópia só com imports, definições e constantes. O original fica em <nome>.original.py."""
    src, t = _ler(arq); manter = [n for n in t.body if _top_ok(n)]
    removidas = [n.lineno for n in t.body if not _top_ok(n)]
    if not removidas: return []
    shutil.copy2(arq, arq[:-3] + ".original.py")
    t.body = manter or [ast.Pass()]
    open(arq, "w", encoding="utf-8").write("# Cópia saneada pelo MOTRIZ: código solto no nível do módulo foi removido (linhas " + ", ".join(map(str, removidas[:30])) +
                                           "). O original está em " + os.path.basename(arq)[:-3] + ".original.py\n" + ast.unparse(t) + "\n")
    return removidas
# ----------------------------------------------------------------------------- arquivos vizinhos
def _achar_modulo(nome, pastas):
    """Procura nome.py (ou pacote nome/) nas pastas dadas, na ordem. Devolve caminho do arquivo ou da pasta do pacote."""
    for d in pastas:
        f = os.path.join(d, nome + ".py")
        if os.path.isfile(f): return f
        pk = os.path.join(d, nome)
        if os.path.isfile(os.path.join(pk, "__init__.py")): return pk
    return None
def _pastas_busca(orig_dir, raiz_prog):
    out = []; d = os.path.abspath(orig_dir); raiz = os.path.abspath(raiz_prog) if raiz_prog else d
    while True:
        out.append(d)
        if os.path.normcase(d) == os.path.normcase(raiz) or os.path.dirname(d) == d or len(out) > 8: break
        d = os.path.dirname(d)
    return out
def locais(t, pastas):
    """Módulos importados pelo arquivo que existem no próprio programa (mesma pasta, pastas acima até a raiz, pacotes)."""
    nomes = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import): nomes |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            if n.level and n.module: nomes.add(n.module.split(".")[0])
            elif n.level and not n.module: nomes |= {a.name for a in n.names}
            elif n.module: nomes.add(n.module.split(".")[0])
    if not pastas: return []
    return sorted(x for x in nomes if _achar_modulo(x, pastas))
def _absolutizar(src):
    """from .x import y → from x import y ; from . import x → import x (tudo fica na mesma pasta fonte/)."""
    src = re.sub(r"^(\s*)from\s+\.+([A-Za-z_][\w.]*)\s+import\s", r"\1from \2 import ", src, flags=re.M)
    return re.sub(r"^(\s*)from\s+\.+\s+import\s+", r"\1import ", src, flags=re.M)
def trazer_vizinhos(fab, c, fonte_dir, arq_principal, limite=12):
    """Copia para fonte/ os arquivos/pacotes do mesmo programa que o módulo importa (recursivo, no máximo `limite`). Devolve (ok, lista, motivo)."""
    cam = fab.b.q("SELECT caminho FROM programas WHERE nome=?", (c.get("programa") or "",))
    if not cam or not cam[0]["caminho"]: return False, [], "pasta do programa original não está registrada"
    raiz_prog = cam[0]["caminho"]
    orig_dir = os.path.dirname(os.path.join(raiz_prog, *c["arquivo_original"].replace("\\", "/").split("/")))
    if not os.path.isdir(orig_dir): return False, [], "pasta do programa original não existe neste PC"
    pastas = _pastas_busca(orig_dir, raiz_prog)
    fila = [arq_principal]; trazidos = []
    while fila:
        a = fila.pop(0)
        try: src, t = _ler(a)
        except Exception: continue
        if os.path.dirname(a) == fonte_dir: open(a, "w", encoding="utf-8").write(_absolutizar(src))
        for nome in locais(t, pastas):
            achado = _achar_modulo(nome, pastas)
            dest = os.path.join(fonte_dir, nome if os.path.isdir(achado) else nome + ".py")
            if os.path.exists(dest): continue
            if len(trazidos) >= limite: return False, trazidos, f"depende de mais de {limite} arquivos"
            if os.path.isdir(achado):  # pacote: copia só os .py (verificados)
                pys = [os.path.join(r, f) for r, ds, fs in os.walk(achado) for f in fs if f.endswith(".py")]
                if len(pys) > 25: return False, trazidos, f"pacote {nome} grande demais"
                for f in pys:
                    ok, motivo, _ = analisar(f)
                    if not ok: return False, trazidos, f"pacote {nome}: {motivo}"
                shutil.copytree(achado, dest, ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.png", "*.jpg", "*.db", "*.sqlite"))
                trazidos.append(nome + "/"); fila += [os.path.join(dest, os.path.relpath(f, achado)) for f in pys]
            else:
                ok, motivo, _ = analisar(achado)
                if not ok: return False, trazidos, f"vizinho {nome}.py: {motivo}"
                shutil.copy2(achado, dest); trazidos.append(nome + ".py"); fila.append(dest)
    return True, trazidos, ""
# ----------------------------------------------------------------------------- entradas pelo código
_TIPO_ANOT = {"int": "numero", "float": "numero", "complex": "numero", "str": "texto", "bool": "booleano", "list": "lista", "List": "lista",
              "Sequence": "lista", "Iterable": "lista", "tuple": "lista", "Tuple": "lista", "dict": "objeto", "Dict": "objeto", "Mapping": "objeto",
              "ndarray": "lista", "array": "lista", "set": "lista"}
def inferir(arq, funcao):
    """Para cada argumento: tipo provável e detalhes (chaves de dicionário, elemento de lista), lidos do código."""
    try: _, t = _ler(arq)
    except Exception: return {}
    f = next((n for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == funcao), None)
    if not f: return {}
    args = [a.arg for a in f.args.args if a.arg not in ("self", "cls")]; nd = len(f.args.defaults); info = {}
    doc = (ast.get_docstring(f) or "").lower()
    for i, a in enumerate(args):
        d = {"pistas": []}; arg = f.args.args[[x.arg for x in f.args.args].index(a)]
        if arg.annotation is not None:
            an = ast.unparse(arg.annotation)
            for k, v in _TIPO_ANOT.items():
                if re.search(r"\b" + k + r"\b", an): d["pistas"].append(v); break
            if re.search(r"(List|list|Sequence)\[(int|float)", an): d["elem"] = "numero"
            if re.search(r"(List|list|Sequence)\[str", an): d["elem"] = "texto"
        k = i - (len(args) - nd)
        if k >= 0:
            dv = f.args.defaults[k]
            if isinstance(dv, ast.Constant) and dv.value is not None: d["padrao"] = dv.value; d["pistas"].append({bool: "booleano", int: "numero", float: "numero", str: "texto"}.get(type(dv.value), ""))
            elif isinstance(dv, (ast.List, ast.Tuple)): d["pistas"].append("lista")
            elif isinstance(dv, ast.Dict): d["pistas"].append("objeto")
        m = re.search(re.escape(a.lower()) + r"\s*[\(:]\s*(list|lista|dict|str|string|int|float|number|número|texto|array|bool)", doc)
        if m: d["pistas"].append({"list": "lista", "lista": "lista", "array": "lista", "dict": "objeto", "str": "texto", "string": "texto", "texto": "texto", "bool": "booleano"}.get(m.group(1), "numero"))
        info[a] = d
    chaves = {a: set() for a in args}; elem_chaves = {a: set() for a in args}; loopvar = {}
    for n in ast.walk(f):
        if isinstance(n, ast.For) and isinstance(n.iter, ast.Name) and n.iter.id in info and isinstance(n.target, ast.Name):
            info[n.iter.id]["pistas"].append("lista"); loopvar[n.target.id] = n.iter.id
        if isinstance(n, ast.Call):
            nome = _nome_chamada(n)
            for arg_ in n.args:
                if isinstance(arg_, ast.Name) and arg_.id in info:
                    if nome in ("len", "sorted", "enumerate", "zip", "reversed", "list", "set", "tuple"): info[arg_.id]["pistas"].append("lista")
                    if nome in ("sum", "max", "min", "statistics.mean", "statistics.median", "statistics.stdev", "np.array", "numpy.array", "np.mean", "np.std", "mean"):
                        info[arg_.id]["pistas"].append("lista"); info[arg_.id]["elem"] = "numero"
                    if nome.startswith("math.") or nome in ("abs", "round", "int", "float", "range"): info[arg_.id]["pistas"].append("numero")
            if isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
                v = n.func.value.id; at = n.func.attr
                alvo = v if v in info else loopvar.get(v)
                if alvo:
                    if v in info and at in ("shape", "ndim", "reshape", "astype", "dtype", "T", "flatten", "ravel", "copy", "tolist", "mean", "std", "sum") and at not in ("copy",):
                        info[v]["pistas"].append("array")
                    tipo = "texto" if at in ("split", "lower", "upper", "strip", "replace", "startswith", "endswith", "find", "join", "encode", "format", "count", "isdigit", "title")\
                        else "objeto" if at in ("items", "keys", "values", "get", "update", "setdefault") else "lista" if at in ("append", "extend", "pop", "sort", "index") else None
                    if v in info and tipo: info[v]["pistas"].append(tipo)
                    if v not in info and tipo == "objeto": info[alvo]["elem"] = "objeto"
                    if at == "get" and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                        (chaves[v] if v in info else elem_chaves[alvo]).add(n.args[0].value)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in info and n.attr in ("shape", "ndim", "dtype", "T", "size"):
            info[n.value.id]["pistas"] += ["array", "array"]
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
            v = n.value.id; alvo = v if v in info else loopvar.get(v); sl = n.slice
            if alvo and isinstance(sl, ast.Constant):
                if isinstance(sl.value, str):
                    (chaves[v] if v in info else elem_chaves[alvo]).add(sl.value)
                    if v in info: info[v]["pistas"].append("objeto")
                    else: info[alvo]["elem"] = "objeto"
                elif isinstance(sl.value, int) and v in info: info[v]["pistas"].append("lista")
        if isinstance(n, ast.BinOp):
            for lado in (n.left, n.right):
                if isinstance(lado, ast.Name) and lado.id in info and isinstance(n.op, (ast.Mult, ast.Div, ast.Sub, ast.Pow, ast.FloorDiv, ast.Mod)): info[lado.id]["pistas"].append("numero")
                if isinstance(lado, ast.Name) and lado.id in loopvar and isinstance(n.op, (ast.Mult, ast.Div, ast.Sub, ast.Pow)): info[loopvar[lado.id]]["elem"] = info[loopvar[lado.id]].get("elem") or "numero"
    for a in info:
        info[a]["chaves"] = sorted(chaves[a]); info[a]["elem_chaves"] = sorted(elem_chaves[a])
        ps = [p for p in info[a]["pistas"] if p]
        info[a]["tipo"] = max(set(ps), key=ps.count) if ps else None
    return info
_TEXTO = "O MOTRIZ testa este motor com uma frase curta, números 3 7 11 e palavras comuns."
def _valor(nome, d):
    t = (d or {}).get("tipo"); el = (d or {}).get("elem")
    if "padrao" in (d or {}): base = [d["padrao"]]
    else: base = []
    if t == "objeto":
        ks = d.get("chaves") or ["a", "b"]
        return base + [{k: 3 for k in ks}, {k: "abc" for k in ks}, {k: [1, 2, 3] for k in ks}]
    if t == "lista":
        if el == "objeto":
            ks = d.get("elem_chaves") or ["valor"]
            return base + [[{k: i + 1 for k in ks} for i in range(4)], [{k: f"item{i}" for k in ks} for i in range(3)]]
        if el == "texto": return base + [["alfa", "beta", "gama", "delta"]]
        return base + [[3, 1, 4, 1, 5, 9, 2, 6, 5, 3], [0.5, 0.25, 0.125, 1.0], [[0.0, 1.0], [2.0, 3.0], [4.0, 1.0]], ["alfa", "beta", "gama"]]
    if t == "array": return base + [[[0.1, 0.5, 0.9], [0.3, 0.7, 0.2], [0.8, 0.4, 0.6]], [3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0]]
    if t == "texto": return base + [_TEXTO, "abc", "2026-12-22"]
    if t == "numero": return base + [3, 0.5, 10]
    if t == "booleano": return base + [True, False]
    return base + _valores_por_nome(nome)
def _valores_por_nome(nome):
    n = (nome or "").lower()
    if re.search(r"(texto|text|frase|palavra|nome|name|str|msg|mensagem|token|query|codigo|word|s)$", n): return [_TEXTO, "abc"]
    if re.search(r"(valores|values|serie|series|dados|data|lista|list|numeros|numbers|xs|ys|seq|vetor|vector|arr|array|pesos|weights|amostra|sample|v)$", n): return [[3, 1, 4, 1, 5, 9, 2, 6, 5, 3], [0.5, 0.25, 0.125]]
    if re.search(r"(matriz|matrix|grid|mat|m)$", n): return [[[1, 2], [3, 4]]]
    if re.search(r"^(p|a|b|c|q|ponto|point|origem|destino|pos|v1|v2|centro|center)$", n): return [[0.0, 1.0], [1.0, 2.0, 3.0]]
    if re.search(r"(dict|config|cfg|params|opcoes|options|estado|state|obj|item)$", n): return [{"a": 1, "b": 2}]
    if re.search(r"(flag|ativo|enabled|bool|usar|use)$", n): return [True]
    return [3, 0.5, [3, 1, 4, 1, 5], "abc"]
def entradas_do_codigo(raiz_prog, funcao, args, maximo=6, max_arquivos=1500):
    """Entradas de verdade: chamadas a `funcao` com valores escritos no código, nos testes primeiro. Só lê, nunca executa."""
    if not raiz_prog or not os.path.isdir(raiz_prog): return []
    achados = []; vistos = 0; t0 = time.time()
    for r, ds, fs in os.walk(raiz_prog):
        ds[:] = [d for d in ds if not d.startswith((".", "bak", "_bak")) and d not in ("node_modules", "venv", "site-packages", "__pycache__", "dist", "build")]
        for f in fs:
            if not f.endswith(".py"): continue
            vistos += 1
            if vistos > max_arquivos or time.time() - t0 > 10: ds[:] = []; break
            cam = os.path.join(r, f)
            try:
                if os.path.getsize(cam) > X.MAX_BYTES or X.de_terceiro(os.path.relpath(cam, raiz_prog)): continue
                src = open(cam, encoding="utf-8", errors="ignore").read()
                if funcao + "(" not in src: continue
                with warnings.catch_warnings(): warnings.simplefilter("ignore"); t = ast.parse(src)
            except (OSError, SyntaxError, ValueError): continue
            teste = bool(re.search(r"(^|[\\/_])tests?([\\/_.]|$)|testes", os.path.relpath(cam, raiz_prog), re.I))
            for n in ast.walk(t):
                if not isinstance(n, ast.Call) or getattr(n.func, "id", getattr(n.func, "attr", None)) != funcao or len(n.args) > len(args) or any(k.arg not in args for k in n.keywords): continue
                try: e = {a: ast.literal_eval(v) for a, v in zip(args, n.args)} | {k.arg: ast.literal_eval(k.value) for k in n.keywords}; json.dumps(e)
                except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError): continue
                if e and e not in [x for _, x in achados]: achados.append((not teste, json.loads(json.dumps(e))))
    return [e for _, e in sorted(achados, key=lambda x: x[0])][:maximo]
def gerar_entradas(c, info=None, maximo=10):
    """Combinações de entradas: primeiro as que o código indica, depois as pelo nome do argumento."""
    obrig = [e["nome"] for e in c.get("entradas", []) if e.get("obrigatorio", True)]
    if not obrig: return [{}]
    info = info or {}; opcoes = [_valor(n, info.get(n)) for n in obrig]; out = []
    for k in range(max(len(o) for o in opcoes)):
        out.append({n: o[min(k, len(o) - 1)] for n, o in zip(obrig, opcoes)})
    for v in ([3, 1, 4, 1, 5], 3, "abc", [[0, 1], [2, 3]], {"a": 1}):
        out.append({n: v for n in obrig})
    vistos = []
    for e in out:
        if e not in vistos: vistos.append(e)
    return vistos[:maximo]
def _limpa(s):
    try: t = json.dumps(s, ensure_ascii=False, sort_keys=True)
    except Exception: return None
    if re.search(r"object at 0x|<function |<generator ", t) or len(t) > 20000: return None
    return s
def _tipo(v):
    if isinstance(v, bool): return "booleano"
    if isinstance(v, (int, float)): return "numero"
    if isinstance(v, str): return "texto"
    if isinstance(v, dict): return "objeto"
    if isinstance(v, list): return "lista_numeros" if v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) else "lista"
    return "qualquer"
# ----------------------------------------------------------------------------- um motor
def _tentar(fab, c0, p0, nome_arq, saneia):
    with tempfile.TemporaryDirectory() as tmp:
        t = os.path.join(tmp, "m"); shutil.copytree(p0, t); fonte_dir = os.path.join(t, "fonte"); fonte = os.path.join(fonte_dir, nome_arq)
        removidas = sanear(fonte) if saneia else []
        _, tt = _ler(fonte)
        precisa = [n for n in ast.walk(tt) if isinstance(n, ast.ImportFrom) and n.level]
        okv, vizinhos, mv = trazer_vizinhos(fab, c0, fonte_dir, fonte)
        if precisa and not okv: return {"etapa": "impuro", "motivo": "depende de outros arquivos do programa: " + mv}
        info = inferir(fonte, c0["funcao_principal"])
        okA, msg = X.gerar_adaptador(t, guarda=True)
        if not okA: return {"etapa": "adaptador", "motivo": msg}
        prog = fab.b.q("SELECT caminho FROM programas WHERE nome=?", (c0.get("programa") or "",)); nomes = [e["nome"] for e in c0.get("entradas", [])]
        obrig = {e["nome"] for e in c0.get("entradas", []) if e.get("obrigatorio", True)}
        reais = [e for e in entradas_do_codigo(prog[0]["caminho"] if prog else None, c0["funcao_principal"], nomes) if obrig <= set(e)]
        ents = reais + [e for e in gerar_entradas(c0, info) if e not in reais]
        res = C.rodar(t, [{"entrada": e, "parametros": {}} for e in ents], limite_s=25)
        if "erro_carga" in res: return {"etapa": "carga", "motivo": res["erro_carga"][-160:]}
        exs = []; erros = []
        for e, x in zip(ents, res["resultados"]):
            s = x.get("saida")
            if x.get("ok") and isinstance(s, dict) and "erro" not in s and _limpa(s) is not None and x.get("ms", 0) < 2000: exs.append({"entrada": e, "esperado": s})
            elif isinstance(s, dict) and "erro" in s: erros.append(str(s["erro"])[:80])
        if not exs: return {"etapa": "sem_saida", "motivo": "nenhuma entrada produziu saída válida" + (f" (ex.: {erros[0]})" if erros else ""), "tentativas": len(ents), "tipos_lidos": {k: v.get("tipo") for k, v in info.items()}}
        arquivos = {os.path.relpath(os.path.join(fonte_dir, f), t).replace("\\", "/"): open(os.path.join(fonte_dir, f), "rb").read() for f in os.listdir(fonte_dir) if os.path.isfile(os.path.join(fonte_dir, f))}
        return {"exs": exs, "entradas_reais": sum(e in reais for e in (x["entrada"] for x in exs)), "info": info, "removidas": removidas, "vizinhos": vizinhos, "arquivos": arquivos}
def ativar_um(fab, sl, ativar=True, refazer=False):
    r = {"slug": sl}
    v0, p0 = fab.versao_pasta(sl); c0 = C.ler(p0)
    if c0.get("origem") != "extraido" or c0.get("linguagem") != "Python" or not c0.get("funcao_principal"): return r | {"etapa": "fora", "motivo": "não é extraído Python com função principal"}
    if os.path.exists(os.path.join(p0, "motor.py")): return r | {"etapa": "fora", "motivo": "já executável"}
    if not refazer and any(json.loads(v["contrato"] or "{}").get("sandbox") for v in fab.b.q("SELECT contrato FROM versoes WHERE slug=?", (sl,))):
        return r | {"etapa": "fora", "motivo": "já tem versão da ativação em lote (candidata)"}
    arq_o = c0["arquivo_original"].replace("\\", "/"); nome_arq = arq_o.rsplit("/", 1)[-1]
    if not os.path.exists(os.path.join(p0, "fonte", nome_arq)): return r | {"etapa": "impuro", "motivo": "arquivo fonte não encontrado na fábrica"}
    ok, motivo, remover = analisar(os.path.join(p0, "fonte", nome_arq))
    if not ok: return r | {"etapa": "impuro", "motivo": motivo}
    # tentativa 1: código original (a guarda bloqueia o que é perigoso); tentativa 2: cópia saneada, se o original falhar
    ultimo = None
    for saneia in ([False, True] if remover else [False]):
        t_res = _tentar(fab, c0, p0, nome_arq, saneia)
        if t_res.get("exs"): break
        ultimo = t_res
    else:
        return r | {k: v for k, v in (ultimo or {}).items() if k in ("etapa", "motivo", "tentativas", "tipos_lidos")}
    exs, info, removidas, vizinhos, fonte_saneada = t_res["exs"], t_res["info"], t_res["removidas"], t_res["vizinhos"], t_res["arquivos"]
    def mudar(c, pasta):
        for rel, dados in fonte_saneada.items():
            dest = os.path.join(pasta, *rel.split("/")); os.makedirs(os.path.dirname(dest), exist_ok=True); open(dest, "wb").write(dados)
        for e in c.get("entradas", []):
            vs = {_tipo(x["entrada"][e["nome"]]) for x in exs if e["nome"] in x["entrada"]}
            if len(vs) == 1: e["tipo"] = vs.pop()
            elif vs <= {"lista", "lista_numeros"}: e["tipo"] = "lista"
            if info.get(e["nome"], {}).get("tipo") == "array": e["tipo"] = "array"
            if info.get(e["nome"], {}).get("chaves"): e["chaves_usadas"] = info[e["nome"]]["chaves"]
        c["exemplos"] = exs[:4]; c["exemplos_tipo"] = "regressão (caracterização automática do MOTRIZ: o que o código faz hoje, não prova de correção)"
        c["sandbox"] = True; c["nota_versao"] = "adaptador com guarda + exemplos de regressão gerados pela ativação em lote"
        if removidas: c["fonte_saneada"] = {"linhas_removidas": removidas[:50], "original": nome_arq[:-3] + ".original.py"}
        if vizinhos: c["arquivos_vizinhos"] = vizinhos
        C.gravar(pasta, c); X.gerar_adaptador(pasta, guarda=True)
    nv = fab.nova_versao(sl, v0, mudar, "ativação em lote (adaptador + regressão)")
    _, pn = fab.versao_pasta(sl, nv); pr = P.rodar_provas(pn)
    fab.b.x("INSERT INTO provas(slug,versao,quando,resultado,aprovado) VALUES(?,?,?,?,?)", (sl, nv, time.time(), json.dumps(pr, ensure_ascii=False), int(pr["aprovado"])))
    mm = fab.b.no("motor", c0["nome"]); fab.b.liga(mm, fab.b.no("evento", "prova aprovada" if pr["aprovado"] else "prova reprovada"), "teve", 1)
    extra = {"saneado": bool(removidas), "vizinhos": len(vizinhos), "exemplos": len(exs)}
    falhas = [x["prova"] for x in pr["provas"] if x["ok"] is False]
    if pr["aprovado"] and ativar: fab.ativar(sl, nv); return r | {"etapa": "ativado", "versao": nv} | extra
    return r | {"etapa": "aprovado" if pr["aprovado"] else "reprovado", "versao": nv, "falhas": falhas} | extra
