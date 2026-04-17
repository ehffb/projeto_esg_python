@echo off
REM Script para iniciar MySQL80 via serviço (requer admin)
REM Se não tiver permissão, pede automaticamente

openfiles >nul 2>&1
if errorlevel 1 (
    echo Solicitando permissões de admin...
    powershell -Command "Start-Process cmd.exe -ArgumentList '/c cd %cd% && %0' -Verb RunAs" >nul 2>&1
    exit /b 0
)

REM Agora com permissões de admin
echo Iniciando MySQL80...
net stop MySQL80 >nul 2>&1
timeout /t 2 /nobreak >nul 2>&1
net start MySQL80
timeout /t 5 /nobreak >nul 2>&1

echo.
echo Verificando status...
sc query MySQL80 | find "RUNNING" >nul 2>&1
if errorlevel 1 (
    echo [!] ERRO: Serviço não iniciou
    pause
    exit /b 1
) else (
    echo [✓] MySQL80 está RODANDO!
)

echo.
echo Próximo passo:
echo   python test_db_connection.py
echo.
pause
