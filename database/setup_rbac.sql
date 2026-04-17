CREATE DATABASE IF NOT EXISTS esg_platform;
USE esg_platform;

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

-- 4. Usuários Colaboradores (Admin Master, Auditor, Gestor)
CREATE TABLE IF NOT EXISTS Usuario_Colaborador (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    id_papel INT NOT NULL,
    documento VARCHAR(18) UNIQUE NOT NULL, -- CPF
    nome_razao VARCHAR(150) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    status ENUM('Ativo', 'Bloqueado') DEFAULT 'Ativo',
    tentativas_falhas INT NOT NULL DEFAULT 0,
    data_bloqueio DATETIME NULL DEFAULT NULL,
    force_password_change TINYINT(1) NOT NULL DEFAULT 0,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_papel) REFERENCES Papel(id_papel)
);

-- 5. Usuários Fornecedores
CREATE TABLE IF NOT EXISTS Usuario_Fornecedor (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    documento VARCHAR(18) UNIQUE NOT NULL, -- CNPJ
    nome_razao VARCHAR(150) NOT NULL,
    setor VARCHAR(100) DEFAULT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    contato_nome VARCHAR(255) DEFAULT NULL,
    contato_cargo VARCHAR(150) DEFAULT NULL,
    num_colaboradores VARCHAR(100) DEFAULT NULL,
    faturamento_anual VARCHAR(100) DEFAULT NULL,
    status ENUM('Ativo', 'Bloqueado') DEFAULT 'Ativo',
    tentativas_falhas INT NOT NULL DEFAULT 0,
    data_bloqueio DATETIME NULL DEFAULT NULL,
    force_password_change TINYINT(1) NOT NULL DEFAULT 0,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 5. Trilha de Auditoria (Logs Imutáveis)
CREATE TABLE IF NOT EXISTS Log_Auditoria (
    id_log INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT, -- Pode ser NULL se for tentativa de login falha
    acao VARCHAR(255) NOT NULL,
    recurso_acessado VARCHAR(100) NOT NULL,
    ip_origem VARCHAR(45),
    data_hora DATETIME DEFAULT CURRENT_TIMESTAMP,
    hash_assinatura VARCHAR(256) NOT NULL -- Garante que o log não foi alterado no banco de dados
    -- Não há FK polimórfico para tipos mistos de usuário (Colaborador / Fornecedor)
);

-- INSERÇÕES BÁSICAS PARA O SISTEMA FUNCIONAR
INSERT IGNORE INTO Papel (nome_papel) VALUES ('Admin Master'), ('Auditor'), ('Gestor');

INSERT IGNORE INTO Permissao (nome_permissao) VALUES 
('criar_usuario'),
('gestao_usuarios'),
('ver_logs'),
('responder_form'),
('ver_ranking_geral'),
('ver_meu_score'),
('gestao_questionarios'),
('ver_questionarios_recebidos'),
('gestao_plano_acao');

-- Dando permissões por nome de papel/permissão (idempotente)
INSERT IGNORE INTO Papel_Permissao (id_papel, id_permissao)
SELECT p.id_papel, pe.id_permissao
FROM Papel p
JOIN Permissao pe ON pe.nome_permissao IN (
    'criar_usuario',
    'gestao_usuarios',
    'ver_logs',
    'ver_ranking_geral',
    'ver_meu_score',
    'gestao_questionarios',
    'ver_questionarios_recebidos',
    'gestao_plano_acao'
)
WHERE p.nome_papel = 'Admin Master';

INSERT IGNORE INTO Papel_Permissao (id_papel, id_permissao)
SELECT p.id_papel, pe.id_permissao
FROM Papel p
JOIN Permissao pe ON pe.nome_permissao IN ('ver_logs', 'ver_ranking_geral')
WHERE p.nome_papel = 'Auditor';

INSERT IGNORE INTO Papel_Permissao (id_papel, id_permissao)
SELECT p.id_papel, pe.id_permissao
FROM Papel p
JOIN Permissao pe ON pe.nome_permissao IN (
    'ver_ranking_geral',
    'ver_meu_score',
    'gestao_questionarios',
    'ver_questionarios_recebidos',
    'gestao_plano_acao'
)
WHERE p.nome_papel = 'Gestor';