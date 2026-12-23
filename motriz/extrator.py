"""Extrator: varre uma CÓPIA de leitura dos programas, acha módulos que já funcionam como motor e registra cada um como motor independente.
O programa original nunca é alterado. Python é analisado por AST; JavaScript por padrões de função/classe. C/C++ apenas inventário estático limitado, jamais extração automática."""
import ast, os, re, json, shutil, time, warnings
from . import contrato as C
from .automatico import _detectar_conceitos, norm
from . import cpp_estatico as CPP
PULAR = {"node_modules", ".git", "venv", ".venv", "site-packages", "MATERIAL_BASE", "dist", "build", "__pycache__", ".next", "vendor",
         "backup", "_backup", "tests", "test", "testes", "docs", "assets", "capturas", "outputs", ".github", "static", "img", "imagens"}
UI = re.compile(r"^(tkinter|PyQt\d|PySide\d|customtkinter|flask|fastapi|kivy|pygame|webview|streamlit|gradio|wx)")
DICA = re.compile(r"(motor|engine|nucleo|core|analis|calcul|gerador|gera|simul|otimiz|padr|grafo|modelo|rede|treino|aprend|predi|previs|detect|segment|classif|cerebro|memoria|regras|formula|receita|estrateg|risco|fisica)", re.I)
MAX_BYTES = 400_000
# código de terceiros e utilitários que não são motor do autor
TERCEIROS = re.compile(r"(^|/)(numpy|scipy|sklearn|scikit[-_]learn|networkx|pandas|matplotlib|torch|torchvision|cv2|PIL|requests|jinja2|argparse|bootstrap|jquery|three|chart\.?js|d3|lodash|react|vue|site-packages|dist-packages|extensions?|chrome[-_]?extension|lib/python[\d.]*)(/|[.-](min\.)?(js|mjs|py)$|[-.]\d)", re.I)
UTILITARIO = re.compile(r"^(DETECTAR|GERAR[-_ ]?ISS|LANCADOR|LANÇADOR)", re.I)
def de_terceiro(rel):
    """Caminho relativo ao programa que é biblioteca de fora, extensão de navegador ou script de instalação."""
    rel = rel.replace("\\", "/"); return bool(TERCEIROS.search(rel) or UTILITARIO.match(rel.rsplit("/", 1)[-1]))
