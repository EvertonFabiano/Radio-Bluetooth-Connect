@echo off
setlocal
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (
  echo Instale Python 3.11 ou superior de python.org.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto falha
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto falha
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto falha
exit /b 0
:falha
echo Falha ao iniciar. Verifique as mensagens acima.
pause
exit /b 1
