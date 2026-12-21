"""Comparação descritiva pareada de criativos; sem inferência causal."""
from collections import defaultdict
from datetime import date
from .campanhas import digest, texto


def comparar(d):
    if not isinstance(d, dict):
        raise ValueError("Pedido inválido.")
    produto = texto(d, "produto_id")
    canal = texto(d, "canal")
    atributo = texto(d, "atributo")
    a = texto(d, "valor_a")
    b = texto(d, "valor_b")
    if a == b:
        raise ValueError("Valores devem ser distintos.")
    inicio = date.fromisoformat(texto(d, "inicio"))
    fim = date.fromisoformat(texto(d, "fim"))
    if inicio > fim or (fim-inicio).days > 365:
        raise ValueError("Janela inválida.")
    metrica = d.get("metrica")
    if metrica not in ("ctr", "conversao_por_clique"):
        raise ValueError("Métrica incompatível.")
    natureza = d.get("natureza")
    if natureza not in ("demonstrativo", "proprio_autorizado"):
        raise ValueError("Declare a natureza dos dados.")
    lote = d.get("observacoes")
    if not isinstance(lote, list) or not 1 <= len(lote) <= 10000:
        raise ValueError("Informe 1 a 10000 observações.")
    vistos, grupos = {}, defaultdict(dict)
    for r in lote:
        if not isinstance(r, dict):
            raise ValueError("Observação inválida.")
        if texto(r, "produto_id") != produto or texto(r, "canal") != canal:
            raise ValueError("Produto ou canal fora do escopo.")
        if r.get("natureza") != natureza:
            raise ValueError("Não misture dados demonstrativos e próprios.")
        if r.get("unidade") != "eventos_unicos_por_dia":
            raise ValueError("Unidade incompatível.")
        dia = date.fromisoformat(texto(r, "dia"))
        if not inicio <= dia <= fim:
            raise ValueError("Data fora da janela.")
        id_ = texto(r, "origem_id")
        contexto = texto(r, "contexto_id")
        campanha = texto(r, "campanha_id")
        valor = texto(r, "valor")
        if valor not in (a, b):
            raise ValueError("Valor de atributo inesperado.")
        n, k = r.get("expostos"), r.get("eventos")
        if any(x is not None and (type(x) is not int or not 0 <= x <= 10**12) for x in (n, k)):
            raise ValueError("Contagem inválida.")
        if n is not None and k is not None and k > n:
            raise ValueError("Eventos excedem o denominador.")
        row = (campanha, contexto, dia.isoformat(), valor, n, k)
        if id_ in vistos:
            if vistos[id_] != row:
                raise ValueError("Conflito de origem.")
            continue
        vistos[id_] = row
        chave = (campanha, contexto, dia.isoformat())
        if valor in grupos[chave]:
            raise ValueError("Mais de uma linha por contexto, dia e valor.")
        grupos[chave][valor] = (n, k)
    pares = []
    for chave, g in sorted(grupos.items()):
        if a not in g or b not in g:
            continue
        na, ka = g[a]
        nb, kb = g[b]
        if not na or not nb or ka is None or kb is None:
            continue
        pares.append((chave, na, ka, nb, kb))
    taxas = None
    if pares:
        na = sum(p[1] for p in pares)
        ka = sum(p[2] for p in pares)
        nb = sum(p[3] for p in pares)
        kb = sum(p[4] for p in pares)
        efeitos = [100*(p[4]/p[3]-p[2]/p[1]) for p in pares]
        taxas = {"expostos_a": na, "eventos_a": ka, "expostos_b": nb,
                 "eventos_b": kb, "taxa_a_pct": 100*ka/na,
                 "taxa_b_pct": 100*kb/nb,
                 "media_diferencas_pareadas_pp": sum(efeitos)/len(efeitos),
                 "pares_favoraveis_a": sum(e < 0 for e in efeitos),
                 "pares_favoraveis_b": sum(e > 0 for e in efeitos)}
    estado = "E0_dados_insuficientes" if not pares else "E1_observacao"
    if len(pares) >= 5 and len({p[0][0] for p in pares}) >= 2:
        estado = "E2_indicio_descritivo" if (taxas["pares_favoraveis_a"] == len(pares) or taxas["pares_favoraveis_b"] == len(pares)) else "E1_observacao"
    out = {"tipo": "PatternReport", "schema_version": "1.0",
           "produto_id": produto, "canal": canal, "atributo": atributo,
           "valor_a": a, "valor_b": b, "inicio": inicio.isoformat(),
           "fim": fim.isoformat(), "natureza": natureza, "metrica": metrica,
           "observacoes_distintas": len(vistos), "pares_validos": len(pares),
           "pares_excluidos": len(grupos)-len(pares),
           "campanhas_distintas": len({p[0][0] for p in pares}),
           "taxas": taxas, "evidencia": estado,
           "recomendacao": "Formule uma hipótese e planeje A/B controlado antes de alterar campanhas." if pares else "Colete pares comparáveis com denominadores completos.",
           "metodo": "Pareamento declarado por campanha, contexto e dia; média de diferenças com peso igual por par; taxas agregadas apenas descritivas.",
           "limite": "Contexto e denominadores declarados, não auditados. Pares podem ser dependentes. E2 é triagem heurística, não significância, causalidade ou vencedor. Dados de aula não são evidência real."}
    out["report_id"] = digest(out)
    return out
