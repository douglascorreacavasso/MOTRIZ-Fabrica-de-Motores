# -*- coding: utf-8 -*-
"""Gera dados/catalogo.json a partir do catálogo REAL do Nerael (só lê; não altera nada do Nerael).

Fontes (pasta ARCH-NEURAL 3D-MNLS v3\\catalogo):
  - NERAEL_CATALOGO_MESTRE_CONSOLIDADO_2026-09-29.json  -> taxonomia oficial de 30 níveis, 1.000 átomos (N01),
                                                          445 estruturas validadas (com tax_level)
  - NERAEL_CATALOGO_VIVO.xlsx (aba Programas)           -> 21.085 componentes com faixa N1-N30

Regras:
  * N01 (Núcleo Atômico) = os 1.000 átomos de cor, com HEX, pais e proporção (é a álgebra das cores).
  * N02..N30 = componentes do catálogo vivo + estruturas validadas, com o nome repetido contado uma vez só
    (o catálogo vivo tem 13.571 cópias de "Capacidade de composicao profunda em verificacao" na N03, por exemplo).
  * Nenhum item é inventado aqui. Níveis sem nada no catálogo ficam vazios: no jogo, tudo o que nascer neles
    é "nova descoberta".

Uso:  python ferramentas/gerar_catalogo.py  [pasta_do_catalogo]
Autoria: infraestrutura escrita por Claude (16/11/2026) a pedido do doug. Não é aprendizado do Nerael.
"""
import hashlib
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CAT = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\catalogo"
MESTRE = os.path.join(CAT, "NERAEL_CATALOGO_MESTRE_CONSOLIDADO_2026-09-29.json")
VIVO = os.path.join(CAT, "NERAEL_CATALOGO_VIVO.xlsx")

TRAD = {
    "detector": "Detector", "executor": "Executor", "verifier": "Verificador", "conversation": "conversa",
    "directive": "diretiva", "file": "arquivo", "identity": "identidade", "image_analysis": "análise de imagem",
    "image_edit": "edição de imagem", "image_generation": "geração de imagem", "latency": "latência",
    "memory": "memória", "multimodal": "multimodal", "tool_routing": "rotas de ferramentas", "user": "usuário",
}


