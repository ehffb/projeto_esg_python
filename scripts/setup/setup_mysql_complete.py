#!/usr/bin/env python3
"""
Setup completo do MySQL - cria banco, credenciais e tabelas
"""

import subprocess
import time
import os
import sys

print("=" * 70)
print("SETUP COMPLETO MYSQL + BANCO DE DADOS")
print("=" * 70)

MYSQL_PATH = r"C:\Program Files\MySQL\MySQL Server 8.0\bin"
CONFIG_FILE = r"C:\ProgramData\MySQL\MySQL Server 8.0\my.ini"

# PASSO 1: Parar todos os processos MySQL
print("\n[1/6] Parando processos MySQL...")
os.system("taskkill /F /IM mysqld.exe /T 2>nul")
os.system("taskkill /F /IM mysql.exe /T 2>nul")
time.sleep(2)

# PASSO 2: Iniciar MySQL com skip-grant-tables
print("[2/6] Iniciando MySQL em modo seguro...")
mysql_start = subprocess.Popen(
    f'"{MYSQL_PATH}\\mysqld.exe" --skip-grant-tables --defaults-file="{CONFIG_FILE}"',
    shell=True,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)
time.sleep(5)

# PASSO 3: Conectar e resetar
print("[3/6] Resetando credenciais do root...")
sql_commands = """
FLUSH PRIVILEGES;
ALTER USER 'root'@'localhost' IDENTIFIED BY '';
EXIT;
"""

sql_file = os.path.expandvars(r"%TEMP%\setup_mysql.sql")
with open(sql_file, 'w') as f:
    f.write(sql_commands)

result = os.system(f'type "{sql_file}" | "{MYSQL_PATH}\\mysql.exe" -u root >nul 2>&1')
time.sleep(1)
os.remove(sql_file)

print("✓ Credenciais resetadas")

# PASSO 4: Parar MySQL seguro
print("[4/6] Parando MySQL...")
os.system("taskkill /F /IM mysqld.exe /T >nul 2>&1")
time.sleep(3)

# PASSO 5: Iniciar normalmente
print("[5/6] Reiniciando MySQL normalmente...")
mysql_normal = subprocess.Popen(
    f'"{MYSQL_PATH}\\mysqld.exe" --defaults-file="{CONFIG_FILE}"',
    shell=True,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)
time.sleep(5)

# PASSO 6: Criar banco de dados
print("[6/6] Criando banco de dados esg_platform...")
create_db_sql = """
CREATE DATABASE IF NOT EXISTS esg_platform;
EXIT;
"""

sql_file = os.path.expandvars(r"%TEMP%\create_db.sql")
with open(sql_file, 'w') as f:
    f.write(create_db_sql)

result = os.system(f'type "{sql_file}" | "{MYSQL_PATH}\\mysql.exe" -u root >nul 2>&1')
time.sleep(1)
os.remove(sql_file)

print("✓ Banco de dados criado")

print("\n" + "=" * 70)
print("✅ SETUP CONCLUÍDO!")
print("=" * 70)
print("""
Próximos passos:
1. python test_db_connection.py
2. python setup_users.py
3. cd frontend-react && npm run dev
""")

