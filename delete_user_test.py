import mysql.connector
import os
from config import DB_CONFIG

# Filtrar apenas as chaves suportadas pelo mysql.connector
db_config_filtered = {
    'host': DB_CONFIG.get('host'),
    'user': DB_CONFIG.get('user'),
    'password': DB_CONFIG.get('password'),
    'database': DB_CONFIG.get('database')
}
conn = mysql.connector.connect(**db_config_filtered)
cursor = conn.cursor()

try:
    email_alvo = os.getenv("DELETE_USER_TARGET_EMAIL", "usuario@example.com")
    cursor.execute("DELETE FROM Usuario_Colaborador WHERE email = %s", (email_alvo,))
    deletados_colab = cursor.rowcount
    cursor.execute("DELETE FROM Usuario_Fornecedor WHERE email = %s", (email_alvo,))
    conn.commit()
    linhas_deletadas = deletados_colab + cursor.rowcount
    if linhas_deletadas > 0:
        print(f"✅ {linhas_deletadas} usuário(s) deletado(s) com sucesso!")
    else:
        print("⚠️ Nenhum usuário encontrado com este email.")
except Exception as e:
    print(f"❌ Erro ao deletar: {e}")
    conn.rollback()
finally:
    cursor.close()
    conn.close()

