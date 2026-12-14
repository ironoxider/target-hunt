@echo off
rem Drag a photo of your dog onto this file to turn it into the game's pixel-art dog.
rem It makes the theme "private-mydog". Run Play.bat once first so Python is set up.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run Play.bat once first, so the game can set itself up.
    pause
    exit /b 1
)
if "%~1"=="" (
    echo Drag a photo of your dog onto Make-Dog.bat.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" tools\dog_from_photo.py "%~1" --popup
if errorlevel 1 ( pause & exit /b 1 )
echo.
choice /m "Play with your dog now"
if errorlevel 2 exit /b 0
".venv\Scripts\python.exe" main.py --theme private-mydog
