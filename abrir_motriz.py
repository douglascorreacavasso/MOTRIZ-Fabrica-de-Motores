"""MOTRIZ — Fábrica de Motores. Programa LOCAL: abre numa janela própria (não é site).
Rode:  python abrir_motriz.py      (ou MOTRIZ.exe, depois de instalado)
Opções: --porta 8765  --so-servidor  --programas "C:\\Users\\Douglas\\Documents\\GitHub"  (as outras pastas ficam em Configurações)
        --teste           sobe, confere a tela, a API, um motor rodando e (no Windows) a janela própria; sai com 0 = ok
        --extrair-todos   varre todos os programas e extrai os motores sem abrir a janela
        --exportar-base   grava dados/base_aprendida.json (só a parte pública)
        --ativar-lote     torna executáveis e prova os motores extraídos que são Python, com guarda de segurança
        --documentar MOTOR|todos   gera o documento técnico Word de cada motor em dados/exportados/documentos"""
import os, sys
# instalado (PyInstaller, pasta única): os arquivos ficam ao lado do .exe; rodando pelo .py: ao lado deste arquivo
RAIZ = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__)); sys.path.insert(0, RAIZ)
def _executor():
    """MOTRIZ.exe --motriz-executor <pasta>: roda um motor isolado (no .exe não existe 'python executor.py')."""
    from motriz import executor
    sys.argv = [sys.argv[0], sys.argv[2]]; executor.main()
def _teste(porta):
    import urllib.request, json
    from motriz.servidor import subir
    srv, url, fab = subir(RAIZ, porta)
    try:
        with urllib.request.urlopen(url, timeout=15) as r: ok_tela = r.status == 200 and b"MOTRIZ" in r.read()
        with urllib.request.urlopen(url + "api/motores", timeout=60) as r: n = len(json.loads(r.read()))
        from motriz import contrato, janela
        _, pasta = fab.versao_pasta("eco"); r = contrato.rodar(pasta, []); ok_motor = "erro_carga" not in r
        ok_janela, det = janela.testar(url) if janela.WIN else (True, "não testada fora do Windows")
        print(f"tela: {'ok' if ok_tela else 'FALHA'} · motores: {n} · motor isolado: {'ok' if ok_motor else r['erro_carga']} · janela: {'ok' if ok_janela else 'FALHA'} ({det})")
        return 0 if ok_tela and n > 0 and ok_motor and ok_janela else 1
    finally: srv.shutdown()
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--motriz-executor": _executor(); sys.exit(0)
    import argparse, time
    from motriz.janela import preparar_registro; preparar_registro(os.path.join(RAIZ, "dados"))
    from motriz.servidor import iniciar
    from motriz.servico import Fabrica
    a = argparse.ArgumentParser(description="MOTRIZ — Fábrica de Motores"); a.add_argument("--porta", type=int, default=8765)
    a.add_argument("--so-servidor", "--sem-navegador", dest="so_servidor", action="store_true", help="sobe só o servidor, sem abrir janela")
    a.add_argument("--teste", action="store_true", help="teste de fumaça: sobe, confere e sai")
    a.add_argument("--programas"); a.add_argument("--extrair-todos", action="store_true"); a.add_argument("--exportar-base", action="store_true")
    a.add_argument("--ativar-lote", action="store_true", help="gera adaptador com guarda, exemplos de regressão, prova e ativa os extraídos Python")
    a.add_argument("--documentar", metavar="MOTOR|todos", help="gera o documento técnico Word (.docx) de um motor ou de todos")
    o = a.parse_args()
    if o.teste: sys.exit(_teste(o.porta + 7))
    elif o.ativar_lote:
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
        iniciar(RAIZ, o.porta, True, o.programas, so_servidor=o.so_servidor)
