@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "PYTHON_EXE=%SCRIPT_DIR%.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
  echo [ERROR] Python virtual environment not found: "%SCRIPT_DIR%.venv\Scripts\python.exe"
  echo Please create .venv in project root first.
  pause
  exit /b 1
)

cd /d "%SCRIPT_DIR%backend"
"%PYTHON_EXE%" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

endlocal
