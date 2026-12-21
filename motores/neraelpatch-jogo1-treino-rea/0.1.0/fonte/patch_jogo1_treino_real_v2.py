# -*- coding: utf-8 -*-
"""
patch_jogo1_treino_real_v2.py — ARCH-NEURAL v2.0
=========================================================================
PATCH TREINO REAL v2 — Versão ROBUSTA (regex + diagnóstico)
=========================================================================

DIFERENÇA PARA v1:
   v1 usava string-matching exato → falhava se espaçamento/aspas/comentários
   estivessem ligeiramente diferentes do esperado.

   v2 usa REGEX flexível + diagnóstico claro: se algo falhar, mostra
   EXATAMENTE qual trecho do seu arquivo NÃO bate com o esperado.
   Quando uma anchor falha, te mostra:
     - O que estava procurando
     - O que existe no seu arquivo na região aproximada
     - O que está diferente

O QUE O PATCH FAZ (igual v1):
  Quando modo_nucleos=True:
    • IGNORA FALHA_CRITICA
    • IGNORA subir/descer nível
    • Roda os N testes do começo ao fim

  Também adiciona comando "fixo":
    ativar benchmark fixo nivel 10 testes 100

PRÉ-REQUISITOS:
   - patch_jogo1_modo_nucleos_C.py aplicado (precisa de self.modo_nucleos)
   - REINICIAR Nerael após aplicar

USO:
   python patch_jogo1_treino_real_v2.py --dry         # preview
   python patch_jogo1_treino_real_v2.py --diagnose    # diagnóstico detalhado
   python patch_jogo1_treino_real_v2.py               # aplicar
   python patch_jogo1_treino_real_v2.py --revert      # desfazer

⚠️  REINICIE A NERAEL APÓS APLICAR  ⚠️
=========================================================================
"""
from __future__ import annotations

import argparse
import ast
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

G   = "\033[92m"; Y = "\033[93m"; C = "\033[96m"; R = "\033[91m"
B   = "\033[1m";  X = "\033[0m";  DIM = "\033[2m"

MARKER = "# === PATCH-TREINO-REAL-V1 ==="

PATH_AB_REL = Path("utils") / "auto_benchmark.py"


# ════════════════════════════════════════════════════════════════════════
# SUBSTITUIÇÕES VIA REGEX (cada uma é tolerante a espaçamento)
# ════════════════════════════════════════════════════════════════════════

# (1) DEFAULTS: adicionar 'modo_fixo': False após 'modo_nucleos'
#
# Procura: linha com "modo_nucleos" seguido de False (com comentário arbitrário),
# antes do fechamento "}" do dict opcoes.
#
# Regex captura toda a linha do modo_nucleos com indentação.

RE_DEFAULTS = re.compile(
    r'(^([ \t]*)"modo_nucleos":\s*False,?[^\n]*\n)',
    re.MULTILINE
)


def patch_defaults(content: str) -> tuple[str, bool, str]:
    """Adiciona 'modo_fixo': False logo após 'modo_nucleos'."""
    # Idempotência
    if re.search(r'"modo_fixo":\s*False', content):
        return content, True, "já aplicado (modo_fixo já no dict)"

    m = RE_DEFAULTS.search(content)
    if not m:
        return content, False, "linha 'modo_nucleos': False NÃO encontrada"

    linha_nucleos = m.group(1)
    indent = m.group(2)
    nova_linha = f'{indent}"modo_fixo":     False,  # === PATCH-TREINO-REAL-V1 === trava nível\n'
    novo = content.replace(linha_nucleos, linha_nucleos + nova_linha, 1)
    return novo, True, "ok"


# (2) PARSER TOKEN: adicionar handler de 'fixo'/'travado'/'pinned'
#
# Procura: bloco "elif tok in (...nucleos, nucleus,...)" seguido pelo body
# até a linha "opcoes['modo_nucleos'] = True" inclusive.

RE_TOKEN_NUCLEOS = re.compile(
    r'(^([ \t]*)elif\s+tok\s+in\s+\([^)]*"nucleos"[^)]*\):[^\n]*\n'
    r'(?:\2[ \t]+[^\n]*\n)+'
    r'\2[ \t]+opcoes\["modo_nucleos"\]\s*=\s*True[^\n]*\n)',
    re.MULTILINE
)


