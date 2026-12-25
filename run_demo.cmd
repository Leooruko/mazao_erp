@echo off
REM Starts the Mazao demo ERP on http://localhost:8002
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup_demo.cmd first.
  goto end
)
echo Mazao demo ERP: http://localhost:8002   (Ctrl+C to stop)
".venv\Scripts\waitress-serve.exe" --listen=0.0.0.0:8002 mazao_erp.wsgi:application
:end
pause
endlocal
