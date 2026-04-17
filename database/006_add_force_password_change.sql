-- Migração: adicionar flag de troca obrigatória de senha no primeiro acesso
-- Data: 2026-04-02
-- Descrição: força redefinição de senha para novos usuários após MFA

ALTER TABLE Usuario_Colaborador
ADD COLUMN force_password_change TINYINT(1) NOT NULL DEFAULT 0;

ALTER TABLE Usuario_Fornecedor
ADD COLUMN force_password_change TINYINT(1) NOT NULL DEFAULT 0;
