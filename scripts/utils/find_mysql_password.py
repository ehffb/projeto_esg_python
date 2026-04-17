#!/usr/bin/env python3
"""
Testa senhas comuns do MySQL
"""

import mysql.connector

senhas_comuns = [
    '',              # Senha vazia
    'root',          # Senha = username
    '123456',        # Comum
    'password',      # Comum
    'mysql',         # Comum
    'admin',         # Comum
    '1234',          # Comum
    '12345',         # Comum
    'senha',         # Português
    'senha123',      # Português + números
]

print("=" * 70)
print("TESTANDO SENHAS COMUNS DO MYSQL ROOT")
print("=" * 70)

encontrada = False

for senha in senhas_comuns:
    try:
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password=senha,
            database='mysql'
        )
        print(f"\n✓ SENHA ENCONTRADA: '{senha}'")
        
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()[0]
        print(f"  Versão MySQL: {version}")
        
        cursor.close()
        conn.close()
        
        # Salvar a senha encontrada
        with open('SENHA_MYSQL.txt', 'w') as f:
            f.write(senha)
        print("\n  A senha foi salva em SENHA_MYSQL.txt")
        
        encontrada = True
        break
        
    except mysql.connector.errors.ProgrammingError:
        print(f"  ✗ Senha '{senha}' não funcionou")
    except Exception as err:
        print(f"  ✗ Erro: {err}")

if encontrada:
    print("\n" + "=" * 70)
    print("PRÓXIMO PASSO:")
    print("=" * 70)
    print("""
Atualize config.py com a senha encontrada:

    'password': 'COLE_A_SENHA_AQUI',
    
Depois execute:
    python test_db_connection.py
""")
else:
    print("\n✗ Nenhuma senha comum funcionou.")
    print("A senha do root precisa ser resetada manualmente.")
    print("\nExecute: python reset_mysql_password.py")

