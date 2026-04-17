#!/usr/bin/env python3
"""
Gerenciamento Consolidado de Usuários
Script CLI para criar, listar, atualizar e deletar usuários no banco de dados
"""

import sys
import os
import mysql.connector
from pathlib import Path

# Adicionar parent directory ao path para importar config
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.backend.app.db import get_db_connection
from services.backend.app.security import gerar_hash_senha
from services.backend.app.user_notifications import gerar_senha_temporaria, enviar_email_credenciais_iniciais
from config import DB_CONFIG

def listar_usuarios():
    """Lista todos os usuários (colaboradores e fornecedores)"""
    conn = get_db_connection()
    if not conn:
        print("❌ Erro: Não foi possível conectar ao banco.")
        return

    cursor = conn.cursor(dictionary=True)

    print("\n" + "=" * 80)
    print("👔 USUÁRIOS COLABORADORES")
    print("=" * 80)
    try:
        cursor.execute("SELECT id_usuario, nome_razao, email, id_papel FROM Usuario_Colaborador ORDER BY id_usuario")
        users = cursor.fetchall()
        if not users:
            print("  Nenhum usuário colaborador encontrado.")
        else:
            for user in users:
                papel_map = {1: "Admin Master", 2: "Auditor", 3: "Gestor"}
                papel = papel_map.get(user['id_papel'], 'Desconhecido')
                print(f"  ID: {user['id_usuario']:<3} | Nome: {user['nome_razao']:<30} | Email: {user['email']:<30} | Papel: {papel}")
    except Exception as e:
        print(f"  ❌ Erro: {e}")

    print("\n" + "=" * 80)
    print("🤝 USUÁRIOS FORNECEDORES")
    print("=" * 80)
    try:
        cursor.execute("SELECT id_usuario, nome_razao, email FROM Usuario_Fornecedor ORDER BY id_usuario")
        users = cursor.fetchall()
        if not users:
            print("  Nenhum usuário fornecedor encontrado.")
        else:
            for user in users:
                print(f"  ID: {user['id_usuario']:<3} | Nome: {user['nome_razao']:<30} | Email: {user['email']:<30}")
    except Exception as e:
        print(f"  ❌ Erro: {e}")

    cursor.close()
    conn.close()
    print("\n")

def criar_colaborador():
    """Criar novo usuário colaborador (Admin Master, Auditor, Gestor)"""
    print("\n" + "=" * 80)
    print("➕ CRIAR NOVO USUÁRIO COLABORADOR")
    print("=" * 80)
    
    nome = input("  Nome completo: ").strip()
    email = input("  Email (ex: usuario@edenred.com): ").strip()
    documento = input("  CPF: ").strip()
    
    print("\n  Escolha o perfil:")
    print("    1 - Admin Master")
    print("    2 - Auditor")
    print("    3 - Gestor")
    papel_choice = input("  Opção (1-3): ").strip()
    
    papel_map = {"1": 1, "2": 2, "3": 3}
    papel_id = papel_map.get(papel_choice)
    papel_nome_map = {1: "Admin Master", 2: "Auditor", 3: "Gestor"}
    
    if not papel_id:
        print("  ❌ Opção inválida!")
        return
    
    if not all([nome, email, documento]):
        print("  ❌ Todos os campos são obrigatórios!")
        return
    
    conn = get_db_connection()
    if not conn:
        print("  ❌ Erro de conexão com banco de dados.")
        return
    
    cursor = conn.cursor()
    
    try:
        senha_temporaria = gerar_senha_temporaria()
        senha_hash = gerar_hash_senha(senha_temporaria)
        cursor.execute(
            """INSERT INTO Usuario_Colaborador 
               (id_papel, documento, nome_razao, email, senha_hash, force_password_change) 
               VALUES (%s, %s, %s, %s, %s, 1)""",
            (papel_id, documento, nome, email, senha_hash)
        )
        email_enviado, erro_email = enviar_email_credenciais_iniciais(
            email,
            senha_temporaria,
            nome_destinatario=nome,
            tipo_usuario="colaborador",
        )
        if not email_enviado:
            conn.rollback()
            print(f"  ❌ Não foi possível enviar as credenciais por e-mail: {erro_email}")
            return

        conn.commit()
        print(f"\n  ✅ Colaborador '{nome}' criado com sucesso como {papel_nome_map[papel_id]}!")
        print(f"     Email: {email}")
        print("     Credenciais iniciais enviadas por e-mail.")
    except Exception as e:
        print(f"  ❌ Erro ao criar colaborador: {e}")
    finally:
        cursor.close()
        conn.close()

