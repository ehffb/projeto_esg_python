Write-Host @"
================================================
RESET DE SENHA MYSQL ROOT - MODO AUTOMÁTICO
================================================
"@ -ForegroundColor Cyan

# Caminho do MySQL
$MySQLPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin"
$TempSQL = "$env:temp\reset_mysql_$([Math]::Random()).sql"

# ==== PASSO 1 ====
Write-Host "`n[1/5] Parando serviço MySQL80..." -ForegroundColor Yellow
$proc = Start-Process cmd.exe -ArgumentList "/c net stop MySQL80" -WindowStyle Hidden -PassThru -Wait
Start-Sleep -Seconds 2

# ==== PASSO 2 ====
Write-Host "[2/5] Iniciando MySQL sem autenticação..." -ForegroundColor Yellow
$mysqld = Start-Process "$MySQLPath\mysqld.exe" -ArgumentList "--skip-grant-tables" -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 3

# ==== PASSO 3 ====
Write-Host "[3/5] Resetando senha do root..." -ForegroundColor Yellow

# Criar arquivo SQL
@"
FLUSH PRIVILEGES;
ALTER USER 'root'@'localhost' IDENTIFIED BY '';
EXIT;
"@ | Out-File -FilePath $TempSQL -Encoding ASCII -Force

# Executar SQL
$cmd = "type ""$TempSQL"" | ""$MySQLPath\mysql.exe"" -u root"
Start-Process cmd.exe -ArgumentList "/c $cmd" -WindowStyle Hidden -Wait
Remove-Item $TempSQL -Force -ErrorAction SilentlyContinue

Write-Host "✓ Senha resetada" -ForegroundColor Green

# ==== PASSO 4 ====
Write-Host "[4/5] Finalizando..." -ForegroundColor Yellow
Start-Sleep -Seconds 1
Stop-Process -Id $mysqld.Id -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# ==== PASSO 5 ====
Write-Host "[5/5] Reiniciando serviço MySQL80..." -ForegroundColor Yellow
Start-Process cmd.exe -ArgumentList "/c net start MySQL80" -WindowStyle Hidden -Wait
Start-Sleep -Seconds 3

Write-Host @"
================================================
✓ RESET CONCLUÍDO COM SUCESSO!
================================================

Credenciais atualizadas:
  Usuário: root
  Senha: (vazia)

Próximo passo:
  python test_db_connection.py
  
"@ -ForegroundColor Green

Write-Host "Pressione ENTER para fechar..." -ForegroundColor Yellow
Read-Host
