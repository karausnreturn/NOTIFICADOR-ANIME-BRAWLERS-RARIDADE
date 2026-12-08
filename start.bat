@echo off
cd /d "%~dp0"
if /i not "%~1"=="janela" (
    start "" conhost.exe cmd /c .\start.bat janela
    exit /b
)
title Monitor - sistema.py
if not exist ".venv\Scripts\python.exe" goto instalar
fc /b requirements.txt ".venv\requirements.ok" >nul 2>&1
if errorlevel 1 goto instalar
".venv\Scripts\python.exe" sistema.py
echo.
echo O monitor parou.
pause
exit /b

:instalar
call instalar.bat janela