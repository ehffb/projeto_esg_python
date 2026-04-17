@echo off
REM Este arquivo será convertido em atalho que roda como admin
REM Coloque em: C:\Users\eduardoecamila\Desktop\RESET_MYSQL.lnk

set MYSQL_PATH=C:\Program Files\MySQL\MySQL Server 8.0\bin
set TEMP_SQL=%TEMP%\reset_mysql_%RANDOM%.sql

echo.
echo RESET DE SENHA MYSQL ROOT
echo.

REM Para o serviço
echo [1/4] Parando MySQL80...
net stop MySQL80 >nul 2>&1
timeout /t 2 /nobreak >nul 2>&1

REM Inicia sem autenticação
echo [2/4] Iniciando MySQL sem autenticação...
start /B "%MYSQL_PATH%\mysqld.exe" --skip-grant-tables
timeout /t 3 /nobreak >nul 2>&1

REM Reset da senha
echo [3/4] Resetando senha...
(
echo FLUSH PRIVILEGES;
echo ALTER USER 'root'@'localhost' IDENTIFIED BY '';
echo EXIT;
) > "%TEMP_SQL%"

"%MYSQL_PATH%\mysql.exe" -u root < "%TEMP_SQL%"
del "%TEMP_SQL%" >nul 2>&1

REM Para o processo
echo [4/4] Reiniciando serviço...
timeout /t 1 /nobreak >nul 2>&1
taskkill /F /IM mysqld.exe >nul 2>&1
timeout /t 2 /nobreak >nul 2>&1

REM Reinicia
net start MySQL80 >nul 2>&1
timeout /t 3 /nobreak >nul 2>&1

echo.
echo ✓ PRONTO! A senha foi resetada.
echo.
echo Próximo passo no terminal:
echo   python test_db_connection.py
echo.
pause
