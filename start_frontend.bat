@echo off
setlocal

set "ROOT=%~dp0"

cd /d "%ROOT%frontend"
if not exist "node_modules" (
  echo [INFO] node_modules not found, running npm install...
  call npm install
  if errorlevel 1 (
    echo [ERROR] npm install failed.
    pause
    exit /b 1
  )
)

call npm run dev

endlocal
