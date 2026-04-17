# backend/esg_scoring.py
"""
Sistema de Cálculo de Score ESG
Utiliza técnica de Média Ponderada Normalizada (0-100)
"""

def calcular_score_esg(respostas_fornecedor, pesos_perguntas_override=None):
    """
    Calcula o score ESG baseado nas respostas do fornecedor
    
    Args:
        respostas_fornecedor (dict): Dicionário com:
            {
                "E-1": "Sim",
                "E-2": "Parcial",
                "S-1": "Não",
                ...
            }
    
    Returns:
        dict: {
            'score_final': float (0-100),
            'rating': str ('A', 'B', 'C', 'D'),
            'rating_nome': str ('Excelente', 'Bom', 'Atenção', 'Crítico'),
            'scores_pilares': {
                'E': float,
                'S': float,
                'G': float
            },
            'detalhes': dict com info detalhada
        }
    """
    
    # DEFINE DOS PESOS DAS PERGUNTAS COM BASE EM CRITICIDADE E IMPACTO
    # Criticidade maior recebe peso mais alto, como em uma matriz de impacto/probabilidade.
    pesos_perguntas_padrao = {
        # PILAR E (Ambiental) - 5 perguntas
        "E-1": {
            "peso": 5,  # Crítico / alto impacto
            "pergunta": "Utilizamos energias renováveis em nossas operações?"
        },
        "E-2": {
            "peso": 5,  # Crítico / alto impacto
            "pergunta": "Possuímos certificação ambiental (ISO 14001 ou equivalente)?"
        },
        "E-3": {
            "peso": 3,  # Médio impacto
            "pergunta": "Temos programa de redução de emissões de carbono?"
        },
        "E-4": {
            "peso": 3,  # Médio impacto
            "pergunta": "Implementamos gestão adequada de resíduos?"
        },
        "E-5": {
            "peso": 1,  # Baixo impacto
            "pergunta": "Possuímos comitê de sustentabilidade ambiental?"
        },
        
        # PILAR S (Social) - 5 perguntas
        "S-1": {
            "peso": 5,  # Crítico / alto impacto
            "pergunta": "Possuímos programa de segurança e saúde ocupacional?"
        },
        "S-2": {
            "peso": 3,  # Médio impacto
            "pergunta": "Oferecemos benefícios adequados aos colaboradores?"
        },
        "S-3": {
            "peso": 3,  # Médio impacto
            "pergunta": "Temos políticas contra discriminação e assédio?"
        },
        "S-4": {
            "peso": 3,  # Médio impacto
            "pergunta": "Investimos em treinamento e desenvolvimento profissional?"
        },
        "S-5": {
            "peso": 1,  # Baixo impacto
            "pergunta": "Participamos de programas de responsabilidade social?"
        },
        
        # PILAR G (Governança) - 5 perguntas
        "G-1": {
            "peso": 5,  # Crítico / alto impacto
            "pergunta": "Possuímos Conselho de Administração estruturado?"
        },
        "G-2": {
            "peso": 5,  # Crítico / alto impacto
            "pergunta": "Temos políticas de conformidade e compliance?"
        },
        "G-3": {
            "peso": 3,  # Médio impacto
            "pergunta": "Realizamos auditorias internas regularmente?"
        },
        "G-4": {
            "peso": 3,  # Médio impacto
            "pergunta": "Temos código de ética e conduta definido?"
        },
        "G-5": {
            "peso": 1,  # Baixo impacto
            "pergunta": "Possuímos comitê de governança corporativa?"
        },
    }
    
    pesos_perguntas = pesos_perguntas_override if isinstance(pesos_perguntas_override, dict) and pesos_perguntas_override else pesos_perguntas_padrao

    # MAPEAMENTO DE VALORES DE RESPOSTA
    # Valores mais conservadores para parcial / em processo, em linha com criticidade real.
    valores_respostas = {
        "Sim": 1.0,
        "Parcial": 0.4,
        "Em processo": 0.2,
        "Não": 0.0,
    }
    
    # VALIDAÇÃO
    if not respostas_fornecedor or not isinstance(respostas_fornecedor, dict):
        return {
            'score_final': 0,
            'rating': 'D',
            'rating_nome': 'Crítico',
            'scores_pilares': {'E': 0, 'S': 0, 'G': 0},
            'detalhes': {'erro': 'Sem respostas fornecidas'}
        }
    
    # CÁLCULO POR PILAR
    scores_pilares = {}
    pontuacoes_pilares = {'E': {'obtida': 0, 'maxima': 0}, 
                          'S': {'obtida': 0, 'maxima': 0}, 
                          'G': {'obtida': 0, 'maxima': 0}}
    
    # PROCESSA CADA RESPOSTA
    pontuacao_total_obtida = 0
    pontuacao_total_maxima = 0
    respostas_processadas = {}
    
    for id_pergunta, resposta in respostas_fornecedor.items():
        # Validar se pergunta existe
        if id_pergunta not in pesos_perguntas:
            continue
        
        peso = pesos_perguntas[id_pergunta]["peso"]
        pilar = id_pergunta.split("-")[0]  # E, S ou G
        valor_resposta = valores_respostas.get(resposta, 0)
        
        # Calcular pontuação
        pontuacao_pergunta = peso * valor_resposta
        
        # Acumular por pilar
        pontuacoes_pilares[pilar]['obtida'] += pontuacao_pergunta
        pontuacoes_pilares[pilar]['maxima'] += peso
        
        # Acumular total
        pontuacao_total_obtida += pontuacao_pergunta
        pontuacao_total_maxima += peso
        
        # Registrar detalhe
        respostas_processadas[id_pergunta] = {
            'pergunta': pesos_perguntas[id_pergunta]['pergunta'],
            'resposta': resposta,
            'peso': peso,
            'valor': valor_resposta,
            'pontuacao': pontuacao_pergunta,
            'pilar': pilar
        }
    
    # CALCULAR SCORE FINAL (fórmula: (obtida / maxima) * 100)
    if pontuacao_total_maxima == 0:
        score_final = 0
    else:
        score_final = round((pontuacao_total_obtida / pontuacao_total_maxima) * 100, 2)
    
    # CALCULAR SCORES POR PILAR
    for pilar in ['E', 'S', 'G']:
        if pontuacoes_pilares[pilar]['maxima'] == 0:
            scores_pilares[pilar] = 0
        else:
            scores_pilares[pilar] = round(
                (pontuacoes_pilares[pilar]['obtida'] / pontuacoes_pilares[pilar]['maxima']) * 100,
                2
            )
    
    # DETERMINAR RATING
    if score_final >= 90:
        rating = 'A'
        rating_nome = 'Excelente'
        rating_cor = 'green'
    elif score_final >= 70:
        rating = 'B'
        rating_nome = 'Bom'
        rating_cor = 'blue'
    elif score_final >= 50:
        rating = 'C'
        rating_nome = 'Atenção'
        rating_cor = 'orange'
    else:
        rating = 'D'
        rating_nome = 'Crítico'
        rating_cor = 'red'
    
    # RETORNAR RESULTADO COMPLETO
    return {
        'score_final': score_final,
        'rating': rating,
        'rating_nome': rating_nome,
        'rating_cor': rating_cor,
        'scores_pilares': scores_pilares,
        'pontuacao_obtida': round(pontuacao_total_obtida, 2),
        'pontuacao_maxima': pontuacao_total_maxima,
        'detalhes': respostas_processadas,
        'pesos_perguntas': pesos_perguntas
    }


# EXEMPLO DE USO
if __name__ == "__main__":
    # Exemplo de respostas
    respostas_exemplo = {
        "E-1": "Sim",
        "E-2": "Parcial",
        "E-3": "Sim",
        "E-4": "Não",
        "E-5": "Em processo",
        "S-1": "Sim",
        "S-2": "Sim",
        "S-3": "Parcial",
        "S-4": "Não",
        "S-5": "Sim",
        "G-1": "Sim",
        "G-2": "Sim",
        "G-3": "Parcial",
        "G-4": "Sim",
        "G-5": "Não"
    }
    
    resultado = calcular_score_esg(respostas_exemplo)
    
    print("=" * 60)
    print(f"Score Final: {resultado['score_final']}/100")
    print(f"Rating: {resultado['rating']} - {resultado['rating_nome']}")
    print("-" * 60)
    print(f"Scores por Pilar:")
    print(f"  E (Ambiental):   {resultado['scores_pilares']['E']}")
    print(f"  S (Social):      {resultado['scores_pilares']['S']}")
    print(f"  G (Governança):  {resultado['scores_pilares']['G']}")
    print("=" * 60)

