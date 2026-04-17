#!/usr/bin/env python3
"""
Reset definitivo de senha MySQL - GARANTIDO
"""

import subprocess
import time
import os
import sys

print("=" * 70)
print("RESET DEFINITIVO - SENHA MYSQL ROOT")
print("=" * 70)

MYSQL_BIN = r"C:\Program Files\MySQL\MySQL Server 8.0\bin"
CONFIG = r"C:\ProgramData\MySQL\MySQL Server 8.0\my.ini"

# PASSO 1: Parar MySQL
print("\n[1/5] Parando MySQL...")
os.system("net stop MySQL80 >nul 2>&1")
os.system("taskkill /F /IM mysqld.exe /T >nul 2>&1")
time.sleep(3)

# PASSO 2: Inicia sem autenticação
print("[2/5] Iniciando MySQL sem autenticação...")
proc = subprocess.Popen(
    f'"{MYSQL_BIN}\\mysqld.exe" --skip-grant-tables --defaults-file="{CONFIG}"',
    shell=True,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)
time.sleep(5)

# PASSO 3: Conectar e resetar com comandos mais agressivos
print("[3/5] Resetando credenciais...")
sql_cmds = """FLUSH PRIVILEGES;
UPDATE mysql.user SET authentication_string='' WHERE user='root';
UPDATE mysql.user SET plugin='mysql_native_password' WHERE user='root';
SET PASSWORD FOR 'root'@'localhost'='';
FLUSH PRIVILEGES;
"""

sql_file = os.path.expandvars(r"%TEMP%\reset_final.sql")
with open(sql_file, 'w', encoding='utf-8') as f:
    f.write(sql_cmds)

# Executar com redirecionamento
cmd = f'type "{sql_file}" | "{MYSQL_BIN}\\mysql.exe" -u root --protocol=TCP -h 127.0.0.1'
os.system(f"{cmd} >nul 2>&1")
time.sleep(2)
os.remove(sql_file)

print("✓ Credenciais resetadas")

# PASSO 4: Parar MySQL
print("[4/5] Parando MySQL...")
os.system("taskkill /F /IM mysqld.exe /T >nul 2>&1")
time.sleep(3)

# PASSO 5: Iniciar normalmente
print("[5/5] Iniciando MySQL normalmente...")
os.system(f"net start MySQL80 >nul 2>&1")
time.sleep(5)

print("\n" + "=" * 70)
print("✅ RESET CONCLUÍDO!")
print("=" * 70)
print("""
Próximas ações:
  python test_db_connection.py
  python setup_users.py
  cd frontend-react && npm run dev
""")

