#!/usr/bin/env python3
"""
Criar schema do banco de dados
"""

import mysql.connector
from config import DB_CONFIG

print("=" * 70)
print("CRIANDO SCHEMA DO BANCO DE DADOS")
print("=" * 70)

conn = mysql.connector.connect(
    host=DB_CONFIG['host'],
    user=DB_CONFIG['user'],
    password=DB_CONFIG['password'],
    database=DB_CONFIG['database']
)

cursor = conn.cursor()

# SQL para criar as tabelas
sql_commands = """
-- 1. RBAC: Papéis (Roles)
CREATE TABLE IF NOT EXISTS Papel (
    id_papel INT AUTO_INCREMENT PRIMARY KEY,
    nome_papel VARCHAR(50) UNIQUE NOT NULL
);

-- 2. RBAC: Permissões (Permissions)
CREATE TABLE IF NOT EXISTS Permissao (
    id_permissao INT AUTO_INCREMENT PRIMARY KEY,
    nome_permissao VARCHAR(100) UNIQUE NOT NULL
);

-- 3. RBAC: Relacionamento Papel x Permissão
CREATE TABLE IF NOT EXISTS Papel_Permissao (
    id_papel INT,
    id_permissao INT,
    PRIMARY KEY (id_papel, id_permissao),
    FOREIGN KEY (id_papel) REFERENCES Papel(id_papel),
    FOREIGN KEY (id_permissao) REFERENCES Permissao(id_permissao)
);

-- 4. Usuários Colaboradores
CREATE TABLE IF NOT EXISTS Usuario_Colaborador (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    id_papel INT NOT NULL,
    documento VARCHAR(18) UNIQUE NOT NULL,
    nome_razao VARCHAR(150) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    status ENUM('Ativo', 'Bloqueado') DEFAULT 'Ativo',
    tentativas_falhas INT NOT NULL DEFAULT 0,
    data_bloqueio DATETIME NULL DEFAULT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_papel) REFERENCES Papel(id_papel)
);

-- 5. Usuários Fornecedores
CREATE TABLE IF NOT EXISTS Usuario_Fornecedor (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    documento VARCHAR(18) UNIQUE NOT NULL,
    nome_razao VARCHAR(150) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    status ENUM('Ativo', 'Bloqueado') DEFAULT 'Ativo',
    tentativas_falhas INT NOT NULL DEFAULT 0,
    data_bloqueio DATETIME NULL DEFAULT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 6. Trilha de Auditoria
CREATE TABLE IF NOT EXISTS Log_Auditoria (
    id_log INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT,
    acao VARCHAR(255) NOT NULL,
    recurso_acessado VARCHAR(100) NOT NULL,
    ip_origem VARCHAR(45),
    data_hora DATETIME DEFAULT CURRENT_TIMESTAMP,
    hash_assinatura VARCHAR(256) NOT NULL
);

-- Inserções básicas
INSERT INTO Papel (nome_papel) VALUES ('Admin Master'), ('Auditor'), ('Gestor');

INSERT INTO Permissao (nome_permissao) VALUES 
('criar_usuario'), ('ver_logs'), ('responder_form'), ('ver_ranking_geral'), ('ver_meu_score');

INSERT IGNORE INTO Papel_Permissao (id_papel, id_permissao) VALUES (1, 1), (1, 2), (1, 4), (1, 5);
INSERT IGNORE INTO Papel_Permissao (id_papel, id_permissao) VALUES (2, 2);
INSERT IGNORE INTO Papel_Permissao (id_papel, id_permissao) VALUES (3, 4), (3, 5);
"""

# Executar cada comando
for stmt in sql_commands.split(';'):
    stmt = stmt.strip()
    if stmt:
        try:
            cursor.execute(stmt)
            conn.commit()
            print(f"✓ {stmt.split()[0:5]}")
        except Exception as e:
            print(f"⚠ {e}")

cursor.close()
conn.close()

print("\n" + "=" * 70)
print("✅ SCHEMA CRIADO COM SUCESSO!")
print("=" * 70)
print("\nAgora execute:")
print("  python setup_users.py")

