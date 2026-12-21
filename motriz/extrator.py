"""Extrator: varre uma CÓPIA de leitura dos programas, acha módulos que já funcionam como motor e registra cada um como motor independente.
O programa original nunca é alterado. Python é analisado por AST; JavaScript por padrões de função/classe."""
import ast, os, re, json, shutil, time
from . import contrato as C
from .automatico import _detectar_conceitos, norm
PULAR = {"node_modules", ".git", "venv", ".venv", "site-packages", "MATERIAL_BASE", "dist", "build", "__pycache__", ".next", "vendor",
         "backup", "_backup", "tests", "test", "testes", "docs", "assets", "capturas", "outputs", ".github", "static", "img", "imagens"}
UI = re.compile(r"^(tkinter|PyQt\d|PySide\d|customtkinter|flask|fastapi|kivy|pygame|webview|streamlit|gradio|wx)")
DICA = re.compile(r"(motor|engine|nucleo|core|analis|calcul|gerador|gera|simul|otimiz|padr|grafo|modelo|rede|treino|aprend|predi|previs|detect|segment|classif|cerebro|memoria|regras|formula|receita|estrateg|risco|fisica)", re.I)
MAX_BYTES = 400_000
def _py(fp):
    src = open(fp, encoding="utf-8", errors="ignore").read()
    try: t = ast.parse(src)
    except SyntaxError: return None
    imps = set(); funcs = []; classes = []
    for n in ast.walk(t):
        if isinstance(n, ast.Import): imps |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module: imps.add(n.module.split(".")[0])
    for n in t.body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
            ar = [a.arg for a in n.args.args if a.arg != "self"]; nd = len(n.args.defaults)
            funcs.append({"nome": n.name, "args": ar, "opcionais": ar[len(ar) - nd:] if nd else [], "doc": (ast.get_docstring(n) or "")[:160]})
        elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
            ms = [m.name for m in n.body if isinstance(m, ast.FunctionDef) and not m.name.startswith("_")]
            classes.append({"nome": n.name, "metodos": ms[:12], "doc": (ast.get_docstring(n) or "")[:160]})
    return {"linhas": src.count("\n") + 1, "imports": sorted(imps), "funcoes": funcs, "classes": classes, "doc": (ast.get_docstring(t) or "")[:240],
            "ui": any(UI.match(i) for i in imps), "texto": src[:4000]}
def _js(fp):
    src = open(fp, encoding="utf-8", errors="ignore").read()
    funcs = [{"nome": m.group(1), "args": [a.strip() for a in m.group(2).split(",") if a.strip()], "doc": ""}
             for m in re.finditer(r"(?:export\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)", src)]
    classes = [{"nome": m.group(1), "metodos": [], "doc": ""} for m in re.finditer(r"class\s+([A-Za-z_$][\w$]*)", src)]
    ui = len(re.findall(r"document\.|querySelector|innerHTML|addEventListener", src))
    return {"linhas": src.count("\n") + 1, "imports": [], "funcoes": funcs[:60], "classes": classes[:20], "doc": "", "ui": ui > 25, "ui_refs": ui, "texto": src[:4000]}
def nota_modulo(nome, info):
    s = 0.0; n = len(info["funcoes"]) + 2 * len(info["classes"])
    if DICA.search(nome): s += 3
    if info["doc"] and DICA.search(info["doc"]): s += 1
    s += min(n, 20) / 5
    if info["ui"]: s -= 3
    if info["linhas"] < 40: s -= 2
    if re.search(r"(main|app|gui|tela|janela|ui|interface|server|servidor|setup|config|install|teste|test_)", nome, re.I): s -= 2
    return round(s, 2)
def varrer_programa(raiz, limite_s=90):
    t0 = time.time(); mods = []
    for r, ds, fs in os.walk(raiz):
        ds[:] = [d for d in ds if d not in PULAR and not d.startswith((".", "bak", "_bak", "old"))]
        for f in fs:
            if time.time() - t0 > limite_s: break
            ext = f.rsplit(".", 1)[-1].lower()
            if ext not in ("py", "js", "mjs") or f.endswith(".min.js"): continue
            fp = os.path.join(r, f)
            try:
                if os.path.getsize(fp) > MAX_BYTES: continue
                info = _py(fp) if ext == "py" else _js(fp)
            except Exception: continue
            if not info: continue
            info["arquivo"] = os.path.relpath(fp, raiz); info["lingua"] = "Python" if ext == "py" else "JavaScript"
            info["nota"] = nota_modulo(f, info); mods.append(info)
    mods.sort(key=lambda m: -m["nota"])
    return {"modulos": mods, "segundos": round(time.time() - t0, 1), "total": len(mods)}
def candidatos(varredura, maximo=5):
    return [m for m in varredura["modulos"] if m["nota"] >= 2.5][:maximo]
