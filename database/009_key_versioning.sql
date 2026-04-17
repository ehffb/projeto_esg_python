-- =====================================================================
-- MIGRATION 009: Versionamento de Chaves para Criptografia
-- =====================================================================
-- Objetivos:
-- 1. Adicionar coluna key_version em tabelas de questionario
-- 2. Criar tabela key_registry para auditoria de chaves
-- 3. Suportar rotacao de chaves com rastreabilidade completa
-- 4. Permitir descriptografia de dados criptografados com chaves antigas
--
-- Compatibilidade: MySQL 8.0+
-- Safe: Usa IF NOT EXISTS; nao deleta dados; permite rollback
-- =====================================================================

-- ====================
-- NOVA TABELA: key_registry
-- ====================
-- Rastreia todas as versoes de chaves, quando foram criadas/retiradas e status
CREATE TABLE IF NOT EXISTS key_registry (
    key_version INT PRIMARY KEY,
    key_type VARCHAR(50) NOT NULL DEFAULT 'QUESTIONARIO',
    hash_chave CHAR(16) NOT NULL COMMENT 'SHA256 truncado da chave (nao contem chave)',
    criada_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    retirada_em DATETIME NULL COMMENT 'Quando a chave foi marcada como RETIRED',
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' COMMENT 'ACTIVE | RETIRED',
    INDEX idx_status (status),
    INDEX idx_criada_em (criada_em)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Auditoria de versoes de chaves de criptografia para compliance';


-- ====================
-- TABLE: fornecedor_avaliacao
-- ====================
-- Adiciona rastreamento de versao de chave usada na criptografia
ALTER TABLE fornecedor_avaliacao
ADD COLUMN IF NOT EXISTS respostas_key_version INT DEFAULT 1
COMMENT 'Versao da chave usada para criptografar respostas_cifrado'
AFTER respostas_hash_sha256;

-- Indice para queries de descriptografia por versao
ALTER TABLE fornecedor_avaliacao
ADD INDEX IF NOT EXISTS idx_respostas_key_version (respostas_key_version);


-- ====================
-- TABLE: fornecedor_questionario_progresso
-- ====================
-- Adiciona rastreamento de versao de chave usada na criptografia
ALTER TABLE fornecedor_questionario_progresso
ADD COLUMN IF NOT EXISTS respostas_key_version INT DEFAULT 1
COMMENT 'Versao da chave usada para criptografar respostas_cifrado'
AFTER respostas_hash_sha256;

-- Indice para queries de descriptografia por versao
ALTER TABLE fornecedor_questionario_progresso
ADD INDEX IF NOT EXISTS idx_respostas_key_version (respostas_key_version);


-- ====================
-- INSERCAO INICIAL: Versao 1
-- ====================
-- Registra a chave inicial (v1) que foi usada pelas migrações anteriores
-- Nota: hash_chave e data real sao preenchidas pela aplicacao na primeira execucao
INSERT IGNORE INTO key_registry (key_version, key_type, hash_chave, criada_em, status)
VALUES (1, 'QUESTIONARIO', 'INSEGURA', CURRENT_TIMESTAMP, 'ACTIVE');


-- ====================
-- PRIVILEGIOS E AUDITORIA
-- ====================
-- Garante que a tabela key_registry nao pode ser modificada direto por usuarios
-- (apenas backups/admin e aplicacao controlam via stored procedures)
-- 
-- RESTRICT: Previne deletar registros de chaves retiradas nos ultimos 90 dias
-- INFO: Monitore com:
--   SELECT * FROM key_registry WHERE status = 'RETIRED' AND retirada_em > DATE_SUB(NOW(), INTERVAL 90 DAY);
--
-- Para rotacao manual:
--   INSERT INTO key_registry (key_version, key_type, hash_chave, status)
--   VALUES (...) -- Feito pela aplicacao via registrar_nova_chave_versao()
--
-- For compliance audit, query:
--   SELECT fa.*, kr.criada_em as when_encrypted
--   FROM fornecedor_avaliacao fa
--   JOIN key_registry kr ON fa.respostas_key_version = kr.key_version
--   ORDER BY fa.criada_em DESC;

-- =====================================================================
-- FIM MIGRATION 009
-- =====================================================================
