@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto fail
if not exist .venv\installed (
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo OK>.venv\installed
)
.venv\Scripts\python.exe app.py
:fail
pause
