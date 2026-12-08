@echo off
cd /d "%~dp0"
if /i not "%~1"=="janela" (
    start "" conhost.exe cmd /c .\instalar.bat janela
    exit /b
)
python --version >nul 2>&1
if errorlevel 1 (
    echo Python nao encontrado. Instale em https://www.python.org/downloads/
    echo e marque a opcao "Add Python to PATH".
    pause
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" goto instalar
fc /b requirements.txt ".venv\requirements.ok" >nul 2>&1
if not errorlevel 1 goto iniciar

:instalar
python sistema.py --banner
echo [96m[1/2] Preparando o ambiente...[0m
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto erro
echo [96m[2/2] Instalando as dependencias, aguarde...[0m
".venv\Scripts\python.exe" -m pip install --upgrade pip --disable-pip-version-check
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro
copy /y requirements.txt ".venv\requirements.ok" >nul
if errorlevel 1 goto erro

:iniciar
call start.bat janela
exit /b

:erro
echo [91mA instalacao falhou. Copie a mensagem de erro acima.[0m
pause
exit /b 1