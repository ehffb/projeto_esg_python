import socket
from services.backend.app.db import get_db_connection
from services.backend.app.security import gerar_assinatura_digital

def registrar_log(id_usuario, acao, recurso_acessado, dados_extras=""):
    """
    Grava a ação no banco de dados.
    Gera uma assinatura digital para garantir que um DBA mal intencionado
    não altere os logs direto no banco de dados.
    """
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        ip_origem = socket.gethostbyname(socket.gethostname())  # Pega IP da máquina

        # Gera o hash WORM para o Log
        hash_assinatura = gerar_assinatura_digital(id_usuario, acao, dados_extras)

        query = """
            INSERT INTO Log_Auditoria (id_usuario, acao, recurso_acessado, ip_origem, hash_assinatura)
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(query, (id_usuario, acao, recurso_acessado, ip_origem, hash_assinatura))
        conn.commit()
        cursor.close()
        conn.close()


def obter_logs(limit=100):
    """Retorna logs mais recentes para visualização de auditoria."""
    conn = get_db_connection()
    registros = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT l.*, COALESCE(uc.nome_razao, uf.nome_razao, 'Sistema') AS usuario_nome
            FROM Log_Auditoria l
            LEFT JOIN Usuario_Colaborador uc ON l.id_usuario = uc.id_usuario
            LEFT JOIN Usuario_Fornecedor uf ON l.id_usuario = uf.id_usuario
            ORDER BY l.data_hora DESC LIMIT %s
        """
        cursor.execute(query, (limit,))
        registros = cursor.fetchall()
        cursor.close()
        conn.close()
    return registros