def sha(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def curto(t, n=170):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    t = re.sub(r"\s*\|\s*\[[A-Z0-9-]+\].*$", "", t)          # tira o carimbo técnico "| [ISH-01] QUARANTINED_..."
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def bonito(nome):
    """detector_image_edit_n8 -> 'Detector · edição de imagem'. Nomes já legíveis ficam como estão."""
    m = re.match(r"^(detector|executor|verifier)_(.+?)_n\d+$", nome or "")
    if m:
        return "%s · %s" % (TRAD[m.group(1)], TRAD.get(m.group(2), m.group(2).replace("_", " ")))
    if re.match(r"^[a-z0-9_]+$", nome or "") and "_" in nome:
        return nome.replace("_", " ").strip().capitalize()
    return (nome or "").strip()


def proporcao(txt, n):
    """'95% Verm / 5% Bco' -> [0.95, 0.05]; '1:2:5' -> [1/8,2/8,5/8]; '1:1' / '50% / 50%' -> iguais."""
    t = str(txt or "")
    nums = [float(x) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s*%", t.replace(",", "."))]
    if len(nums) != n:
        m = re.match(r"^\s*(\d+(?:\.\d+)?)(?:\s*:\s*(\d+(?:\.\d+)?))+", t)
        if m:
            nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", t.split("(")[0])][:n]
    if len(nums) != n or sum(nums) <= 0:
        return [round(1.0 / n, 4)] * n
    s = sum(nums)
    return [round(x / s, 4) for x in nums]


def main():
    mestre = json.load(open(MESTRE, encoding="utf-8"))
    tax = [{"n": int(t["Nível"]), "cod": t["Código"], "nome": t["Nome oficial"]} for t in mestre["taxonomy_30_levels"]]

    atomos = []
    # alguns átomos citam os pais pelo código do nó ("n_rc3_atom_azl_00") em vez do ID ("AZL-00"): traduz (25/11)
    por_no = {str(a.get("Node ID") or "").strip(): a["ID"] for a in mestre["atoms"]["canonical_1000_from_xlsx"] if a.get("Node ID")}
    for a in mestre["atoms"]["canonical_1000_from_xlsx"]:
        pais = [por_no.get(p.strip(), p.strip()) for p in str(a.get("Pais / ingredientes") or "").split("|") if p.strip()]
        atomos.append({
            "id": a["ID"], "nome": a["Nome"], "hex": (a["HEX"] or "#888888").upper(),
            "nucleo": a.get("Núcleo cognitivo") or "", "funcao": curto(a.get("Função / descrição"), 220),
            "pais": pais, "prop": proporcao(a.get("Proporção"), len(pais)) if pais else [],
            "propTxt": a.get("Proporção") or "", "status": a.get("Status") or "",
        })

    niveis = {str(n): [] for n in range(2, 31)}
    vistos = {str(n): {} for n in range(2, 31)}

    def add(nivel, ident, nome, cat, desc, origem):
        if nivel is None:
            return
        try:
            n = int(str(nivel).upper().lstrip("N"))
        except ValueError:
            return
        if n < 2 or n > 30:
            return
        k = str(n)
        chave = (nome or "").strip().lower()
        if not chave:
            return
        if chave in vistos[k]:
            vistos[k][chave]["copias"] += 1
            return
        item = {"id": str(ident), "nome": bonito(nome), "orig": nome, "cat": cat or "", "desc": curto(desc),
                "fonte": origem, "copias": 1}
        vistos[k][chave] = item
        niveis[k].append(item)

    for e in mestre["structures"]["master_validated_445"]:
        add(e.get("tax_level"), e.get("id"), e.get("canonical_name"), e.get("kind"), e.get("mission"), "estruturas_validadas_445")

    total_vivo = 0
    if os.path.exists(VIVO):
        import openpyxl
        wb = openpyxl.load_workbook(VIVO, read_only=True)
        ws = wb["Programas"]
        for r in ws.iter_rows(values_only=True, min_row=2):
            total_vivo += 1
            add(r[3], r[0], r[1], r[2], r[8], "catalogo_vivo")

    for k in niveis:
        niveis[k].sort(key=lambda x: (x["nome"].lower(), x["id"]))

    saida = {
        "versao": "CATALOGO_JOGO_V1_2026-11-16",
        "autoria": "Gerado por ferramentas/gerar_catalogo.py (infraestrutura do Claude). Itens 100% do catálogo real do Nerael.",
        "fontes": [
            {"arquivo": os.path.basename(MESTRE), "sha256": sha(MESTRE)},
            {"arquivo": os.path.basename(VIVO), "sha256": sha(VIVO) if os.path.exists(VIVO) else None, "linhas": total_vivo},
        ],
        "taxonomia": tax,
        "atomos": atomos,
        "niveis": niveis,
        "contagem": {"N01": len(atomos), **{"N%02d" % int(k): len(v) for k, v in niveis.items()}},
    }
    os.makedirs(os.path.join(RAIZ, "dados"), exist_ok=True)
    destino = os.path.join(RAIZ, "dados", "catalogo.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    print("gravado", destino, os.path.getsize(destino), "bytes")
    # cópia em .js para quem abre o index.html direto do disco (file://, onde o navegador bloqueia o .json)
    destino_js = os.path.join(RAIZ, "dados", "catalogo.js")
    with open(destino_js, "w", encoding="utf-8") as f:
        f.write("/* gerado por ferramentas/gerar_catalogo.py: mesmo conteúdo de catalogo.json */\nwindow.CATALOGO_NERAEL=")
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("gravado", destino_js, os.path.getsize(destino_js), "bytes")
    print(json.dumps(saida["contagem"], ensure_ascii=False))


if __name__ == "__main__":
    main()
