import mysql.connector
from services.backend.app.security import gerar_hash_senha
from config import DB_CONFIG

SENHA_PADRAO = 'SenhaForte123!'

conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor()

try:
    senha_hash = gerar_hash_senha(SENHA_PADRAO)
    
    cursor.execute("UPDATE Usuario_Colaborador SET senha_hash=%s WHERE status='Ativo'", (senha_hash,))
    print(f'Colaboradores atualizados: {cursor.rowcount}')

    cursor.execute("UPDATE Usuario_Fornecedor SET senha_hash=%s WHERE status='Ativo'", (senha_hash,))
    print(f'Fornecedores atualizados: {cursor.rowcount}')

    conn.commit()
    print('✅ Senhas padronizadas com sucesso.')
finally:
    cursor.close()
    conn.close()


