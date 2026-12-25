@echo off
REM One-time setup for the Mazao demo ERP: Python environment, database link, demo accounts.
setlocal
cd /d "%~dp0"
if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo Created .env. Fill in DJANGO_SECRET_KEY and MAZAO_DB_PASSWORD, then run this again.
  goto end
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating the Python environment, this takes a few minutes...
  py -3 -m venv .venv || python -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
".venv\Scripts\python.exe" -m pip install -r requirements.txt -q || goto fail
echo Checking the database connection...
".venv\Scripts\python.exe" manage.py check --database default || goto fail
REM The sign-in tables already exist in the demo database (they come with the
REM schema), so Django only records its migrations as applied.
".venv\Scripts\python.exe" manage.py migrate --fake || goto fail
".venv\Scripts\python.exe" manage.py collectstatic --noinput -v 0 || goto fail
echo.
echo Demo accounts:
".venv\Scripts\python.exe" manage.py seed_demo_users || goto fail
echo.
echo Setup finished. Start the ERP with run_demo.cmd.
goto end
:fail
echo Setup stopped. Scroll up for the error.
:end
pause
endlocal