def _py(fp):
    with open(fp, encoding="utf-8", errors="ignore") as f: src = f.read()
    try:
        with warnings.catch_warnings():  # código de terceiros com "\s" e afins não deve inundar o console
            warnings.simplefilter("ignore"); t = ast.parse(src)
    except (SyntaxError, ValueError): return None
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
    with open(fp, encoding="utf-8", errors="ignore") as f: src = f.read()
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
PULAR_MIDIA = {"videos", "video", "fotos", "photos", "musicas", "music", "audio", "audios", "renders", "frames", "datasets", "dataset", "models", "checkpoints", "cache", ".cache", "logs", "temp", "tmp", "recycle.bin", "$recycle.bin", "system volume information", "crashpad"}
def varrer_programa(raiz, limite_s=90, max_arquivos=4000, ignorar=()):
    """Varre UMA vez. Para tudo quando passa do tempo ou do número de arquivos (antes só parava o arquivo da vez e
    continuava andando pela árvore inteira). ignorar: pastas absolutas que não entram (ex.: a própria fábrica)."""
    t0 = time.time(); mods = []; vistos = 0; cortado = None; descartes_cpp = {}; fila_cpp=[]; cortado_cpp=None; ign = {os.path.normcase(os.path.abspath(i)) for i in ignorar}
    for r, ds, fs in os.walk(raiz):
        if time.time() - t0 > limite_s: cortado = f"tempo ({limite_s}s)"; break
        if vistos >= max_arquivos: cortado = f"limite de {max_arquivos} arquivos de código"; break
        ds[:] = [d for d in ds if d not in PULAR and d.lower() not in PULAR_MIDIA and not d.startswith((".", "bak", "_bak", "old", "$"))
                 and os.path.normcase(os.path.abspath(os.path.join(r, d))) not in ign]
        for f in fs:
            raw_ext=f.rsplit(".",1)[-1]; ext=raw_ext.lower()
            if ext in CPP.EXT_CPP:
                fp=os.path.join(r,f);rel=os.path.relpath(fp,raiz)
                if de_terceiro(rel) or CPP.excluido(rel):
                    descartes_cpp["teste_vendor_exclusao"]=descartes_cpp.get("teste_vendor_exclusao",0)+1
                elif len(fila_cpp)<max_arquivos:
                    fila_cpp.append((fp,f,ext,raw_ext))
                else:cortado_cpp="limite de arquivos C/C++"
                continue
            if ext not in ("py", "js", "mjs") or f.endswith(".min.js"): continue
            if time.time() - t0 > limite_s: cortado = f"tempo ({limite_s}s)"; break
            fp = os.path.join(r, f)
            if de_terceiro(os.path.relpath(fp, raiz)): continue
            vistos += 1
            try:
                if os.path.getsize(fp) > MAX_BYTES: continue
                info = _py(fp) if ext == "py" else _js(fp)
            except Exception: continue
            if not info: continue
            info["arquivo"] = os.path.relpath(fp, raiz); info["lingua"] = "Python" if ext == "py" else "JavaScript"
            info["nota"] = nota_modulo(f, info); mods.append(info)
        if cortado: break
    # Legacy scan stays first; C/C++ uses bounded queued paths and only remaining time.
    cpp_n=0;cpp_symbols=0
    for fp,f,ext,raw_ext in fila_cpp:
        if time.time()-t0>limite_s:
            cortado_cpp="tempo restante esgotado";break
        if cpp_symbols>=20000:
            cortado_cpp="limite global de símbolos C/C++";break
        try:info=CPP.analisar_arquivo(fp,raiz)
        except (CPP.LimiteAnalise,UnicodeError,OSError,ValueError):
            descartes_cpp["arquivo_recusado"]=descartes_cpp.get("arquivo_recusado",0)+1;continue
        cpp_symbols+=len(info["simbolos"])
        if cpp_symbols>20000:
            cortado_cpp="limite global de símbolos C/C++";break
        info["arquivo"]=os.path.relpath(fp,raiz)
        info["lingua"]="C" if ext=="c" and raw_ext!="C" else "C/C++" if ext=="h" else "C++"
        info["nota"]=nota_modulo(f,info);mods.append(info);cpp_n+=1
    if cortado and fila_cpp and cortado_cpp is None:cortado_cpp="inventário parcial da varredura legada"
    mods.sort(key=lambda m: -m["nota"])
    estaticos=[m for m in mods if m.get("analise_estatica")]
    sigs={}; arquivos={}
    for m in estaticos:
        arquivos.setdefault(m["hash_fonte_sha256"],[]).append(m["arquivo"].replace("\\","/"))
        for h,g in m["grupos_assinatura"].items():
            a=sigs.setdefault(h,{"assinatura":g["assinatura"],"ocorrencias":[]})
            for o in g["ocorrencias"]:
                a["ocorrencias"].append(dict(o,arquivo=m["arquivo"].replace("\\","/"),
                    hash_fonte_sha256=m["hash_fonte_sha256"]))
    return {"modulos": mods, "segundos": round(time.time() - t0, 1), "total": len(mods), "cortado": cortado,
            "total_extracao_legada":sum(not m.get("analise_estatica") for m in mods),
            "analise_cpp":{"modulos":len(estaticos),"assinaturas":len(sigs),"grupos":sigs,
                "arquivos_sha256":arquivos,"descartes":descartes_cpp,"cortado":cortado_cpp,"estado":"revisao_estatica",
                "prova_executavel":False}}
def hash_arquivo(fp):
    import hashlib
    with open(fp, "rb") as f: return hashlib.sha1(f.read()).hexdigest()
def elegivel_extracao(m):
    # Static inventory NEVER enters the legacy registration/adaptor/proof flow.
    ext=os.path.splitext(str(m.get("arquivo","")))[1].lower()
    return ext in (".py",".js",".mjs") and m.get("lingua") in ("Python","JavaScript") and not m.get("analise_estatica") and m.get("apto_extracao",True) is not False
def candidatos(varredura, maximo=8):
    return [m for m in varredura["modulos"] if elegivel_extracao(m) and m["nota"] >= 2.5][:maximo]
