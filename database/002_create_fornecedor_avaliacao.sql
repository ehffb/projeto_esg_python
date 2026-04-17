-- Database migration: Create Fornecedor_Avaliacao table
-- This table stores ESG scores after fornecedores complete the questionnaire

USE esg_platform;

-- Create the Fornecedor_Avaliacao table
CREATE TABLE IF NOT EXISTS Fornecedor_Avaliacao (
    id_avaliacao INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario_fornecedor INT NOT NULL,
    data_avaliacao DATETIME DEFAULT CURRENT_TIMESTAMP,
    score_final DECIMAL(5, 2) NOT NULL,
    rating VARCHAR(1) NOT NULL CHECK (rating IN ('A', 'B', 'C', 'D')),
    rating_nome VARCHAR(50) NOT NULL,
    rating_cor VARCHAR(20) NOT NULL,
    
    -- Scores por pilar
    score_ambiental DECIMAL(5, 2),
    score_social DECIMAL(5, 2),
    score_governanca DECIMAL(5, 2),
    
    -- Respostas em JSON para referência completa
    respostas_json JSON,
    
    -- Metadata
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    atualizado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Constraints
    FOREIGN KEY (id_usuario_fornecedor) REFERENCES Usuario_Fornecedor(id_usuario) ON DELETE CASCADE,
    INDEX idx_fornecedor (id_usuario_fornecedor),
    INDEX idx_data (data_avaliacao)
);

-- ============================================================
-- Para visualizar as avaliações de um fornecedor específico:
-- ============================================================
/*
SELECT 
    fa.id_avaliacao,
    uf.nome_razao,
    fa.data_avaliacao,
    fa.score_final,
    fa.rating,
    fa.rating_nome,
    fa.score_ambiental,
    fa.score_social,
    fa.score_governanca
FROM Fornecedor_Avaliacao fa
JOIN Usuario_Fornecedor uf ON fa.id_usuario_fornecedor = uf.id_usuario
ORDER BY fa.data_avaliacao DESC;
*/

-- ============================================================
-- Para obter a avaliação mais recente por fornecedor:
-- ============================================================
/*
SELECT 
    uf.nome_razao,
    fa.score_final,
    fa.rating,
    fa.data_avaliacao
FROM Fornecedor_Avaliacao fa
JOIN Usuario_Fornecedor uf ON fa.id_usuario_fornecedor = uf.id_usuario
WHERE fa.id_avaliacao IN (
    SELECT MAX(id_avaliacao)
    FROM Fornecedor_Avaliacao
    GROUP BY id_usuario_fornecedor
)
ORDER BY fa.score_final DESC;
*/
