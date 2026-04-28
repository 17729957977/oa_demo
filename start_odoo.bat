@echo off
setlocal EnableExtensions
REM Do not use PYTHONUTF8=1 here: on Windows, psycopg2/libpq plus GBK system locale can cause UnicodeDecodeError on connect.
set "PGAPPNAME=odoo"
chcp 65001 >nul

if exist "%~dp0odoo\odoo-bin" (
  cd /d "%~dp0odoo"
) else (
  cd /d "%~dp0odoo_app"
)

if not exist ".venv\Scripts\python.exe" (
  echo [venv] Creating virtual environment. Need Python 3.10+, recommend 3.12.
  py -3.12 -m venv .venv 2>nul
  if errorlevel 1 python -m venv .venv
  if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python not found. Install Python 3.12 and add to PATH.
    pause
    exit /b 1
  )
)

call .venv\Scripts\activate.bat
echo [pip] Upgrading pip...
python -m pip install -U pip wheel
echo [pip] Installing requirements from PyPI, first run may take a long time...
pip install -r requirements.txt -i https://pypi.org/simple --trusted-host pypi.org
if errorlevel 1 (
  echo ERROR: pip install failed. Check network or install Visual C++ Build Tools.
  pause
  exit /b 1
)

echo.
echo [odoo] Odoo 19 cannot use db_user=postgres. Use a dedicated PG user ^(e.g. root^) in odoo.conf.
echo [odoo] Starting on http://127.0.0.1:8069  PostgreSQL must be running.
echo [odoo] First-time DB init: python odoo-bin -c odoo.conf -d YOUR_DB -i base --stop-after-init
echo.
python odoo-bin -c odoo.conf
pause