def candidatos_estaticos(varredura,maximo=8):
    """Separate read-only review queue; one identical file SHA per representative."""
    if maximo<=0:return []
    mods=[m for m in varredura["modulos"] if m.get("analise_estatica") and m.get("simbolos") and m.get("estado_analise")=="revisao_estatica"]
    mods.sort(key=lambda m:(-len(m["grupos_assinatura"]),m["arquivo"]))
    out=[];seen=set()
    for m in mods:
        h=m["hash_fonte_sha256"]
        if h not in seen:
            seen.add(h);out.append(m)
        if len(out)>=maximo:break
    return out
EFEITO = re.compile(r"^(install|uninstall|update|upgrade|write|save|salvar|grava|delete|remove|apaga|dump|set_|run$|main$|launch|download|upload|send|envia|open|close|exit|record|log|print|serve|start|stop|cli)", re.I)
def _funcao_principal(m):
    """Escolhe a função que mais parece o 'executar' do motor: nome de motor/análise e com entradas; evita funções com efeito colateral (instalar, gravar, apagar…)."""
    fs = [f for f in m["funcoes"] if not EFEITO.search(f["nome"])] or []
    fs = sorted(fs, key=lambda f: (-bool(DICA.search(f["nome"])), -(1 <= len(f["args"]) <= 4), -len(f["args"])))
    return fs[0] if fs else None
def extrair(programa, raiz_programa, modulo, raiz_motores, banco=None):
    if not elegivel_extracao(modulo):
        raise ValueError("análise estática C/C++: revisão obrigatória, sem extração/registro")
    base = os.path.splitext(os.path.basename(modulo["arquivo"]))[0]
    hs = hash_arquivo(os.path.join(raiz_programa, modulo["arquivo"]))
    if banco:
        ja = banco.q("SELECT dados FROM nos WHERE tipo='arquivo' AND nome=?", (hs,))
        if ja and ja[0]["dados"]:
            sl0 = json.loads(ja[0]["dados"]).get("slug")
            if sl0 and banco.q("SELECT 1 FROM motores WHERE slug=?", (sl0,)):
                p = banco.no("programa", programa, None, 0.2); banco.liga(p, banco.no("motor", banco.q("SELECT nome FROM motores WHERE slug=?", (sl0,))[0]["nome"]), "contém_cópia_de", 0.5)
                return sl0, {"copia_de": sl0}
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
        for i in modulo["imports"][:12]: banco.liga(mm, banco.no("biblioteca", i, None, 0.05), "usa_biblioteca", 0.2)
        banco.liga(mm, banco.no("linguagem", modulo["lingua"], None, 0.05), "escrito_em", 0.1)
        banco.no("arquivo", hs, {"slug": sl, "programa": programa, "arquivo": modulo["arquivo"]})
        if conc[0] != "geral" and modulo["doc"]:  # aprende vocabulário: palavras da documentação do módulo → conceito (peso baixo)
            stop = set("para como sobre entre quando sendo with from that this the and returns return class function module".split())
            ws = [w for w in dict.fromkeys(re.findall(r"[a-z]{5,}", norm(modulo["doc"]))) if w not in stop][:12]
            cn = banco.no("conceito", conc[0], None, 0.05)
            for w in ws: banco.liga(banco.no("palavra", w, None, 0.02), cn, "indica", 0.1)
    c["hash_fonte"] = hs; C.gravar(pasta, c)
    return sl, c
def _alvo_import(pasta, arquivo_original):
    """Acha o arquivo dentro de fonte/ e devolve (pasta para o sys.path, nome do módulo com pontos) respeitando pacotes."""
    fonte = os.path.join(pasta, "fonte"); arquivo_original = arquivo_original.replace("\\", "/")
    fp = os.path.join(fonte, *arquivo_original.split("/"))
    if not os.path.exists(fp): fp = os.path.join(fonte, arquivo_original.rsplit("/", 1)[-1])
    partes = [os.path.splitext(os.path.basename(fp))[0]]; d = os.path.dirname(fp)
    while os.path.exists(os.path.join(d, "__init__.py")) and os.path.normpath(d) != os.path.normpath(fonte):
        partes.insert(0, os.path.basename(d)); d = os.path.dirname(d)
    return os.path.relpath(d, pasta).replace("\\", "/"), ".".join(partes)
