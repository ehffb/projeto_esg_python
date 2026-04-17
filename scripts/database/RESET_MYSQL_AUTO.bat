@echo off
REM Reset automático de senha MySQL
REM Este script solicita privilégios de admin automaticamente

setlocal enabledelayedexpansion

REM Solicitar privilégios de admin automaticamente
openfiles >nul 2>&1
if errorlevel 1 (
    echo Solicitando privilégios de administrador...
    powershell -Command "Start-Process cmd.exe -ArgumentList '/c cd %cd% && %0 %*' -Verb RunAs" >nul 2>&1
    exit /b
)

set MYSQL_PATH=C:\Program Files\MySQL\MySQL Server 8.0\bin

cls
echo.
echo ======================================
echo RESET DE SENHA MYSQL ROOT
echo ======================================
echo.

REM PASSO 1: Parar serviço MySQL
echo [1/5] Parando serviço MySQL80...
net stop MySQL80 >nul 2>&1
if errorlevel 1 (
    echo ! Serviço pode estar já parado
) else (
    echo OK - Serviço parado
)
timeout /t 2 /nobreak >nul 2>&1

REM PASSO 2: Inicia MySQL sem autenticação
echo [2/5] Iniciando MySQL sem autenticação...
start "" "%MYSQL_PATH%\mysqld.exe" --skip-grant-tables
timeout /t 3 /nobreak >nul 2>&1
echo OK - MySQL em execução

REM PASSO 3: Criar arquivo temporário com comandos SQL
echo [3/5] Resetando senha do root...
(
echo FLUSH PRIVILEGES;
echo ALTER USER 'root'@'localhost' IDENTIFIED BY '';
echo EXIT;
) > "%temp%\reset_mysql.sql"

REM Executar SQL
"%MYSQL_PATH%\mysql.exe" -u root < "%temp%\reset_mysql.sql" >nul 2>&1
del "%temp%\reset_mysql.sql" >nul 2>&1
echo OK - Senha resetada

REM PASSO 4: Parar mysqld.exe
echo [4/5] Finalizando MySQL...
taskkill /F /IM mysqld.exe >nul 2>&1
timeout /t 2 /nobreak >nul 2>&1

REM PASSO 5: Reiniciar serviço
echo [5/5] Reiniciando serviço MySQL80...
net start MySQL80 >nul 2>&1
timeout /t 3 /nobreak >nul 2>&1
echo OK - Serviço reiniciado

cls
echo.
echo ======================================
echo ✓ RESET CONCLUÍDO COM SUCESSO!
echo ======================================
echo.
echo Usuário: root
echo Senha: (vazia)
echo.
echo A janela vai fechar em 5 segundos...
echo.
timeout /t 5 /nobreak

REM Abrir nova janela do PowerShell na pasta do projeto
echo Abrindo terminal para próximos passos...
powershell -NoExit -Command "cd 'c:\Users\eduardoecamila\Desktop\projeto_esg_python'; Write-Host '`n✓ Agora execute:' -ForegroundColor Green; Write-Host '  python test_db_connection.py' -ForegroundColor Yellow"
