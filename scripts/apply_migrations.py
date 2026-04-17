"""
Script para aplicar migrações do banco de dados.
Executa arquivos SQL na pasta database/ em ordem numérica.
"""
import os
import sys
from services.backend.app.db import get_db_connection

def executar_migracao():
    """Executa arquivo de migração SQL."""
    conn = get_db_connection()
    if not conn:
        print("❌ Erro de conexão com o banco de dados.")
        return False
    
    root_dir = os.path.dirname(os.path.dirname(__file__))
    database_dir = os.path.join(root_dir, 'database')
    cursor = conn.cursor()
    try:
        migration_files = [
            '002_create_fornecedor_avaliacao.sql',
            '003_create_avaliacao_e_feedback.sql',
            '004_add_password_reset.sql',
            '005_add_setor_fornecedor.sql',
            '006_add_force_password_change.sql',
            '007_create_cofre.sql',
        ]

        for migration_name in migration_files:
            migration_file = os.path.join(database_dir, migration_name)
            if not os.path.exists(migration_file):
                print(f"⚠️  Migração não encontrada (ignorada): {migration_file}")
                continue

            with open(migration_file, 'r', encoding='utf-8') as f:
                sql_script = f.read()

            # Dividir por ; para executar múltiplas queries
            queries = [q.strip() for q in sql_script.split(';') if q.strip()]

            for query in queries:
                try:
                    print(f"▶️  Executando [{migration_name}]: {query[:60]}...")
                    cursor.execute(query)
                except Exception as e:
                    # Se a coluna já existe, ignora o erro
                    if "Duplicate column name" in str(e) or "1060" in str(e):
                        print(f"⚠️  Coluna já existe (ignorado)")
                    # Se o índice já existe, ignora o erro
                    elif "Duplicate key name" in str(e) or "1061" in str(e):
                        print(f"⚠️  Índice já existe (ignorado)")
                    else:
                        raise e
        
        conn.commit()
        print("✅ Migração aplicada com sucesso!")
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Erro ao aplicar migração: {str(e)}")
        return False
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    executar_migracao()


