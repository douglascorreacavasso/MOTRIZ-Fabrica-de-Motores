"""Gera o executável do MOTRIZ para o sistema ONDE ESTE SCRIPT RODA (Windows, Linux ou macOS), com PyInstaller.
No Windows, para gerar o INSTALADOR (Setup.exe, atualização automática), use GERAR_INSTALADOR.bat — ele usa este mesmo instalador.json.
Uso:  python ferramentas/gerar_executavel.py [--sem-janela-nativa]
Saída: dist_executavel/MOTRIZ/ (MOTRIZ.exe no Windows, MOTRIZ no Linux, MOTRIZ.app no macOS) + teste de fumaça (--teste)."""
import json, os, subprocess, sys, shutil
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def rodar(cmd): print(">", " ".join(map(str, cmd)), flush=True); subprocess.run(list(map(str, cmd)), check=True)
if __name__ == "__main__":
    cfg = json.load(open(os.path.join(RAIZ, "instalador.json"), encoding="utf-8")); py = cfg["python"]
    nativa = "--sem-janela-nativa" not in sys.argv
    rodar([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--user", "pyinstaller>=6.6"] + (["-r", os.path.join(RAIZ, py["requirements"])] if nativa else []))
    saida = os.path.join(RAIZ, "dist_executavel"); nome = os.path.splitext(cfg["executavel"])[0]
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--contents-directory", ".", "--name", nome,
           "--distpath", saida, "--workpath", os.path.join(saida, "_work"), "--specpath", os.path.join(saida, "_spec"), "--paths", RAIZ,
           "--windowed" if py.get("janela") else "--console"]
    for item in py["dados"]:
        o, d = item.split(";", 1); cmd += ["--add-data", os.path.join(RAIZ, o) + os.pathsep + d]
    if nativa:
        for m in py.get("coletar", []): cmd += ["--collect-all", m]
        for m in py.get("ocultos", []):
            if sys.platform.startswith("win") or m != "clr": cmd += ["--hidden-import", m]
    ic = os.path.join(RAIZ, cfg["icone"]) if sys.platform.startswith("win") else os.path.join(RAIZ, "web", "icone.png")
    if os.path.exists(ic) and not sys.platform.startswith("linux"): cmd += ["--icon", ic]
    cmd.append(os.path.join(RAIZ, py["entrada"])); rodar(cmd)
    exe = os.path.join(saida, nome, nome + (".exe" if sys.platform.startswith("win") else ""))
    print("\nTeste de fumaça:", flush=True); r = subprocess.run([exe, "--teste"], timeout=180)
    print("\nPRONTO:" if r.returncode == 0 else "\nFALHOU no teste de fumaça:", os.path.dirname(exe))
    sys.exit(r.returncode)
