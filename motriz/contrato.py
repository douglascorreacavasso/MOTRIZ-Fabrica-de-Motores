"""Contrato padrão de motor (motor.json) e utilidades para rodar motores isolados."""
import json, os, subprocess, sys, re, unicodedata
TIPOS = {"numero", "inteiro", "texto", "lista", "lista_numeros", "objeto", "booleano", "qualquer"}
OBRIG = ["nome", "versao", "categoria", "descricao", "entradas", "saidas"]
def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "motor"
def validar(c):
    """Devolve lista de problemas (vazia = contrato válido)."""
    p = []
    for k in OBRIG:
        if k not in c: p.append(f"falta o campo '{k}'")
    for lado in ("entradas", "saidas"):
        for i, e in enumerate(c.get(lado, [])):
            if not isinstance(e, dict) or "nome" not in e: p.append(f"{lado}[{i}] sem nome"); continue
            if e.get("tipo", "qualquer") not in TIPOS: p.append(f"{lado}.{e['nome']}: tipo '{e.get('tipo')}' desconhecido")
    for pr in c.get("parametros", []):
        if "nome" not in pr or "padrao" not in pr: p.append("parâmetro sem nome ou padrão")
        elif "faixa" in pr and isinstance(pr["padrao"], (int, float)):
            a, b = pr["faixa"]
            if not (a <= pr["padrao"] <= b): p.append(f"parâmetro {pr['nome']}: padrão fora da faixa")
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
def rodar(pasta, lote, limite_s=20):
    """Executa um lote de chamadas num processo isolado (python -I) com tempo limite."""
    if not os.path.exists(os.path.join(pasta, "motor.py")):
        return {"erro_carga": "este motor não tem motor.py executável (só registro/fonte extraída)"}
    try:
        cmd = [sys.executable, "--motriz-executor", pasta] if getattr(sys, "frozen", False) else [sys.executable, "-I", "-B", EXEC, pasta]
        r = subprocess.run(cmd, input=json.dumps({"lote": lote}), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                           capture_output=True, text=True, timeout=limite_s, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return {"erro_carga": f"passou do limite de {limite_s}s"}
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return {"erro_carga": (r.stderr or r.stdout or "sem saída")[-600:]}
