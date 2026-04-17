@echo off
setlocal

set "ROOT=%~dp0"
set "FRONTEND_DIR=%ROOT%frontend-react"
set "PYTHON_EXE=%ROOT%.venv\Scripts\python.exe"

cls
echo ==========================================
echo    ESG Portal - Inicializacao Completa
echo ==========================================
echo.

if not exist "%PYTHON_EXE%" (
    echo ERRO: Nao encontrei o Python da virtualenv em:
    echo %PYTHON_EXE%
    echo.
    echo Crie/ative a .venv antes de executar este arquivo.
    pause
    exit /b 1
)

if not exist "%FRONTEND_DIR%" (
    echo ERRO: Nao encontrei a pasta frontend-react.
    pause
    exit /b 1
)

echo Iniciando backend FastAPI na porta 8000...
start "ESG Backend" cmd /k "cd /d ""%ROOT%"" && ""%PYTHON_EXE%"" -m services.backend.app.api_main"

echo Iniciando frontend React na porta 3000...
start "ESG Frontend" cmd /k "cd /d ""%FRONTEND_DIR%"" && npm run dev"

echo.
echo Os dois terminais foram abertos.
echo Aguarde o backend subir e depois acesse http://localhost:3000
echo.
pause