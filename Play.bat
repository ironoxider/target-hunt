@echo off
rem Double-click to play. The first run sets up a private Python environment in .venv
rem and installs pygame into it (needs internet once). Later runs start straight away.
setlocal
cd /d "%~dp0"

if exist ".venv\installed.txt" goto play

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY goto nopython
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
if errorlevel 1 goto nopython

echo First run: setting up the game. This takes a minute...
if not exist ".venv\Scripts\python.exe" (
    %PY% -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo done> ".venv\installed.txt"

:play
".venv\Scripts\python.exe" main.py %*
if errorlevel 1 pause
exit /b

:nopython
echo.
echo Python 3 was not found. Install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH" in the installer, then run this again.
echo.
pause
exit /b 1

:failed
echo.
echo Setup failed. Check the internet connection and try again.
echo If it keeps failing, delete the .venv folder and retry.
echo.
pause
exit /b 1
