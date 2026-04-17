import requests

from config import APP_CONFIG


def _base_url():
    return APP_CONFIG.get('api_base_url', 'http://127.0.0.1:8000').rstrip('/')


def api_disponivel(timeout=2):
    try:
        response = requests.get(f"{_base_url()}/health", timeout=timeout)
        return response.status_code == 200
    except Exception:
        return False


def autenticar_usuario_api(identificador, senha, tipo_esperado, timeout=30):
    response = requests.post(
        f"{_base_url()}/auth/login",
        json={
            'identificador': identificador,
            'senha': senha,
            'tipo_esperado': tipo_esperado,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def iniciar_recuperacao_senha_api(tipo, email, timeout=20):
    response = requests.post(
        f"{_base_url()}/auth/password-reset/start",
        json={"tipo": tipo, "email": email},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def validar_codigo_recuperacao_api(tipo, id_usuario, codigo, timeout=20):
    response = requests.post(
        f"{_base_url()}/auth/password-reset/validate",
        json={"tipo": tipo, "id_usuario": id_usuario, "codigo": codigo},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def redefinir_senha_recuperacao_api(tipo, id_usuario, codigo, nova_senha, timeout=20):
    response = requests.post(
        f"{_base_url()}/auth/password-reset/complete",
        json={
            "tipo": tipo,
            "id_usuario": id_usuario,
            "codigo": codigo,
            "nova_senha": nova_senha,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def resolver_usuario_oauth_api(tipo, email, timeout=20):
    response = requests.post(
        f"{_base_url()}/auth/oauth/resolve-user",
        json={"tipo": tipo, "email": email},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def submeter_avaliacao_api(payload, timeout=30):
    response = requests.post(
        f"{_base_url()}/questionarios/submeter",
        json=payload,
        timeout=timeout,
    )
    if response.status_code >= 400:
        try:
            detail = response.json().get('detail')
        except Exception:
            detail = response.text
        raise Exception(detail or f"Erro ao submeter questionário (HTTP {response.status_code})")
    return response.json()


def concluir_primeiro_acesso_api(payload, timeout=10):
    response = requests.post(
        f"{_base_url()}/auth/first-access",
        json=payload,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def criar_usuario_api(payload, timeout=15):
    response = requests.post(
        f"{_base_url()}/users",
        json=payload,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def listar_usuarios_api(timeout=15):
    response = requests.get(f"{_base_url()}/users", timeout=timeout)
    response.raise_for_status()
    return response.json()


def deletar_usuario_api(email, timeout=15):
    response = requests.delete(f"{_base_url()}/users", params={"email": email}, timeout=timeout)
    response.raise_for_status()
    return response.json()


def obter_metricas_api(timeout=20):
    response = requests.get(f"{_base_url()}/reports/metrics", timeout=timeout)
    response.raise_for_status()
    return response.json()


def obter_ranking_api(timeout=20):
    response = requests.get(f"{_base_url()}/reports/ranking", timeout=timeout)
    response.raise_for_status()
    return response.json()


def obter_perguntas_personalizadas_api(id_fornecedor, timeout=15):
    response = requests.get(f"{_base_url()}/questionarios/perguntas-personalizadas/{id_fornecedor}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def carregar_progresso_questionario_api(id_fornecedor, timeout=15):
    response = requests.get(f"{_base_url()}/questionarios/progresso/{id_fornecedor}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def salvar_progresso_questionario_api(payload, timeout=15):
    response = requests.post(f"{_base_url()}/questionarios/progresso", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def obter_status_envio_questionario_api(id_fornecedor, timeout=15):
    response = requests.get(f"{_base_url()}/questionarios/status-envio/{id_fornecedor}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_fornecedores_ativos_api(timeout=15):
    response = requests.get(f"{_base_url()}/questionarios/gestao/fornecedores", timeout=timeout)
    response.raise_for_status()
    return response.json()


def criar_pergunta_gestao_api(payload, timeout=15):
    response = requests.post(f"{_base_url()}/questionarios/gestao/perguntas", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def atualizar_pergunta_gestao_api(id_pergunta, payload, timeout=15):
    response = requests.put(f"{_base_url()}/questionarios/gestao/perguntas/{id_pergunta}", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_perguntas_gestao_api(timeout=15):
    response = requests.get(f"{_base_url()}/questionarios/gestao/perguntas", timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_fornecedores_da_pergunta_api(id_pergunta, timeout=15):
    response = requests.get(f"{_base_url()}/questionarios/gestao/perguntas/{id_pergunta}/fornecedores", timeout=timeout)
    response.raise_for_status()
    return response.json()


def deletar_pergunta_gestao_api(id_pergunta, timeout=15):
    response = requests.delete(f"{_base_url()}/questionarios/gestao/perguntas/{id_pergunta}", timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_feedback_fornecedor_api(id_fornecedor, protocolo=None, data_inicio=None, data_fim=None, timeout=20):
    params = {}
    if protocolo:
        params['protocolo'] = protocolo
    if data_inicio:
        params['data_inicio'] = data_inicio
    if data_fim:
        params['data_fim'] = data_fim
    response = requests.get(f"{_base_url()}/fornecedor/feedback/{id_fornecedor}", params=params, timeout=timeout)
    response.raise_for_status()
    return response.json()


def marcar_feedback_lido_api(id_feedback, timeout=15):
    response = requests.post(f"{_base_url()}/fornecedor/feedback/{id_feedback}/marcar-lido", timeout=timeout)
    response.raise_for_status()
    return response.json()


def criar_plano_acao_api(payload, timeout=20):
    response = requests.post(f"{_base_url()}/planos-acao", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_planos_acao_api(id_fornecedor=None, timeout=20):
    params = {}
    if id_fornecedor is not None:
        params['id_fornecedor'] = id_fornecedor
    response = requests.get(f"{_base_url()}/planos-acao", params=params, timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_avaliacoes_colaborador_api(id_gestor, timeout=25):
    response = requests.get(f"{_base_url()}/colaborador/avaliacoes", params={"id_gestor": id_gestor}, timeout=timeout)
    response.raise_for_status()
    return response.json()


def obter_feedback_colaborador_api(id_fornecedor, id_gestor, timeout=20):
    response = requests.get(
        f"{_base_url()}/colaborador/feedback/{id_fornecedor}/{id_gestor}",
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def salvar_feedback_colaborador_api(payload, timeout=25):
    response = requests.post(f"{_base_url()}/colaborador/feedback", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json()


def listar_feedback_historico_colaborador_api(id_gestor, protocolo=None, timeout=20):
    params = {"id_gestor": id_gestor}
    if protocolo:
        params["protocolo"] = protocolo
    response = requests.get(f"{_base_url()}/colaborador/feedback/historico", params=params, timeout=timeout)
    response.raise_for_status()
    return response.json()