def criar_fornecedor():
    """Criar novo usuário fornecedor"""
    print("\n" + "=" * 80)
    print("➕ CRIAR NOVO USUÁRIO FORNECEDOR")
    print("=" * 80)
    
    nome = input("  Razão Social / Nome: ").strip()
    email = input("  Email corporativo: ").strip()
    documento = input("  CNPJ: ").strip()
    ramo = input("  Ramo de atividade (opcional): ").strip()
    
    if not all([nome, email, documento]):
        print("  ❌ Todos os campos são obrigatórios!")
        return
    
    conn = get_db_connection()
    if not conn:
        print("  ❌ Erro de conexão com banco de dados.")
        return
    
    cursor = conn.cursor()
    
    try:
        senha_temporaria = gerar_senha_temporaria()
        senha_hash = gerar_hash_senha(senha_temporaria)
        cursor.execute(
            """INSERT INTO Usuario_Fornecedor 
               (documento, nome_razao, email, senha_hash, force_password_change) 
               VALUES (%s, %s, %s, %s, 1)""",
            (documento, nome, email, senha_hash)
        )
        email_enviado, erro_email = enviar_email_credenciais_iniciais(
            email,
            senha_temporaria,
            nome_destinatario=nome,
            tipo_usuario="fornecedor",
        )
        if not email_enviado:
            conn.rollback()
            print(f"  ❌ Não foi possível enviar as credenciais por e-mail: {erro_email}")
            return

        conn.commit()
        print(f"\n  ✅ Fornecedor '{nome}' criado com sucesso!")
        print(f"     Email: {email}")
        print("     Credenciais iniciais enviadas por e-mail.")
        if ramo:
            print(f"     Ramo: {ramo}")
    except Exception as e:
        print(f"  ❌ Erro ao criar fornecedor: {e}")
    finally:
        cursor.close()
        conn.close()

def atualizar_senha():
    """Atualizar senha de usuário existente"""
    print("\n" + "=" * 80)
    print("🔑 ATUALIZAR SENHA DE USUÁRIO")
    print("=" * 80)
    
    email = input("  Email do usuário: ").strip()
    nova_senha = input("  Nova senha: ").strip()
    tipo = input("  Tipo (colaborador/fornecedor): ").strip().lower()
    
    if tipo not in ['colaborador', 'fornecedor']:
        print("  ❌ Tipo inválido!")
        return
    
    if len(nova_senha) < 6:
        print("  ❌ Senha deve ter no mínimo 6 caracteres!")
        return
    
    conn = get_db_connection()
    if not conn:
        print("  ❌ Erro de conexão com banco de dados.")
        return
    
    cursor = conn.cursor()
    senha_hash = gerar_hash_senha(nova_senha)
    
    tabela = "Usuario_Colaborador" if tipo == "colaborador" else "Usuario_Fornecedor"
    query = f"UPDATE {tabela} SET senha_hash = %s WHERE email = %s"
    
    try:
        cursor.execute(query, (senha_hash, email))
        conn.commit()
        if cursor.rowcount > 0:
            print(f"\n  ✅ Senha atualizada com sucesso para {email}!")
            print(f"     Nova senha: {nova_senha}")
        else:
            print(f"  ❌ Usuário não encontrado: {email}")
    except Exception as e:
        print(f"  ❌ Erro ao atualizar senha: {e}")
    finally:
        cursor.close()
        conn.close()

def menu_principal():
    """Menu CLI principal"""
    while True:
        print("\n" + "=" * 80)
        print("👥 GERENCIAMENTO DE USUÁRIOS - PLATAFORMA ESG")
        print("=" * 80)
        print("  1. Listar todos os usuários")
        print("  2. Criar novo colaborador")
        print("  3. Criar novo fornecedor")
        print("  4. Atualizar senha de usuário")
        print("  5. Sair")
        print("-" * 80)
        
        opcao = input("  Escolha uma opção (1-5): ").strip()
        
        if opcao == "1":
            listar_usuarios()
        elif opcao == "2":
            criar_colaborador()
        elif opcao == "3":
            criar_fornecedor()
        elif opcao == "4":
            atualizar_senha()
        elif opcao == "5":
            print("\n  👋 Até logo!\n")
            break
        else:
            print("  ❌ Opção inválida! Tente novamente.")

if __name__ == "__main__":
    menu_principal()


