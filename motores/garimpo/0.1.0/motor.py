"""GARIMPO: Frankenstein montado de baixarvideos-detector, pesquisadorregras-rede, marketronutil.
Lê o HTML de uma página, separa os vídeos, tira os endereços perigosos e ordena pelo que tem a ver com o alvo."""
import re, p_det, p_rede, p_txt
def seguro(u):
    try: h = p_rede.separar(u).hostname
    except ValueError: return False
    if h == "localhost" or h.endswith((".local", ".internal")): return False
    try: return not (p_rede.ip_sensivel(h) or h.startswith(("10.", "192.168.")) or re.match(r"172\.(1[6-9]|2\d|3[01])\.", h))
    except ValueError: return True
def calcular(e, p):
    for k in ("html", "url", "alvo"):
        if not isinstance(e.get(k), str) or not e[k].strip(): raise ValueError(f"'{k}' precisa ser texto")
    pg = p_det.analisar_html(e["html"], e["url"]); alvo = set(p_txt.tokens(e["alvo"])); bons, barrados = [], []
    for c in pg.candidatos:
        if not seguro(c.url): barrados.append(c.url); continue
        i = e["html"].find(c.url.rsplit("/", 1)[-1]); perto = re.sub(r"<[^>]+>", " ", e["html"][max(0, i - 200):i + 200]) if i >= 0 else ""
        bons.append((len(alvo & set(p_txt.tokens(c.url + " " + perto))) / max(1, len(alvo)), c.url))
    bons.sort(key=lambda t: (-t[0], t[1]))
    return {"titulo": pg.titulo, "do_alvo": bool(alvo & set(p_txt.tokens(pg.titulo))), "videos": [{"url": u, "liga_com_alvo": round(n, 3)} for n, u in bons], "barrados": sorted(barrados)}

def executar(entrada, parametros=None):
    if not isinstance(entrada, dict): return {"erro": "entrada precisa ser um objeto"}
    try: return calcular(entrada, parametros or {})
    except Exception as x: return {"erro": f"{type(x).__name__}: {x}"}
