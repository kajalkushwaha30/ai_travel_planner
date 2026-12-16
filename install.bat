@echo off
setlocal
cd /d "%~dp0"
echo Setting up AI Travel Planner...
where py >nul 2>nul
if errorlevel 1 (
  python -m venv .venv
) else (
  py -3 -m venv .venv
)
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
if not exist .env copy .env.example .env >nul
.venv\Scripts\python.exe -m flask --app run:app init-db
if errorlevel 1 goto fail
echo.
echo Setup complete. Double-click run_app.bat to start the project.
pause
exit /b 0
:fail
echo.
echo Setup failed. Install Python 3.11 or later and check your internet connection.
pause
exit /b 1
