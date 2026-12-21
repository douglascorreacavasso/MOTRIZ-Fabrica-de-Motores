@echo off
cd /d "%~dp0"
py -3 -m cerberus gui
if errorlevel 1 pause