def patch_token(content: str) -> tuple[str, bool, str]:
    """Adiciona handler de token 'fixo' após o handler de 'nucleos'."""
    if re.search(r'opcoes\["modo_fixo"\]\s*=\s*True', content):
        return content, True, "já aplicado (token modo_fixo presente)"

    m = RE_TOKEN_NUCLEOS.search(content)
    if not m:
        return content, False, "bloco 'elif tok in (...nucleos...)' NÃO encontrado"

    bloco_nucleos = m.group(1)
    indent = m.group(2)
    novo_bloco = (
        bloco_nucleos
        + f'{indent}elif tok in ("fixo", "travado", "pinned", "fix", "trava"):\n'
        + f'{indent}    # === PATCH-TREINO-REAL-V1 ===\n'
        + f'{indent}    # Modo fixo: trava o nível inicial, ignora FALHA_CRITICA.\n'
        + f'{indent}    opcoes["modo_fixo"] = True\n'
    )
    return content.replace(bloco_nucleos, novo_bloco, 1), True, "ok"


# (3) ASSINATURA __init__: adicionar 'modo_fixo: bool = False,' antes de **_extra_kwargs
#
# Procura: linha "modo_nucleos: ..." seguida de linha "**_extra_kwargs".

RE_INIT_SIG = re.compile(
    r'(^([ \t]*)modo_nucleos:\s*bool\s*=\s*False,[^\n]*\n)'
    r'(\2\*\*_extra_kwargs,)',
    re.MULTILINE
)


def patch_init_sig(content: str) -> tuple[str, bool, str]:
    """Adiciona modo_fixo na assinatura do __init__."""
    if re.search(r'modo_fixo:\s*bool\s*=\s*False', content):
        return content, True, "já aplicado (modo_fixo na assinatura)"

    m = RE_INIT_SIG.search(content)
    if not m:
        return content, False, "assinatura __init__ (linha modo_nucleos + **_extra_kwargs) NÃO encontrada"

    linha_nucleos = m.group(1)
    indent        = m.group(2)
    linha_extra   = m.group(3)
    nova_linha = f'{indent}modo_fixo:     bool = False,  # === PATCH-TREINO-REAL-V1 ===\n'
    novo = content.replace(linha_nucleos + linha_extra, linha_nucleos + nova_linha + linha_extra, 1)
    return novo, True, "ok"


# (4) CORPO __init__: salvar self.modo_fixo
#
# Procura: bloco "self.modo_nucleos = bool(modo_nucleos) or _flag_from_extra"
# seguido do "if self.modo_nucleos:" e seu body.
# Insere a lógica de modo_fixo logo após.

RE_INIT_BODY = re.compile(
    r'(^([ \t]*)self\.modo_nucleos\s*=\s*bool\(modo_nucleos\)\s*or\s*_flag_from_extra[^\n]*\n'
    r'(?:\2[^\n]*\n)*?'
    r'\2[ \t]+pass\n)',
    re.MULTILINE
)


def patch_init_body(content: str) -> tuple[str, bool, str]:
    """Adiciona bloco self.modo_fixo após bloco self.modo_nucleos."""
    if re.search(r'self\.modo_fixo\s*=', content):
        return content, True, "já aplicado (self.modo_fixo presente)"

    m = RE_INIT_BODY.search(content)
    if not m:
        return content, False, "bloco 'self.modo_nucleos = bool(modo_nucleos)...' NÃO encontrado"

    bloco = m.group(1)
    indent = m.group(2)
    novo_bloco = bloco + (
        f'\n'
        f'{indent}# === PATCH-TREINO-REAL-V1 ===\n'
        f'{indent}# modo_fixo: trava nível, ignora FALHA_CRITICA. Em modo_nucleos\n'
        f'{indent}# ativa AUTOMATICAMENTE (faz sentido — score baixo é esperado).\n'
        f'{indent}try:\n'
        f'{indent}    _fixo_from_extra = bool(_extra_kwargs.get("modo_fixo", False))\n'
        f'{indent}except (NameError, AttributeError):\n'
        f'{indent}    _fixo_from_extra = False\n'
        f'{indent}self.modo_fixo = bool(modo_fixo) or _fixo_from_extra or self.modo_nucleos\n'
        f'{indent}if self.modo_fixo and not self.modo_nucleos:\n'
        f'{indent}    try:\n'
        f'{indent}        print(f"[AutoBenchmark] modo_fixo=True (nivel travado em {{self.nivel_inicial}}/20)")\n'
        f'{indent}    except Exception:\n'
        f'{indent}        pass\n'
    )
    return content.replace(bloco, novo_bloco, 1), True, "ok"


