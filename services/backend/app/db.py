import mysql.connector
import os
from pathlib import Path
from mysql.connector import errorcode
from services.backend.app.security import gerar_hash_senha
from config import DB_CONFIG

SQL_SETUP_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'setup_rbac.sql')

ultimo_erro_db = None


def _mysql_ssl_kwargs():
    ssl_mode = (DB_CONFIG.get('ssl_mode') or 'disabled').strip().lower()
    ssl_ca = (DB_CONFIG.get('ssl_ca') or '').strip()
    ssl_cert = (DB_CONFIG.get('ssl_cert') or '').strip()
    ssl_key = (DB_CONFIG.get('ssl_key') or '').strip()

    if ssl_mode == 'disabled':
        return {}

    ssl_kwargs = {}
    if ssl_ca and Path(ssl_ca).exists():
        ssl_kwargs['ssl_ca'] = ssl_ca
    if ssl_cert and ssl_key and Path(ssl_cert).exists() and Path(ssl_key).exists():
        ssl_kwargs['ssl_cert'] = ssl_cert
        ssl_kwargs['ssl_key'] = ssl_key

    if not ssl_kwargs:
        return {}

    ssl_kwargs['ssl_verify_cert'] = DB_CONFIG.get('ssl_verify_cert', False)
    ssl_kwargs['ssl_verify_identity'] = DB_CONFIG.get('ssl_verify_identity', False)
    return ssl_kwargs


def _criar_schema_se_nao_existir(conn):
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES LIKE 'Usuario_Colaborador'")
    if cursor.fetchone():
        # garante colunas extras caso seja DB antigo
        _garantir_colunas_usuario(cursor)
        cursor.close()
        return

    if not os.path.exists(SQL_SETUP_PATH):
        cursor.close()
        raise FileNotFoundError(f"Não encontrou o script de criação de schema em: {SQL_SETUP_PATH}")

    with open(SQL_SETUP_PATH, 'r', encoding='utf-8') as f:
        sql = f.read()

    for stmt in sql.split(';'):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)
    conn.commit()
    cursor.close()


def _garantir_colunas_usuario(cursor):
    # Para Usuario_Colaborador
    cursor.execute("SHOW COLUMNS FROM Usuario_Colaborador LIKE 'tentativas_falhas'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Colaborador ADD COLUMN tentativas_falhas INT NOT NULL DEFAULT 0")
    cursor.execute("SHOW COLUMNS FROM Usuario_Colaborador LIKE 'data_bloqueio'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Colaborador ADD COLUMN data_bloqueio DATETIME NULL DEFAULT NULL")
    cursor.execute("SHOW COLUMNS FROM Usuario_Colaborador LIKE 'criado_em'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Colaborador ADD COLUMN criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP")
    cursor.execute("SHOW COLUMNS FROM Usuario_Colaborador LIKE 'force_password_change'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Colaborador ADD COLUMN force_password_change TINYINT(1) NOT NULL DEFAULT 0")

    # Para Usuario_Fornecedor
    cursor.execute("SHOW COLUMNS FROM Usuario_Fornecedor LIKE 'tentativas_falhas'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN tentativas_falhas INT NOT NULL DEFAULT 0")
    cursor.execute("SHOW COLUMNS FROM Usuario_Fornecedor LIKE 'data_bloqueio'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN data_bloqueio DATETIME NULL DEFAULT NULL")
    cursor.execute("SHOW COLUMNS FROM Usuario_Fornecedor LIKE 'criado_em'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP")
    cursor.execute("SHOW COLUMNS FROM Usuario_Fornecedor LIKE 'force_password_change'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN force_password_change TINYINT(1) NOT NULL DEFAULT 0")



def _garantir_usuarios_padrao(conn):
    cursor = conn.cursor()
    # Verificar colaboradores
    cursor.execute("SELECT COUNT(*) FROM Usuario_Colaborador WHERE email IN (%s, %s, %s)", ('admin@edenred.com', 'auditor@edenred.com', 'root@edenred.com'))
    count_colab = cursor.fetchone()[0]
    # Verificar fornecedores
    cursor.execute("SELECT COUNT(*) FROM Usuario_Fornecedor WHERE email = %s", ('contato@fornecedor.com',))
    count_forn = cursor.fetchone()[0]

    senha_hash = gerar_hash_senha('senha123')

    if count_colab < 3:
        entries_colab = [
            (1, '11122233344', 'Admin Edenred', 'admin@edenred.com', senha_hash),
            (2, '22233344455', 'Auditor Edenred', 'auditor@edenred.com', senha_hash),
            (1, '00000000000', 'Root Admin', 'root@edenred.com', senha_hash)
        ]
        for entry in entries_colab:
            try:
                cursor.execute(
                    "INSERT IGNORE INTO Usuario_Colaborador (id_papel, documento, nome_razao, email, senha_hash, force_password_change) VALUES (%s, %s, %s, %s, %s, 1)",
                    entry
                )
            except Exception:
                pass

    if count_forn < 1:
        try:
            cursor.execute(
                "INSERT IGNORE INTO Usuario_Fornecedor (documento, nome_razao, email, senha_hash, force_password_change) VALUES (%s, %s, %s, %s, 1)",
                ('12345678000199', 'Fornecedor Exemplo', 'contato@fornecedor.com', senha_hash)
            )
        except Exception:
            pass

    conn.commit()
    cursor.close()


def _criar_database_se_nao_existir():
    conn = mysql.connector.connect(
        host=DB_CONFIG['host'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        **_mysql_ssl_kwargs()
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
    conn.commit()
    cursor.close()
    conn.close()


def get_db_connection():
    """Conexão direta usando configurações do config.py"""
    global ultimo_erro_db
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database'],
            **_mysql_ssl_kwargs()
        )
    except mysql.connector.Error as err:
        if getattr(err, 'errno', None) == errorcode.ER_BAD_DB_ERROR or 'Unknown database' in str(err):
            try:
                _criar_database_se_nao_existir()
                conn = mysql.connector.connect(
                    host=DB_CONFIG['host'],
                    user=DB_CONFIG['user'],
                    password=DB_CONFIG['password'],
                    database=DB_CONFIG['database'],
                    **_mysql_ssl_kwargs()
                )
            except mysql.connector.Error as err_inner:
                ultimo_erro_db = f"Erro ao criar/conectar ao banco esg_platform: {err_inner}"
                print(ultimo_erro_db)
                return None
        else:
            ultimo_erro_db = f"Erro ao conectar ao MySQL: {err}"
            print(ultimo_erro_db)
            return None

    try:
        # Garante que as tabelas necessárias estejam criadas
        _criar_schema_se_nao_existir(conn)
        # Garante que existam usuários iniciais para teste (admin/auditor/fornecedor)
        _garantir_usuarios_padrao(conn)

        return conn
    except mysql.connector.Error as err:
        ultimo_erro_db = f"Erro ao inicializar schema MySQL: {err}"
        print(ultimo_erro_db)
        if conn:
            conn.close()
        return None
    except Exception as err:
        ultimo_erro_db = f"Erro ao inicializar schema MySQL: {err}"
        print(ultimo_erro_db)
        if conn:
            conn.close()
        return None

