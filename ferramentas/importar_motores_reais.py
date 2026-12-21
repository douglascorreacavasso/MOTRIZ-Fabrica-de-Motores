"""Importa o CÓDIGO REAL dos motores que estavam só como registro (ficha de 17/12) para dentro do MOTRIZ.
O código está em branches dos repositórios (mapa abaixo, achado na varredura de 21/12/2026). Cada um vira versão CANDIDATA:
a versão em uso não muda sem passar nas provas da fábrica. A suíte de testes do próprio autor roda numa cópia temporária.

Uso:  python ferramentas/importar_motores_reais.py --github "C:\\Users\\Douglas\\Documents\\GitHub"  [--sem-suite] [--status]
Precisa de git no PATH. Não altera nenhum repositório (usa git archive, só leitura)."""
import argparse, io, json, os, subprocess, sys, tarfile, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, RAIZ)
DOC = "DOCUMENTAÇÂO BASE"
#        slug         nome            repositório (pasta em GitHub)                          ref                                 subpasta                                         versão    observação
MAPA = [("heureka",   "HEUREKA",      "HEUREKA — Motor de Descoberta Científica",           "origin/dev/heureka-alpha",         "",                                              "1.0.0",  "branch dev/heureka-alpha (PR #1 ainda não mesclado na main)"),
        ("iris",      "ÍRIS",         "OTA",                                                 "origin/dev/iris-v0.6.0",           "modulos/iris",                                  "0.6.0",  "mora dentro do repositório OTA"),
        ("praxis",    "PRÁXIS",       DOC,                                                   "origin/dev/praxis-v06-source",     "projetos/PRAXIS/V0.6",                          "0.6.0",  "mora no DOCUMENTA-O-BASE"),
        ("genesis",   "GÊNESIS",      DOC,                                                   "origin/main",                      "codigo-fonte/GENESIS/V0.7",                     "0.7.0",  "mora no DOCUMENTA-O-BASE (codigo-fonte)"),
        ("cerberus",  "CERBERUS",     DOC,                                                   "origin/cerberus/rodada-1-v060",    "projetos/CERBERUS",                             "0.6.0",  "suíte completa precisa de jsonschema>=4.18"),
        ("temis",     "TÊMIS",        DOC,                                                   "origin/main",                      "projetos/TEMIS/0.6.0",                          "0.6.0",  "sem suíte de testes no repositório"),
        ("persuas",   "PERSUAS",      DOC,                                                   "origin/main",                      "projetos/PERSUAS/v0.6.0",                       "0.6.0",  "só o módulo da rodada 06 está online"),
        ("mimesis",   "MIMESIS",      DOC,                                                   "origin/main",                      "projetos-em-planejamento/MIMESIS-0.6",          "0.6.0",  "só src/dense_colmap.py está online"),
        ("dedalo",    "DÉDALO",       DOC,                                                   "origin/dev/dedalo-v060",           "projetos-em-preparacao/DEDALO/v0.6.0",          "0.6.0",  "é só o DELTA sobre a v0.5.0 local: não roda sozinho (faltam topology/kinematics)"),
        ("mnemos",    "MNEMOS",       "MNEMOS — Motor de Aprendizado Contínuo",              "origin/main",                      "",                                              "0.6.0",  "repositório próprio, branch main"),
        ("agora",     "ÁGORA",        DOC,                                                   "origin/main",                      "codigo-em-preparacao/AGORA/v0.6.0",             "0.6.0",  "JavaScript (navegador): sem adaptador Python; prova por arquivo"),
        ("anima",     "ÂNIMA",        DOC,                                                   "origin/main",                      "projetos/ANIMA/v0.6",                           "0.6.0",  "só a prévia HTML está online, não o motor"),
        ("traz-o-morto", "TRAZ O MORTO", "TRAZ O MORTO — Recuperação Inteligente de Dados", "origin/dev/fundacao-01",           "",                                              "0.1.0",  "branch dev/fundacao-01 (PR #1 aberto); motor novo na fábrica")]
SEM_CODIGO = ["CINÉTICA", "MORFOGÊNESE", "ONÍRIA", "ATLAS", "HEFESTO", "MATERIA", "MERCÚRIO"]
def exportar(repo, ref, sub, destino):
    args = ["git", "-C", repo, "archive", "--format=tar", ref] + ([sub] if sub else [])
    dados = subprocess.run(args, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(dados)) as t:
        membros = [m for m in t.getmembers() if not (m.issym() or m.islnk()) and ".." not in m.name.split("/")]
        t.extractall(destino, members=membros)
    return os.path.join(destino, *sub.split("/")) if sub else destino
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--github", default=os.path.join(os.path.expanduser("~"), "Documents", "GitHub"))
    a.add_argument("--sem-suite", action="store_true"); a.add_argument("--status", action="store_true"); o = a.parse_args()
    from motriz.servico import Fabrica
    f = Fabrica(RAIZ)
    if o.status:
        for sl, nome, *_ in MAPA: print(f"{nome:14}", [(k['versao'], k['estado'], (k['suite'] or {}).get('resumo')) for k in f._importados(sl)] or "sem código importado")
        print("Sem código online:", ", ".join(SEM_CODIGO)); sys.exit(0)
    rel = []
    for sl, nome, repo, ref, sub, versao, obs in MAPA:
        rp = os.path.join(o.github, repo)
        if not os.path.isdir(rp): print(f"{nome:14} PULADO: repositório não encontrado em {rp}"); continue
        with tempfile.TemporaryDirectory() as tmp:
            try: pasta = exportar(rp, ref, sub, tmp)
            except subprocess.CalledProcessError as e: print(f"{nome:14} PULADO: git archive falhou ({e.stderr.decode(errors='ignore').strip()[:120]})"); continue
            r = f.importar_codigo(sl, pasta, f"{os.path.basename(rp)}@{ref.replace('origin/', '')}{'/' + sub if sub else ''}", versao, nome, None, None, not o.sem_suite, obs)
        rel.append({"motor": nome} | r); print(f"{nome:14} v{r['versao']:12} {r.get('arquivos', '-'):>4} arq {r.get('linhas', '-'):>6} linhas  suíte: {(r.get('suite') or {}).get('resumo', '-')}", flush=True)
    json.dump(rel, open(os.path.join(RAIZ, "dados", "importacao_codigo_real.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Sem código online (continuam como registro):", ", ".join(SEM_CODIGO))