# (5) LOOP: envolver FALHA_CRITICA e subir/descer em "if not self.modo_fixo"
#
# Procura o bloco que tem "if score <= self.FALHA_CRITICA" e "if len(_recentes) >= 3"

RE_LOOP_FALHA = re.compile(
    r'(^([ \t]*)if score <= self\.FALHA_CRITICA:[^\n]*\n'
    r'\2[ \t]+print\([^)]*?\)\n'
    r'\2[ \t]+break\n)',
    re.MULTILINE | re.DOTALL
)

RE_LOOP_NIVEL = re.compile(
    r'(^([ \t]*)if len\(_recentes\) >= 3:[^\n]*\n)',
    re.MULTILINE
)


def patch_loop(content: str) -> tuple[str, bool, str]:
    """Envolve FALHA_CRITICA e subir/descer em 'if not self.modo_fixo'."""
    if "if not self.modo_fixo and score <=" in content:
        return content, True, "já aplicado (FALHA_CRITICA condicionalizado)"

    mod_count = 0

    # FALHA_CRITICA: troca "if score <=" por "if not self.modo_fixo and score <="
    novo = re.sub(
        r'(^([ \t]*))if score <= self\.FALHA_CRITICA:',
        r'\1if not self.modo_fixo and score <= self.FALHA_CRITICA:',
        content,
        count=1,
        flags=re.MULTILINE
    )
    if novo != content:
        mod_count += 1
        content = novo

    # subir/descer: troca "if len(_recentes) >= 3:" por "if not self.modo_fixo and len(_recentes) >= 3:"
    novo = re.sub(
        r'(^([ \t]*))if len\(_recentes\) >= 3:',
        r'\1if not self.modo_fixo and len(_recentes) >= 3:',
        content,
        count=1,
        flags=re.MULTILINE
    )
    if novo != content:
        mod_count += 1
        content = novo

    if mod_count == 0:
        return content, False, "padrões do loop (FALHA_CRITICA + len(_recentes)>=3) NÃO encontrados"
    if mod_count == 1:
        return content, False, f"só {mod_count} de 2 padrões do loop encontrados (procure por FALHA_CRITICA e len(_recentes)>=3)"
    return content, True, "ok"


# ════════════════════════════════════════════════════════════════════════
# Lista das substituições (ordem importa)
# ════════════════════════════════════════════════════════════════════════

PATCHES = [
    ("defaults",       "Adicionar 'modo_fixo': False em opcoes default",      patch_defaults),
    ("token",          "Adicionar handler de token 'fixo' no parser",          patch_token),
    ("init signature", "Adicionar modo_fixo: bool = False na assinatura __init__", patch_init_sig),
    ("init body",      "Adicionar self.modo_fixo no corpo __init__",          patch_init_body),
    ("loop",           "Envolver FALHA_CRITICA e subir/descer em if not modo_fixo", patch_loop),
]


# ════════════════════════════════════════════════════════════════════════
# Utilitários
# ════════════════════════════════════════════════════════════════════════

def banner(text: str, color: str = C) -> None:
    sep = "═" * 72
    print(f"\n{color}{sep}{X}")
    print(f"{color}{B}  {text}{X}")
    print(f"{color}{sep}{X}\n")

def info(m: str): print(f"{C}[i]{X} {m}")
def ok(m: str):   print(f"{G}[OK]{X} {m}")
def warn(m: str): print(f"{Y}[!]{X} {m}")
def err(m: str):  print(f"{R}[X]{X} {m}")
def dim(m: str):  print(f"{DIM}{m}{X}")


def find_root() -> Path:
    candidates = [
        Path.cwd(),
        Path.cwd().parent,
        Path(__file__).parent,
        Path(__file__).parent.parent,
    ]
    for c in candidates:
        if (c / PATH_AB_REL).is_file():
            return c.resolve()
    err(f"Nao encontrei {PATH_AB_REL}.")
    sys.exit(2)


