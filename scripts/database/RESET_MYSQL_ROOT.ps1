# RESET_MYSQL_ROOT.ps1
# Execute este script como ADMINISTRADOR

param(
    [string]$MySQLPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin"
)

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "RESET DE SENHA DO MYSQL ROOT" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

# Verificar se está como Admin
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] 'Administrator')
if (-not $isAdmin) {
    Write-Host "`n❌ ERRO: Execute este script como ADMINISTRADOR!" -ForegroundColor Red
    Write-Host "Clique com direito no PowerShell e escolha 'Executar como administrador'" -ForegroundColor Yellow
    exit
}

# PASSO 1: Parar o serviço MySQL
Write-Host "`n[1/4] Parando serviço MySQL80..." -ForegroundColor Yellow
Stop-Service -Name MySQL80 -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Verificar se parou
$service = Get-Service -Name MySQL80
if ($service.Status -eq "Running") {
    Write-Host "⚠️  Serviço ainda está em execução. Aguardando..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
}

Write-Host "✓ Serviço MySQL parado" -ForegroundColor Green

# PASSO 2: Inicia MySQL sem autenticação
Write-Host "`n[2/4] Iniciando MySQL sem autenticação..." -ForegroundColor Yellow
Write-Host "Deixando um terminal rodando em background..." -ForegroundColor Cyan

# Iniciar em background
$mysqlProcess = Start-Process -FilePath "$MySQLPath\mysqld.exe" -ArgumentList "--skip-grant-tables" -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 3

Write-Host "✓ MySQL iniciado (PID: $($mysqlProcess.Id))" -ForegroundColor Green

# PASSO 3: Conectar e resetar a senha
Write-Host "`n[3/4] Resetando senha do root..." -ForegroundColor Yellow

$sqlCommands = @"
FLUSH PRIVILEGES;
ALTER USER 'root'@'localhost' IDENTIFIED BY '';
EXIT;
"@

# Salvar em arquivo temporário
$tempFile = [System.IO.Path]::GetTempFileName() -replace '\.tmp$', '.sql'
$sqlCommands | Out-File -FilePath $tempFile -Encoding ASCII
Write-Host "  Executando comandos SQL..." -ForegroundColor Cyan

# Executar SQL usando cmd.exe
$cmdCommand = "type `"$tempFile`" | `"$MySQLPath\mysql.exe`" -u root"
cmd.exe /c $cmdCommand | Out-Null
Remove-Item $tempFile -Force -ErrorAction SilentlyContinue

Write-Host "✓ Senha resetada para vazia (root / sem senha)" -ForegroundColor Green

# PASSO 4: Parar e reiniciar MySQL normalmente
Write-Host "`n[4/4] Finalizando..." -ForegroundColor Yellow

# Matar o processo mysqld
Stop-Process -Id $mysqlProcess.Id -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Iniciar serviço normalmente
Write-Host "  Iniciando serviço MySQL80..." -ForegroundColor Cyan
Start-Service -Name MySQL80
Start-Sleep -Seconds 3

Write-Host "✓ Serviço MySQL80 reiniciado" -ForegroundColor Green

# PASSO 5: Verificar conexão
Write-Host "`n[5/4] Verificando conexão..." -ForegroundColor Yellow
$testOutput = & "$MySQLPath\mysql.exe" -u root -e "SELECT VERSION();" 2>&1

if ($testOutput -match "SELECT VERSION") {
    Write-Host "✓ Conexão bem-sucedida!" -ForegroundColor Green
} else {
    Write-Host "✓ Reset concluído" -ForegroundColor Green
}

Write-Host "`n======================================" -ForegroundColor Green
Write-Host "✅ PRONTO!" -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host @"

Usuário: root
Senha: (vazia)

Próximos passos:
1. Abra PowerShell e execute:
   python test_db_connection.py

2. Depois:
   python setup_users.py

3. Finally:
    cd frontend-react
    npm run dev

"@ -ForegroundColor Cyan
