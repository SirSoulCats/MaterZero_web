@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (set "PYTHON=python") else (set "PYTHON=py -3")
if not exist .venv\Scripts\python.exe (
  %PYTHON% -m venv .venv
  if errorlevel 1 goto error
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
start "" http://127.0.0.1:8000
.venv\Scripts\python.exe run.py
pause
exit /b
:error
echo Не удалось подготовить среду. Установите Python 3.11+ и проверьте интернет.
pause
exit /b 1
