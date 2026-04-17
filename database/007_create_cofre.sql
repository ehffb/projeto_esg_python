CREATE TABLE IF NOT EXISTS Cofre_Anexo_Fornecedor (
    id_anexo INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario_fornecedor INT NOT NULL,
    id_avaliacao INT NULL,
    codigo_resposta VARCHAR(10) NOT NULL,
    nome_arquivo VARCHAR(255) NOT NULL,
    mime_tipo VARCHAR(120) NOT NULL,
    hash_sha256 CHAR(64) NOT NULL,
    nonce_bin VARBINARY(12) NOT NULL,
    chave_cifrada LONGBLOB NOT NULL,
    conteudo_cifrado LONGBLOB NOT NULL,
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario_fornecedor) REFERENCES Usuario_Fornecedor(id_usuario),
    FOREIGN KEY (id_avaliacao) REFERENCES Fornecedor_Avaliacao(id_avaliacao) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;