#!/usr/bin/env python3
"""
Script de diagnóstico para problemas de conexão com MySQL
"""

import mysql.connector
from config import DB_CONFIG

print("=" * 60)
print("DIAGNÓSTICO DE CONEXÃO COM BANCO DE DADOS")
print("=" * 60)

print("\n1. Verificando credenciais em config.py:")
print(f"   Host: {DB_CONFIG['host']}")
print(f"   User: {DB_CONFIG['user']}")
print(f"   Password: {'[CONFIGURADA]' if DB_CONFIG['password'] else '[VAZIA]'}")
print(f"   Database: {DB_CONFIG['database']}")

# Teste 1: Conectar sem especificar banco de dados
print("\n2. Testando conexão ao servidor MySQL...")
try:
    conn = mysql.connector.connect(
        host=DB_CONFIG['host'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password']
    )
    print("   ✓ Conexão ao servidor MySQL bem-sucedida!")
    
    cursor = conn.cursor()
    cursor.execute("SELECT VERSION()")
    version = cursor.fetchone()[0]
    print(f"   ✓ Versão MySQL: {version}")
    
    # Teste 2: Verificar se banco existe
    print("\n3. Verificando se banco de dados 'esg_platform' existe...")
    cursor.execute("SHOW DATABASES LIKE 'esg_platform'")
    db_exists = cursor.fetchone()
    
    if db_exists:
        print("   ✓ Banco de dados 'esg_platform' já existe!")
    else:
        print("   ✗ Banco de dados 'esg_platform' NÃO existe!")
        print("   → SOLUÇÃO: Execute o script de configuração:")
        print("      python setup_users.py")
    
    cursor.close()
    conn.close()
    
except mysql.connector.errors.ProgrammingError as err:
    print(f"   ✗ ERRO: Credenciais inválidas!")
    print(f"   → Verifique 'user' e 'password' em config.py")
    print(f"   → Detalhes: {err}")
    
except mysql.connector.errors.DatabaseError as err:
    print(f"   ✗ ERRO: Banco de dados não existe!")
    print(f"   → Detalhes: {err}")
    
except Exception as err:
    print(f"   ✗ ERRO: {type(err).__name__}")
    print(f"   → Verifique se MySQL está rodando em localhost:3306")
    print(f"   → Detalhes: {err}")

# Teste 3: Tentar conexão com banco especificado
print("\n4. Testando conexão ao banco 'esg_platform'...")
try:
    conn = mysql.connector.connect(
        host=DB_CONFIG['host'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        database=DB_CONFIG['database']
    )
    print("   ✓ Conexão ao banco de dados bem-sucedida!")
    
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    
    if tables:
        print(f"   ✓ Banco contém {len(tables)} tabela(s):")
        for table in tables:
            print(f"      - {table[0]}")
    else:
        print("   ⚠ Banco existe mas está vazio!")
        print("   → Execute: python setup_users.py")
    
    cursor.close()
    conn.close()
    
except Exception as err:
    print(f"   ✗ ERRO ao conectar ao banco: {err}")

print("\n" + "=" * 60)
print("PRÓXIMOS PASSOS:")
print("=" * 60)
print("""
Se MySQL não está rodando:
  Windows: Abra 'Serviços' (services.msc) e inicie 'MySQL80'
  
Se credenciais estão erradas:
  1. Abra MySQL Command Line Client
  2. Digite: CREATE USER 'root'@'localhost' IDENTIFIED BY '';
  3. Atualize config.py com as credenciais corretas
  
Se banco não existe:
  1. Certifique-se que MySQL está rodando
  2. Execute: python setup_users.py
  3. Isso criará o banco e as tabelas automaticamente
""")

