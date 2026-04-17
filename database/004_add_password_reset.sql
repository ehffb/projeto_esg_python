-- Migração: Adicionar colunas para recuperação de senha
-- Data: 2026-04-01
-- Descrição: Adiciona suporte a recuperação de senha com código

ALTER TABLE Usuario_Colaborador 
ADD COLUMN password_reset_code VARCHAR(6) NULL DEFAULT NULL,
ADD COLUMN password_reset_expires DATETIME NULL DEFAULT NULL;

ALTER TABLE Usuario_Fornecedor 
ADD COLUMN password_reset_code VARCHAR(6) NULL DEFAULT NULL,
ADD COLUMN password_reset_expires DATETIME NULL DEFAULT NULL;

-- Adicionar índices para melhor performance
CREATE INDEX idx_reset_code_colaborador 
ON Usuario_Colaborador(password_reset_code, password_reset_expires);

CREATE INDEX idx_reset_code_fornecedor 
ON Usuario_Fornecedor(password_reset_code, password_reset_expires);
