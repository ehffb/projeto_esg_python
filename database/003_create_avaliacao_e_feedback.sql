-- ============================================
-- MIGRATION 003: Avaliações e Feedback
-- ============================================

-- Tabela para armazenar avaliações ESG de fornecedores
CREATE TABLE IF NOT EXISTS Fornecedor_Avaliacao (
    id_avaliacao INT PRIMARY KEY AUTO_INCREMENT,
    id_fornecedor INT NOT NULL,
    score_esg DECIMAL(5, 2) NOT NULL DEFAULT 0,
    score_ambiental DECIMAL(5, 2) NOT NULL DEFAULT 0,
    score_social DECIMAL(5, 2) NOT NULL DEFAULT 0,
    score_governanca DECIMAL(5, 2) NOT NULL DEFAULT 0,
    rating CHAR(1) NOT NULL DEFAULT 'D',
    rating_nome VARCHAR(20) NOT NULL DEFAULT 'Crítico',
    
    -- Armazenar respostas em JSON para referência
    respostas_json JSON,
    
    -- Timestamps
    data_avaliacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Constraints
    FOREIGN KEY (id_fornecedor) REFERENCES Fornecedor(id_fornecedor) ON DELETE CASCADE,
    UNIQUE KEY unique_fornecedor (id_fornecedor)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- Tabela para feedback de gestores/colaboradores
-- ============================================

CREATE TABLE IF NOT EXISTS Feedback_Gestor (
    id_feedback INT PRIMARY KEY AUTO_INCREMENT,
    id_fornecedor INT NOT NULL,
    id_gestores INT NOT NULL,
    
    -- Feedback por pilar
    feedback_E TEXT,
    feedback_S TEXT,
    feedback_G TEXT,
    
    -- Análise geral
    feedback_geral TEXT,
    
    -- Recomendações
    recomendacoes TEXT,
    
    -- Status
    status ENUM('rascunho', 'enviado', 'lido') DEFAULT 'rascunho',
    
    -- Timestamps
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_envio TIMESTAMP NULL,
    data_leitura TIMESTAMP NULL,
    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Constraints
    FOREIGN KEY (id_fornecedor) REFERENCES Fornecedor(id_fornecedor) ON DELETE CASCADE,
    FOREIGN KEY (id_gestores) REFERENCES Usuario_Colaborador(id_colaborador) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- Índices para performance
-- ============================================

CREATE INDEX idx_avaliacao_fornecedor ON Fornecedor_Avaliacao(id_fornecedor);
CREATE INDEX idx_avaliacao_data ON Fornecedor_Avaliacao(data_avaliacao DESC);
CREATE INDEX idx_feedback_fornecedor ON Feedback_Gestor(id_fornecedor);
CREATE INDEX idx_feedback_gestor ON Feedback_Gestor(id_gestores);
CREATE INDEX idx_feedback_status ON Feedback_Gestor(status);

-- ============================================
-- Visualização para ranking
-- ============================================

CREATE VIEW vw_ranking_fornecedores AS
SELECT 
    ROW_NUMBER() OVER (ORDER BY fa.score_esg DESC, fa.data_avaliacao DESC) AS posicao,
    fa.id_fornecedor,
    f.nome_empresa,
    fa.score_esg,
    fa.score_ambiental,
    fa.score_social,
    fa.score_governanca,
    fa.rating,
    fa.rating_nome,
    fa.data_avaliacao,
    ROUND((ROW_NUMBER() OVER (ORDER BY fa.score_esg DESC, fa.data_avaliacao DESC) - 1) 
           * 100 / (COUNT(*) OVER ()), 2) AS percentil
FROM Fornecedor_Avaliacao fa
JOIN Fornecedor f ON fa.id_fornecedor = f.id_fornecedor
ORDER BY fa.score_esg DESC, fa.data_avaliacao DESC;

-- ============================================
-- Fim da Migration 003
-- ============================================
