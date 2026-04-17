import mysql.connector
from config import DB_CONFIG

conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor(dictionary=True)

try:
    print('COLABORADORES')
    cursor.execute("SELECT id_usuario, nome_razao, email, status FROM Usuario_Colaborador ORDER BY id_usuario")
    for row in cursor.fetchall():
        print(f"{row['id_usuario']} | {row['nome_razao']} | {row['email']} | {row['status']}")

    print('\nFORNECEDORES')
    cursor.execute("SELECT id_usuario, nome_razao, email, status FROM Usuario_Fornecedor ORDER BY id_usuario")
    for row in cursor.fetchall():
        print(f"{row['id_usuario']} | {row['nome_razao']} | {row['email']} | {row['status']}")
finally:
    cursor.close()
    conn.close()
