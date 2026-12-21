# Repositório independente
Nome PRAXIS-Manipulacao-e-Aprendizado-Motor. Crie vazio com visibilidade/licença escolhidas pelo autor. Extraia ZIP integral e execute na raiz:
~~~powershell
git init -b main
git add .
git commit -m "PRAXIS V0.6.0 - fundacao experimental"
git remote add origin https://github.com/douglascorreacavasso/PRAXIS-Manipulacao-e-Aprendizado-Motor.git
git push -u origin main
~~~
Não force push. Estrutura: README, index, ABRIR_PRAXIS.bat, run.py, praxis/, adapters/, ui/, assets/, docs/, tests/, evidence/, SHA256SUMS.txt, .gitignore/.gitattributes. Não incluir bancos locais, credenciais, ambientes virtuais. Preserve ZIPs V0.4/V0.5 e use PTSA, branches e PRs. Index é vitrine, não instalador.
