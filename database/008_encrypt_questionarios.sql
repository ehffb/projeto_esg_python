-- Criptografia em repouso para payload de questionarios
-- Fornecedor_Avaliacao
ALTER TABLE fornecedor_avaliacao
    ADD COLUMN IF NOT EXISTS respostas_nonce_bin VARBINARY(12) NULL,
    ADD COLUMN IF NOT EXISTS respostas_cifrado LONGBLOB NULL,
    ADD COLUMN IF NOT EXISTS respostas_hash_sha256 CHAR(64) NULL;

-- Fornecedor_Questionario_Progresso
ALTER TABLE fornecedor_questionario_progresso
    ADD COLUMN IF NOT EXISTS respostas_nonce_bin VARBINARY(12) NULL,
    ADD COLUMN IF NOT EXISTS respostas_cifrado LONGBLOB NULL,
    ADD COLUMN IF NOT EXISTS respostas_hash_sha256 CHAR(64) NULL;