EFEITO = re.compile(r"^(install|uninstall|update|upgrade|write|save|salvar|grava|delete|remove|apaga|dump|set_|run$|main$|launch|download|upload|send|envia|open|close|exit|record|log|print|serve|start|stop|cli)", re.I)
def _funcao_principal(m):
    """Escolhe a função que mais parece o 'executar' do motor: nome de motor/análise e com entradas; evita funções com efeito colateral (instalar, gravar, apagar…)."""
    fs = [f for f in m["funcoes"] if not EFEITO.search(f["nome"])] or []
    fs = sorted(fs, key=lambda f: (-bool(DICA.search(f["nome"])), -(1 <= len(f["args"]) <= 4), -len(f["args"])))
    return fs[0] if fs else None
def extrair(programa, raiz_programa, modulo, raiz_motores, banco=None):
    base = os.path.splitext(os.path.basename(modulo["arquivo"]))[0]
    nome = f"{C.slug(programa)[:18]}-{C.slug(base)[:22]}".upper().replace("-", "·", 1)
    sl = C.slug(nome); pasta = os.path.join(raiz_motores, sl, "0.1.0")
    if os.path.exists(pasta): return sl, None
    os.makedirs(os.path.join(pasta, "fonte"))
    shutil.copy2(os.path.join(raiz_programa, modulo["arquivo"]), os.path.join(pasta, "fonte", os.path.basename(modulo["arquivo"])))
    conc, _ = _detectar_conceitos(" ".join([base, modulo["doc"], " ".join(f["nome"] for f in modulo["funcoes"])]), banco)
    fp = _funcao_principal(modulo)
    c = {"nome": nome, "versao": "0.1.0", "categoria": conc[0], "origem": "extraido", "programa": programa,
         "arquivo_original": modulo["arquivo"], "linguagem": modulo["lingua"],
         "descricao": (modulo["doc"] or f"Módulo {modulo['arquivo']} do programa {programa}, extraído como motor candidato.")[:300],
         "entradas": [{"nome": a, "tipo": "qualquer", "obrigatorio": a not in fp.get("opcionais", [])} for a in (fp["args"] if fp else [])],
         "saidas": [{"nome": "resultado", "tipo": "qualquer"}], "parametros": [],
         "capacidades": [f["nome"] for f in modulo["funcoes"]][:15] + [k["nome"] for k in modulo["classes"]][:10],
         "funcao_principal": fp["nome"] if fp else None, "dependencias": modulo["imports"][:20],
         "limites": {"ms_por_chamada": 2000, "memoria_mb": 512, "rede": False},
         "acoplamento": "alto (usa interface gráfica)" if modulo["ui"] else "baixo", "nota_extracao": modulo["nota"],
         "licenca": "própria do autor (código do programa de origem)", "exemplos": []}
    C.gravar(pasta, c)
    if banco:
        p = banco.no("programa", programa, None, 0.2); mm = banco.no("motor", nome, {"slug": sl}); banco.liga(p, mm, "contém_motor")
        banco.liga(mm, banco.no("conceito", conc[0], None, 0.2), "é_do_conceito")
        for f in modulo["funcoes"][:10]: banco.liga(mm, banco.no("capacidade", f["nome"], None, 0.05), "oferece", 0.2)
    return sl, c
def _alvo_import(pasta, arquivo_original):
    """Acha o arquivo dentro de fonte/ e devolve (pasta para o sys.path, nome do módulo com pontos) respeitando pacotes."""
    fonte = os.path.join(pasta, "fonte"); fp = os.path.join(fonte, arquivo_original)
    if not os.path.exists(fp): fp = os.path.join(fonte, os.path.basename(arquivo_original))
    partes = [os.path.splitext(os.path.basename(fp))[0]]; d = os.path.dirname(fp)
    while os.path.exists(os.path.join(d, "__init__.py")) and os.path.normpath(d) != os.path.normpath(fonte):
        partes.insert(0, os.path.basename(d)); d = os.path.dirname(d)
    return os.path.relpath(d, pasta).replace("\\", "/"), ".".join(partes)
def gerar_adaptador(pasta):
    """Cria motor.py que chama a função principal do módulo (extraído ou código real importado; só Python). Roda isolado nas provas."""
    c = C.ler(pasta)
    if c.get("linguagem") != "Python" or not c.get("funcao_principal"):
        return False, "adaptador automático só para módulo Python com função pública"
    raiz_rel, mod = _alvo_import(pasta, c["arquivo_original"])
    code = f'''"""Adaptador gerado pelo MOTRIZ: expõe {c["funcao_principal"]}() de {c["arquivo_original"]} ({c.get("programa") or c["nome"]}) como motor."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *{raiz_rel.split("/")!r}))
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {{"erro": "entrada precisa ser um objeto"}}
    faltam = [k for k in {[e["nome"] for e in c["entradas"] if e.get("obrigatorio", True)]!r} if entrada.get(k) is None]
    if faltam: return {{"erro": "faltam entradas: " + ", ".join(faltam)}}
    try:
        import importlib
        alvo = importlib.import_module({mod!r})
        return {{"resultado": alvo.{c["funcao_principal"]}(**entrada)}}
    except Exception as x:
        return {{"erro": f"{{type(x).__name__}}: {{x}}"}}
'''
    open(os.path.join(pasta, "motor.py"), "w", encoding="utf-8").write(code)
    return True, "adaptador criado: motor.py chama " + c["funcao_principal"]
