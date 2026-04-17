#!/usr/bin/env python3
"""
Script para reset de senha do MySQL root
Execute isto se não souber a senha do root
"""

import subprocess
import sys
import os

print("=" * 70)
print("RESET DE SENHA DO MYSQL ROOT")
print("=" * 70)

print("""
PASSO 1: Parar o serviço MySQL
- Abra Serviços (services.msc)
- Procure por 'MySQL80' 
- Clique com direito → Parar
- Aguarde até mostrar 'Parado'

PASSO 2: Inicie MySQL sem autenticação (copie o comando abaixo):

cd "C:\\Program Files\\MySQL\\MySQL Server 8.0\\bin"
mysqld --skip-grant-tables

PASSO 3: Em outro terminal (ou PowerShell), conecte-se sem autenticação:
mysql -u root

PASSO 4: Cole este comando para resetar a senha para vazia:

FLUSH PRIVILEGES;
ALTER USER 'root'@'localhost' IDENTIFIED BY '';
EXIT;

PASSO 5: Reinicie o MySQL normalmente via services.msc

DEPOIS: Execute novamente:
python test_db_connection.py
""")

input("\nPressione ENTER quando terminar os passos acima...")

print("\nTentando conectar novamente...")
os.system("python test_db_connection.py")

