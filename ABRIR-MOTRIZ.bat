@echo off
rem Abre o MOTRIZ pelo codigo, sem deixar janela preta. So mostra o console se faltar alguma coisa.
cd /d "%~dp0"
set "PY=py -3"
set "PYW=pyw -3"
where py >nul 2>nul || (set "PY=python" & set "PYW=pythonw")
%PY% -c "import webview" >nul 2>nul || (
  echo Preparando o MOTRIZ pela primeira vez...
  %PY% -m pip install --disable-pip-version-check -r requirements.txt || (echo. & echo Nao consegui preparar o MOTRIZ. & pause & exit /b 1)
)
start "" %PYW% abrir_motriz.py %*