GUARDA = r'''
# --- guarda do MOTRIZ: este motor roda sem poder gravar/apagar arquivos, abrir processos ou usar a rede ---
import sys as _s
_s.dont_write_bytecode = True
_BLOQ = ("os.remove", "os.rmdir", "os.rename", "os.replace", "os.mkdir", "os.makedirs", "os.chmod", "os.chown", "os.link", "os.symlink",
         "os.truncate", "os.utime", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.startfile", "os.kill", "os.fork",
         "shutil.rmtree", "shutil.move", "shutil.copyfile", "shutil.make_archive", "subprocess.Popen", "_winapi.CreateProcess",
         "socket.connect", "socket.bind", "socket.sendto", "socket.getaddrinfo", "urllib.Request", "winreg.", "webbrowser.open")
def _guarda(ev, args):
    if ev == "open":
        modo = args[1] if len(args) > 1 else "r"; flags = args[2] if len(args) > 2 else 0
        if (isinstance(modo, str) and any(c in modo for c in "wax+")) or (isinstance(flags, int) and flags & 0o3 or (isinstance(flags, int) and flags & 0o100)):
            raise PermissionError("bloqueado pelo MOTRIZ: gravar arquivo")
    elif ev.startswith(_BLOQ): raise PermissionError("bloqueado pelo MOTRIZ: " + ev)
_s.addaudithook(_guarda)
# --- fim da guarda ---
'''
def gerar_adaptador(pasta, guarda=False):
    """Cria motor.py que chama a função principal do módulo (extraído ou código real importado; só Python). Roda isolado nas provas."""
    c = C.ler(pasta)
    if c.get("linguagem") != "Python" or not c.get("funcao_principal"):
        return False, "adaptador automático só para módulo Python com função pública"
    raiz_rel, mod = _alvo_import(pasta, c["arquivo_original"])
    tipos = {e["nome"]: e["tipo"] for e in c.get("entradas", []) if e.get("tipo") in ("numero", "texto", "lista", "lista_numeros", "objeto", "booleano", "array")}
    rotulo = f"{c['arquivo_original']} ({c.get('programa') or c['nome']})".replace("\\", "/").replace('"', "'")
    code = f'''"""Adaptador gerado pelo MOTRIZ: expõe {c["funcao_principal"]}() de {rotulo} como motor."""
{GUARDA if guarda or c.get("sandbox") else ""}import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *{raiz_rel.split("/")!r}))
def _json(o):
    if hasattr(o, "tolist"): return o.tolist()
    if isinstance(o, dict): return {{str(k): _json(v) for k, v in o.items()}}
    if isinstance(o, (list, tuple, set)): return [_json(x) for x in o]
    if hasattr(o, "item") and callable(getattr(o, "item")):
        try: return o.item()
        except Exception: pass
    return o
def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {{"erro": "entrada precisa ser um objeto"}}
    faltam = [k for k in {[e["nome"] for e in c["entradas"] if e.get("obrigatorio", True)]!r} if entrada.get(k) is None]
    if faltam: return {{"erro": "faltam entradas: " + ", ".join(faltam)}}
    for k, t in {tipos!r}.items():
        v = entrada.get(k)
        if v is None: continue
        ok = {{"numero": isinstance(v, (int, float)) and not isinstance(v, bool), "texto": isinstance(v, str), "lista": isinstance(v, list),
              "lista_numeros": isinstance(v, list) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v),
              "objeto": isinstance(v, dict), "booleano": isinstance(v, bool), "array": isinstance(v, list)}}.get(t, True)
        if not ok: return {{"erro": f"entrada '{{k}}' precisa ser {{t}}"}}
        if t == "array":
            try:
                import numpy as _np; entrada = dict(entrada); entrada[k] = _np.asarray(v, dtype=float)
            except Exception as x: return {{"erro": f"entrada '{{k}}' não vira array numérico: {{x}}"}}
    try:
        import importlib
        alvo = importlib.import_module({mod!r})
        return {{"resultado": _json(alvo.{c["funcao_principal"]}(**entrada))}}
    except Exception as x:
        return {{"erro": f"{{type(x).__name__}}: {{x}}"}}
'''
    open(os.path.join(pasta, "motor.py"), "w", encoding="utf-8").write(code)
    return True, "adaptador criado: motor.py chama " + c["funcao_principal"]
