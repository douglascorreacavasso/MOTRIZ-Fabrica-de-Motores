"""MOTRIZ — Fábrica de Motores. Rode:  python abrir_motriz.py   (abre o Studio no navegador)
Opções: --porta 8765  --sem-navegador  --programas "C:\\Users\\Douglas\\Documents\\GitHub"  (as outras pastas ficam em Configurações)
        --extrair-todos  (varre todos os programas e extrai os motores sem abrir a tela)
        --exportar-base  (grava dados/base_aprendida.json com tudo que a fábrica aprendeu)
        --ativar-lote  (torna executáveis e prova os motores extraídos que são Python, com guarda de segurança)
        --documentar MOTOR|todos  (gera o documento técnico Word de cada motor em dados/exportados/documentos)"""
import argparse, os, sys, time
RAIZ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, RAIZ)
from motriz.servidor import iniciar
from motriz.servico import Fabrica
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--porta", type=int, default=8765); a.add_argument("--sem-navegador", action="store_true")
    a.add_argument("--programas"); a.add_argument("--extrair-todos", action="store_true"); a.add_argument("--exportar-base", action="store_true")
    a.add_argument("--ativar-lote", action="store_true", help="gera adaptador com guarda, exemplos de regressão, prova e ativa os extraídos Python")
    a.add_argument("--documentar", metavar="MOTOR|todos", help="gera o documento técnico Word (.docx) de um motor ou de todos")
    o = a.parse_args()
    if o.ativar_lote:
        f = Fabrica(RAIZ, o.programas); from motriz import lote as L; import collections; cont = collections.Counter()
        for r in f.b.q("SELECT slug FROM motores WHERE origem='extraido' ORDER BY nome"):
            x = L.ativar_um(f, r["slug"]); cont[x["etapa"]] += 1
            if x["etapa"] in ("ativado", "reprovado"): print(f"{x['etapa']:10} {r['slug']}", flush=True)
        print(dict(cont))
    elif o.documentar:
        f = Fabrica(RAIZ, o.programas); from motriz import documento as DOC
        alvos = [r["slug"] for r in f.b.q("SELECT slug FROM motores ORDER BY nome")] if o.documentar == "todos" else [o.documentar]
        for sl in alvos:
            try: print(DOC.gerar(f, sl)["arquivo"], flush=True)
            except Exception as x: print(sl, "ERRO", x, flush=True)
    elif o.extrair_todos or o.exportar_base:
        f = Fabrica(RAIZ, o.programas)
        if o.extrair_todos:
            for p in f.programas()["programas"]:
                t = time.time()
                if p.get("fora"): continue
                try:
                    raiz, v, cand, r = f._varredura(p["nome"]); feitos, copias = f._extrair_de(p["nome"], raiz, cand)
                    print(f"{p['nome'][:50]:50} {r['total']:4} módulos · {len(cand)} candidatos · {len(feitos)} novos · {len(copias)} cópias · {time.time()-t:.0f}s" + (f" · CORTADO: {v['cortado']}" if v.get("cortado") else ""), flush=True)
                except Exception as x: print(p["nome"], "ERRO", x, flush=True)
        if o.exportar_base: print("base:", f.exportar_base(os.path.join(RAIZ, "dados", "base_aprendida.json")))
    else:
        iniciar(RAIZ, o.porta, not o.sem_navegador, o.programas)
