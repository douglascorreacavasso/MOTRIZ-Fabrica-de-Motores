"""Contrato padrão de motor (motor.json) e utilidades para rodar motores isolados."""
import json, os, subprocess, sys, re, unicodedata
TIPOS = {"numero", "inteiro", "texto", "lista", "lista_numeros", "objeto", "booleano", "qualquer"}
OBRIG = ["nome", "versao", "categoria", "descricao", "entradas", "saidas"]
def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "motor"
def validar(c):
    """Devolve problemas estruturais sem lançar exceção para documentos JSON inválidos."""
    if not isinstance(c, dict):
        return ["contrato deve ser um objeto JSON"]
    p = []
    for k in OBRIG:
        if k not in c: p.append(f"falta o campo '{k}'")
    for lado in ("entradas", "saidas"):
        itens = c.get(lado, [])
        if not isinstance(itens, list):
            p.append(f"{lado} deve ser lista")
            continue
        nomes = set()
        for i, e in enumerate(itens):
            nome = e.get("nome") if isinstance(e, dict) else None
            if not isinstance(nome, str) or not nome.strip():
                p.append(f"{lado}[{i}] sem nome válido")
                continue
            if nome in nomes: p.append(f"{lado}.{nome}: nome duplicado")
            nomes.add(nome)
            tipo = e.get("tipo", "qualquer")
            if not isinstance(tipo, str) or tipo not in TIPOS:
                p.append(f"{lado}.{nome}: tipo '{tipo}' desconhecido")
    parametros = c.get("parametros", [])
    if not isinstance(parametros, list):
        p.append("parametros deve ser lista")
        parametros = []
    nomes = set()
    for pr in parametros:
        nome = pr.get("nome") if isinstance(pr, dict) else None
        if not isinstance(nome, str) or not nome.strip() or "padrao" not in pr:
            p.append("parâmetro sem nome válido ou padrão")
            continue
        if nome in nomes: p.append(f"parâmetro {nome}: nome duplicado")
        nomes.add(nome)
        if "faixa" in pr and isinstance(pr["padrao"], (int, float)):
            faixa = pr["faixa"]
            if not isinstance(faixa, list) or len(faixa) != 2 or not all(isinstance(x, (int, float)) for x in faixa):
                p.append(f"parâmetro {nome}: faixa inválida")
            elif not (faixa[0] <= pr["padrao"] <= faixa[1]):
                p.append(f"parâmetro {nome}: padrão fora da faixa")
    if not re.match(r"^\d+\.\d+\.\d+", str(c.get("versao", ""))): p.append("versão fora do padrão X.Y.Z")
    return p
def ler(pasta):
    with open(os.path.join(pasta, "motor.json"), encoding="utf-8") as f: return json.load(f)
def gravar(pasta, c):
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "motor.json"), "w", encoding="utf-8") as f: json.dump(c, f, ensure_ascii=False, indent=2)
def parametros_padrao(c):
    return {p["nome"]: p["padrao"] for p in c.get("parametros", [])}
EXEC = os.path.join(os.path.dirname(__file__), "executor.py")
EXEC_JS = os.path.join(os.path.dirname(__file__), "executor.mjs")
def arquivo_motor(pasta):
    """Arquivo executável do motor: motor.py (Python) ou motor.mjs (JavaScript, precisa do Node). None = só registro."""
    return next((f for f in (os.path.join(pasta, n) for n in ("motor.py", "motor.mjs")) if os.path.exists(f)), None)
_versao_node = {}
def _node():
    """(caminho do Node, None) quando ele serve para a guarda; senão (None, o que falta). Guarda a resposta por executável encontrado."""
    import shutil
    no = shutil.which("node")
    if not no: return None, "este motor é JavaScript e o Node.js não está instalado neste PC (nodejs.org, versão 22.15 ou mais nova)"
    chave = (no, os.path.getmtime(no))
    if chave not in _versao_node:
        try: _versao_node[chave] = subprocess.run([no, "--version"], capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
        except (OSError, subprocess.SubprocessError) as e: return None, f"o Node.js deste PC não respondeu ({type(e).__name__})"
    v = _versao_node[chave]; n = tuple(int(x) for x in re.findall(r"\d+", v)[:2])
    if n < (22, 15) or (23, 0) <= n < (23, 5): return None, f"o Node.js deste PC é {v or 'desconhecido'}; a guarda de segurança precisa da versão 22.15 ou mais nova (na linha 23, da 23.5)"
    return no, None
def falta_para_rodar(pasta):
    """O que falta NESTE PC para o motor rodar (ex.: Node.js), ou None. Não é defeito do motor: não conta como prova reprovada."""
    return _node()[1] if (arquivo_motor(pasta) or "").endswith(".mjs") else None
def _comando_js(pasta):
    """Node com a guarda ligada: só lê a pasta do motor; não grava, não abre processo. A rede é desligada no executor.mjs."""
    no, falta = _node()
    if falta: return None, falta
    ler_ = [f"--allow-fs-read={os.path.realpath(p)}" for p in (pasta, EXEC_JS)]
    return [no, "--permission", *ler_, os.path.realpath(EXEC_JS), os.path.realpath(pasta)], None
def rodar(pasta, lote, limite_s=20):
    """Executa um lote de chamadas num processo isolado (python -I) com tempo limite."""
    arq = arquivo_motor(pasta)
    if not arq: return {"erro_carga": "este motor não tem motor.py nem motor.mjs executável (só registro/fonte extraída)"}
    try:
        if arq.endswith(".mjs"):
            cmd, falta = _comando_js(pasta)
            if falta: return {"erro_carga": falta}
        else: cmd = [sys.executable, "--motriz-executor", pasta] if getattr(sys, "frozen", False) else [sys.executable, "-I", "-B", EXEC, pasta]
        r = subprocess.run(cmd, input=json.dumps({"lote": lote}), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                           capture_output=True, text=True, timeout=limite_s, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return {"erro_carga": f"passou do limite de {limite_s}s"}
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return {"erro_carga": (r.stderr or r.stdout or "sem saída")[-600:]}
