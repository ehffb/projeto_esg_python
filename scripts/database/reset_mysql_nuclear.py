#!/usr/bin/env python3
"""
Reset NUCLEAR do MySQL - zera tudo
"""

import subprocess
import time
import os
import shutil

print("=" * 70)
print("RESET NUCLEAR - MYSQL DO ZERO")
print("=" * 70)

MYSQL_BIN = r"C:\Program Files\MySQL\MySQL Server 8.0\bin"
MYSQL_DATA = r"C:\ProgramData\MySQL\MySQL Server 8.0\Data"
CONFIG = r"C:\ProgramData\MySQL\MySQL Server 8.0\my.ini"

# PASSO 1: Parar MySQL
print("\n[1/5] Parando MySQL...")
os.system("net stop MySQL80 >nul 2>&1")
time.sleep(2)
os.system("taskkill /F /IM mysqld.exe /T >nul 2>&1")
time.sleep(3)

# PASSO 2: Backup dos dados
print("[2/5] Fazendo backup dos dados...")
backup_dir = r"C:\ProgramData\MySQL\MySQL Server 8.0\Data_backup"
if os.path.exists(MYSQL_DATA):
    try:
        if os.path.exists(backup_dir):
            shutil.rmtree(backup_dir)
        shutil.copytree(MYSQL_DATA, backup_dir)
        print("✓ Backup criado")
    except Exception as e:
        print(f"⚠ Erro no backup: {e}")

# PASSO 3: Inicializar MySQL
print("[3/5] Inicializando MySQL...")
proc = subprocess.Popen(
    f'"{MYSQL_BIN}\\mysqld.exe" --initialize-insecure --defaults-file="{CONFIG}"',
    shell=True,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)
proc.wait()
time.sleep(2)

# PASSO 4: Iniciar MySQL
print("[4/5] Iniciando MySQL...")
os.system(f"net start MySQL80 >nul 2>&1")
time.sleep(5)

# PASSO 5: Criar usuário
print("[5/5] Criando usuário esg_user...")
sql_cmds = """CREATE DATABASE IF NOT EXISTS esg_platform;
CREATE USER 'esg_user'@'localhost' IDENTIFIED WITH mysql_native_password BY '';
CREATE USER 'esg_user'@'127.0.0.1' IDENTIFIED WITH mysql_native_password BY '';
GRANT ALL PRIVILEGES ON *.* TO 'esg_user'@'localhost';
GRANT ALL PRIVILEGES ON *.* TO 'esg_user'@'127.0.0.1';
FLUSH PRIVILEGES;
EXIT;
"""

sql_file = os.path.expandvars(r"%TEMP%\final_setup.sql")
with open(sql_file, 'w', encoding='utf-8') as f:
    f.write(sql_cmds)

os.system(f'type "{sql_file}" | "{MYSQL_BIN}\\mysql.exe" -u root >nul 2>&1')
os.remove(sql_file)

print("\n" + "=" * 70)
print("✅ RESET CONCLUÍDO!")
print("=" * 70)
print("""
Próximas ações:
  python test_db_connection.py
  python setup_users.py
    cd frontend-react && npm run dev
""")

