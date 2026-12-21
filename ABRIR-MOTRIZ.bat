@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py -3 abrir_motriz.py %*) || (python abrir_motriz.py %*)
pause
