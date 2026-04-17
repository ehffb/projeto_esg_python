USE esg_platform;

ALTER TABLE Usuario_Fornecedor
ADD COLUMN setor VARCHAR(100) NULL AFTER nome_razao;
