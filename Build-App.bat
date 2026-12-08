@echo off
rem Builds a standalone Windows version in dist\ that runs without Python (needs internet once).
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python 3 is needed to build the app. Get it from https://www.python.org/downloads/
    pause
    exit /b 1
)
%PY% tools\build_app.py
pause
