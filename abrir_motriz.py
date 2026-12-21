"""MOTRIZ — Fábrica de Motores. Rode:  python abrir_motriz.py   (abre o Studio no navegador)
Opções: --porta 8765  --sem-navegador  --programas "C:\\Users\\Douglas\\Documents\\GitHub"
        --extrair-todos  (varre todos os programas e extrai os motores sem abrir a tela)
        --exportar-base  (grava dados/base_aprendida.json com tudo que a fábrica aprendeu)"""
import argparse, os, sys, time
RAIZ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, RAIZ)
from motriz.servidor import iniciar
from motriz.servico import Fabrica
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--porta", type=int, default=8765); a.add_argument("--sem-navegador", action="store_true")
    a.add_argument("--programas"); a.add_argument("--extrair-todos", action="store_true"); a.add_argument("--exportar-base", action="store_true")
    o = a.parse_args()
    if o.extrair_todos or o.exportar_base:
        f = Fabrica(RAIZ, o.programas)
        if o.extrair_todos:
            for p in f.programas()["programas"]:
                t = time.time()
                try:
                    r = f.varrer_sync(p["nome"]); e = f.extrair(p["nome"])
                    print(f"{p['nome'][:50]:50} {r['total']:4} módulos · {len(r['candidatos'])} candidatos · {len(e['extraidos'])} extraídos · {time.time()-t:.0f}s", flush=True)
                except Exception as x: print(p["nome"], "ERRO", x, flush=True)
        if o.exportar_base: print("base:", f.exportar_base(os.path.join(RAIZ, "dados", "base_aprendida.json")))
    else:
        iniciar(RAIZ, o.porta, not o.sem_navegador, o.programas)
