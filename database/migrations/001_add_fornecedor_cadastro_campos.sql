-- database/migrations/001_add_fornecedor_cadastro_campos.sql
-- Adiciona os campos completos de cadastro do fornecedor

USE esg_platform;

ALTER TABLE Usuario_Fornecedor
    ADD COLUMN contato_nome VARCHAR(255) NULL,
    ADD COLUMN contato_cargo VARCHAR(150) NULL,
    ADD COLUMN num_colaboradores VARCHAR(100) NULL,
    ADD COLUMN faturamento_anual VARCHAR(100) NULL;

-- Verificação opcional
SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = DATABASE()
  AND TABLE_NAME = 'Usuario_Fornecedor'
  AND COLUMN_NAME IN ('contato_nome', 'contato_cargo', 'num_colaboradores', 'faturamento_anual')
ORDER BY COLUMN_NAME;