def make_backup(target: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = target.with_suffix(target.suffix + f".bak_treinoreal_v2_{stamp}")
    shutil.copy2(target, bak)
    return bak


def validate_python(content: str, label: str) -> bool:
    try:
        ast.parse(content)
        return True
    except SyntaxError as e:
        err(f"Sintaxe invalida em {label}:")
        err(f"   linha {e.lineno}, col {e.offset}: {e.msg}")
        if e.text:
            err(f"   trecho: {e.text.rstrip()}")
        return False


# ════════════════════════════════════════════════════════════════════════
# Diagnóstico
# ════════════════════════════════════════════════════════════════════════

def do_diagnose() -> int:
    banner("DIAGNÓSTICO — checar o que tá no seu arquivo", Y)
    root = find_root()
    target = root / PATH_AB_REL
    info(f"Arquivo: {target}")

    content = target.read_text(encoding="utf-8")
    if not validate_python(content, target.name):
        return 7

    info(f"Tamanho: {len(content):,} bytes")
    info(f"PATCH C aplicado: {'sim' if 'PATCH-MODO-NUCLEOS-C-V1' in content else 'NÃO'}")
    info(f"PATCH TREINO-REAL v1: {'JÁ APLICADO' if MARKER in content else 'não aplicado'}")
    print()

    # Diagnóstico de cada anchor
    for nome, descr, fn in PATCHES:
        novo, sucesso, motivo = fn(content)
        icone = G + "✓" if sucesso else R + "✗"
        print(f"{icone}{X} {nome:<20} — {motivo}")
        print(f"    {DIM}{descr}{X}")
        if not sucesso:
            # Tenta mostrar trecho relevante do arquivo
            show_relevant_excerpt(content, nome)
        print()

    # Resumo
    total = len(PATCHES)
    ok_count = sum(1 for _, _, fn in PATCHES if fn(content)[1])
    print()
    if ok_count == total:
        ok(f"TODAS as {total} anchors OK — patch pode ser aplicado.")
    else:
        warn(f"{ok_count}/{total} anchors OK — patch falharia.")
        warn("Me manda o trecho do arquivo entre as linhas 1815-1830 e 1955-1975")
        warn("(class AutoBenchmark e o loop) pra eu ajustar o regex.")
    return 0


def show_relevant_excerpt(content: str, anchor_name: str):
    """Mostra trecho do arquivo relevante pra anchor que falhou."""
    lines = content.splitlines()

    if anchor_name == "defaults":
        # Procura "opcoes = {" perto da função parse
        for i, ln in enumerate(lines):
            if "monocromatico" in ln and "False" in ln:
                start = max(0, i - 2)
                end = min(len(lines), i + 8)
                print(f"    {DIM}Trecho do seu arquivo (linhas {start+1}-{end}):{X}")
                for j in range(start, end):
                    print(f"      {DIM}{j+1:5d}: {lines[j]}{X}")
                return

    elif anchor_name == "token":
        for i, ln in enumerate(lines):
            if "monocromatico" in ln and "elif" in ln:
                start = max(0, i)
                end = min(len(lines), i + 12)
                print(f"    {DIM}Trecho do seu arquivo (linhas {start+1}-{end}):{X}")
                for j in range(start, end):
                    print(f"      {DIM}{j+1:5d}: {lines[j]}{X}")
                return

    elif anchor_name == "init signature":
        for i, ln in enumerate(lines):
            if "monocromatico:" in ln and "bool" in ln:
                start = max(0, i - 2)
                end = min(len(lines), i + 5)
                print(f"    {DIM}Trecho do seu arquivo (linhas {start+1}-{end}):{X}")
                for j in range(start, end):
                    print(f"      {DIM}{j+1:5d}: {lines[j]}{X}")
                return

    elif anchor_name == "init body":
        for i, ln in enumerate(lines):
            if "self.modo_nucleos" in ln and "bool(modo_nucleos)" in ln:
                start = max(0, i - 1)
                end = min(len(lines), i + 8)
                print(f"    {DIM}Trecho do seu arquivo (linhas {start+1}-{end}):{X}")
                for j in range(start, end):
                    print(f"      {DIM}{j+1:5d}: {lines[j]}{X}")
                return

    elif anchor_name == "loop":
        for i, ln in enumerate(lines):
            if "FALHA_CRITICA" in ln and "score" in ln:
                start = max(0, i - 1)
                end = min(len(lines), i + 5)
                print(f"    {DIM}Trecho do seu arquivo (linhas {start+1}-{end}):{X}")
                for j in range(start, end):
                    print(f"      {DIM}{j+1:5d}: {lines[j]}{X}")
                return


# ════════════════════════════════════════════════════════════════════════
# Operação
# ════════════════════════════════════════════════════════════════════════

def do_patch(dry: bool) -> int:
    banner("PATCH TREINO REAL v2 — sem FALHA_CRITICA, sem subir/descer", C)
    root = find_root()
    target = root / PATH_AB_REL
    info(f"Target: {target}")

    content = target.read_text(encoding="utf-8")
    if not validate_python(content, target.name + " ORIGINAL"):
        return 7

    if MARKER in content:
        ok("Já aplicado.")
        return 0

    if "PATCH-MODO-NUCLEOS-C-V1" not in content:
        err("PATCH C (modo_nucleos) NÃO está aplicado.")
        err("Aplique patch_jogo1_modo_nucleos_C.py PRIMEIRO.")
        return 40
    ok("PATCH C detectado (pré-requisito ok).")

    # Aplicar cada subpatch em sequência
    novo = content
    falhas = []
    for nome, descr, fn in PATCHES:
        novo_temp, sucesso, motivo = fn(novo)
        if sucesso:
            novo = novo_temp
            ok(f"  {nome}: {motivo}")
        else:
            err(f"  {nome}: {motivo}")
            falhas.append(nome)

    if falhas:
        err(f"\n{len(falhas)} anchor(s) falharam: {falhas}")
        err("Roda 'python patch_jogo1_treino_real_v2.py --diagnose' pra ver detalhes.")
        return 31

    # Adicionar marcador no fim (perto do final do arquivo, mas em comentário)
    if MARKER not in novo:
        # Adicionar como comentário no início da classe AutoBenchmark
        novo = re.sub(
            r'(^class AutoBenchmark:)',
            f'# {MARKER}\n\\1',
            novo,
            count=1,
            flags=re.MULTILINE
        )

    if not validate_python(novo, target.name + " PATCHEADO"):
        err("PATCH ABORTADO: sintaxe inválida no resultado.")
        # Salvar para debug
        debug_path = target.with_suffix(".py.PATCH_DEBUG")
        try:
            debug_path.write_text(novo, encoding="utf-8")
            warn(f"Salvei o resultado inválido em: {debug_path.name}")
        except Exception:
            pass
        return 8

    diff = len(novo) - len(content)
    ok(f"Sintaxe pós-patch validada. Tamanho: {len(content):,} → {len(novo):,} ({diff:+,})")

    if dry:
        warn("[DRY] Não escrevendo.")
        return 0

    bak = make_backup(target)
    ok(f"Backup: {bak.name}")
    target.write_text(novo, encoding="utf-8")

    # Validação final
    if not validate_python(target.read_text(encoding="utf-8"), target.name):
        shutil.copy2(bak, target)
        err("Arquivo gravado inválido — backup restaurado.")
        return 9
    ok("auto_benchmark.py patcheado com sucesso.")
    return 0


def do_revert() -> int:
    banner("REVERT — desfazer treino real v2", Y)
    root = find_root()
    target = root / PATH_AB_REL
    pattern = target.name + ".bak_treinoreal_v2_*"
    backups = sorted(target.parent.glob(pattern))

    # Tenta v1 também
    if not backups:
        pattern = target.name + ".bak_treinoreal_*"
        backups = sorted(target.parent.glob(pattern))

    if not backups:
        warn(f"Sem backup {pattern}.")
        return 0
    latest = backups[-1]
    shutil.copy2(latest, target)
    ok(f"Restaurado: {target.name} <- {latest.name}")
    return 0


POS_HELP = f"""
{C}{B}════════════════════════════════════════════════════════════════════════{X}
{C}{B}  TREINO REAL HABILITADO{X}
{C}{B}════════════════════════════════════════════════════════════════════════{X}

{R}{B}⚠️  REINICIE A NERAEL  ⚠️{X}

{B}NOVOS COMANDOS:{X}
  {Y}ativar benchmark nucleos testes 10000 nivel 3{X}
     → Modo C, trava em nível 3, roda os 10000 SEM PARAR

  {Y}ativar benchmark fixo nivel 10 testes 100{X}
     → Modo LLM mas TRAVA no nível 10

  {Y}ativar benchmark testes 30 nivel 5{X}
     → Modo evolutivo padrão (sobe/desce baseado em score)

{B}EM MODO NÚCLEOS AGORA:{X}
  ✅ FALHA_CRITICA IGNORADA
  ✅ Nível TRAVADO
  ✅ Roda os N testes prometidos

{C}{B}════════════════════════════════════════════════════════════════════════{X}
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="PATCH TREINO REAL v2")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--diagnose", action="store_true",
                    help="Diagnóstico detalhado das anchors")
    args = ap.parse_args()

    if args.diagnose:
        return do_diagnose()
    if args.revert:
        return do_revert()
    rc = do_patch(dry=args.dry)
    if rc == 0 and not args.dry:
        print(POS_HELP)
    return rc


if __name__ == "__main__":
    sys.exit(main())
