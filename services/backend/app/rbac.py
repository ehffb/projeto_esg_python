# backend/rbac.py
from services.backend.app.db import get_db_connection

def obter_permissoes_usuario(id_usuario, tipo_usuario='colaborador'):
    """Busca todas as permissões atreladas ao papel deste usuário."""
    conn = get_db_connection()
    permissoes = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        if tipo_usuario == 'colaborador':
            query = """
                SELECT p.nome_permissao
                FROM Permissao p
                JOIN Papel_Permissao pp ON p.id_permissao = pp.id_permissao
                JOIN Usuario_Colaborador uc ON uc.id_papel = pp.id_papel
                WHERE uc.id_usuario = %s
            """
        else:  # fornecedor
            # Fornecedores têm permissões padrão para responder questionário e ver dashboard
            permissoes = ['responder_form', 'ver_dashboard_fornecedor', 'preencher_questionario']
            cursor.close()
            conn.close()
            return permissoes

        cursor.execute(query, (id_usuario,))
        resultados = cursor.fetchall()
        permissoes = [linha['nome_permissao'] for linha in resultados]
        cursor.close()
        conn.close()
    return permissoes

def obter_nome_papel(id_usuario, tipo_usuario='colaborador'):
    """Retorna o nome bonito do papel (ex: 'Admin Master')."""
    if tipo_usuario == 'fornecedor':
        return 'Fornecedor'

    conn = get_db_connection()
    papel = "Desconhecido"
    if conn:
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT p.nome_papel FROM Papel p
            JOIN Usuario_Colaborador uc ON p.id_papel = uc.id_papel
            WHERE uc.id_usuario = %s
        """
        cursor.execute(query, (id_usuario,))
        resultado = cursor.fetchone()
        if resultado:
            papel = resultado['nome_papel']
        cursor.close()
        conn.close()
    return papel

