"""API separada para o backend da plataforma ESG."""

import base64
import hashlib
import json
import os
import random
import smtplib
import time
import unicodedata
from uuid import uuid4
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from services.backend.app.audit import registrar_log, obter_logs
from services.backend.app.db import get_db_connection, ultimo_erro_db
from services.backend.app.cofre_criptografia import armazenar_anexo_cofre, obter_anexo_cofre_por_id, descriptografar_anexo
from services.backend.app.email_provider import obter_provedor_smtp
from services.backend.app.enterprise_auth import authenticate_enterprise_user, enterprise_auth_enabled, auth_mode
from services.backend.app.identity_provisioning import provisionar_identidade_corporativa, revogar_identidade_corporativa
from services.backend.app.password_validator import validar_senha_forte
from services.backend.app.questionario_criptografia import criptografar_payload_json, descriptografar_payload_json, obter_versao_chave_atual
from services.backend.app.rbac import obter_permissoes_usuario
from services.backend.app.esg_scoring import calcular_score_esg
from services.backend.app.user_notifications import gerar_senha_temporaria, enviar_email_credenciais_iniciais, enviar_email_codigo_primeiro_acesso
from services.backend.app.security import verificar_senha, gerar_hash_senha, gerar_token_jwt, decodificar_token_jwt
from config import SMTP_CONFIG


app = FastAPI(title="ESG Backend API", version="1.0.0")

MFA_EXPIRACAO_MINUTOS = 5
MFA_MAX_TENTATIVAS = 5
MFA_SESSIONS = {}


def _env_bool(nome: str, padrao: bool = False) -> bool:
    valor = os.getenv(nome)
    if valor is None:
        return padrao
    return valor.strip().lower() in ('1', 'true', 'yes', 'sim', 'on')


AUTH_ROLLBACK_LEGACY = _env_bool('AUTH_ROLLBACK_LEGACY', False)
AUTH_REQUIRE_MFA_FOR_FORNECEDOR = _env_bool('AUTH_REQUIRE_MFA_FOR_FORNECEDOR', True)
AUTH_ENABLE_IP_RISK_GUARD = _env_bool('AUTH_ENABLE_IP_RISK_GUARD', True)
AUTH_LOCKOUT_MAX_ATTEMPTS = int(os.getenv('AUTH_LOCKOUT_MAX_ATTEMPTS', '5'))
AUTH_LOCKOUT_BLOQUEIO_MINUTOS = int(os.getenv('AUTH_LOCKOUT_BLOQUEIO_MINUTOS', '20'))
AUTH_IP_FAIL_WINDOW_SECONDS = int(os.getenv('AUTH_IP_FAIL_WINDOW_SECONDS', '300'))
AUTH_IP_MAX_FAILS = int(os.getenv('AUTH_IP_MAX_FAILS', '12'))
AUTH_IP_BLOCK_SECONDS = int(os.getenv('AUTH_IP_BLOCK_SECONDS', '300'))
AUTH_IP_FAILURES = {}

if AUTH_ROLLBACK_LEGACY:
    AUTH_REQUIRE_MFA_FOR_FORNECEDOR = False
    AUTH_ENABLE_IP_RISK_GUARD = False
    AUTH_LOCKOUT_MAX_ATTEMPTS = 3

# Configurar CORS para permitir requisições do React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _coluna_existe(cursor, tabela, coluna):
    cursor.execute(f"SHOW COLUMNS FROM {tabela} LIKE %s", (coluna,))
    return cursor.fetchone() is not None


def _indice_existe(cursor, tabela, indice):
    cursor.execute(f"SHOW INDEX FROM {tabela} WHERE Key_name = %s", (indice,))
    return cursor.fetchone() is not None


def _garantir_colunas_criptografia_questionario(cursor):
    """Garante que as colunas de criptografia existem, incluindo versionamento de chaves."""
    # fornecedor_avaliacao
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'respostas_nonce_bin') is False:
        cursor.execute("ALTER TABLE fornecedor_avaliacao ADD COLUMN respostas_nonce_bin VARBINARY(12) NULL")
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'respostas_cifrado') is False:
        cursor.execute("ALTER TABLE fornecedor_avaliacao ADD COLUMN respostas_cifrado LONGBLOB NULL")
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'respostas_hash_sha256') is False:
        cursor.execute("ALTER TABLE fornecedor_avaliacao ADD COLUMN respostas_hash_sha256 CHAR(64) NULL")
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'respostas_key_version') is False:
        cursor.execute("ALTER TABLE fornecedor_avaliacao ADD COLUMN respostas_key_version INT DEFAULT 1 NULL")

    # fornecedor_questionario_progresso
    if _coluna_existe(cursor, 'fornecedor_questionario_progresso', 'respostas_nonce_bin') is False:
        cursor.execute("ALTER TABLE fornecedor_questionario_progresso ADD COLUMN respostas_nonce_bin VARBINARY(12) NULL")
    if _coluna_existe(cursor, 'fornecedor_questionario_progresso', 'respostas_cifrado') is False:
        cursor.execute("ALTER TABLE fornecedor_questionario_progresso ADD COLUMN respostas_cifrado LONGBLOB NULL")
    if _coluna_existe(cursor, 'fornecedor_questionario_progresso', 'respostas_hash_sha256') is False:
        cursor.execute("ALTER TABLE fornecedor_questionario_progresso ADD COLUMN respostas_hash_sha256 CHAR(64) NULL")
    if _coluna_existe(cursor, 'fornecedor_questionario_progresso', 'respostas_key_version') is False:
        cursor.execute("ALTER TABLE fornecedor_questionario_progresso ADD COLUMN respostas_key_version INT DEFAULT 1 NULL")


def _garantir_colunas_fluxo_avaliacao(cursor):
    """Garante colunas para fluxo de avaliação do colaborador."""
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'avaliado_colaborador') is False:
        cursor.execute(
            "ALTER TABLE fornecedor_avaliacao ADD COLUMN avaliado_colaborador TINYINT(1) NOT NULL DEFAULT 1"
        )
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'data_feedback_colaborador') is False:
        cursor.execute(
            "ALTER TABLE fornecedor_avaliacao ADD COLUMN data_feedback_colaborador DATETIME NULL"
        )


PERGUNTAS_BASE_ESG = [
    {'codigo_resposta': 'E-1', 'ordem_exibicao': 1, 'texto': '1. Utilizamos energias renováveis em nossas operações?', 'pilar': 'Ambiental', 'peso': 'Crítico'},
    {'codigo_resposta': 'E-2', 'ordem_exibicao': 2, 'texto': '2. Possuímos certificação ambiental (ISO 14001 ou equivalente)?', 'pilar': 'Ambiental', 'peso': 'Crítico'},
    {'codigo_resposta': 'E-3', 'ordem_exibicao': 3, 'texto': '3. Temos programa de redução de emissões de carbono?', 'pilar': 'Ambiental', 'peso': 'Médio'},
    {'codigo_resposta': 'E-4', 'ordem_exibicao': 4, 'texto': '4. Implementamos gestão adequada de resíduos?', 'pilar': 'Ambiental', 'peso': 'Médio'},
    {'codigo_resposta': 'E-5', 'ordem_exibicao': 5, 'texto': '5. Possuímos comitê de sustentabilidade ambiental?', 'pilar': 'Ambiental', 'peso': 'Baixo'},
    {'codigo_resposta': 'S-1', 'ordem_exibicao': 6, 'texto': '6. Possuímos programa de segurança e saúde ocupacional?', 'pilar': 'Social', 'peso': 'Crítico'},
    {'codigo_resposta': 'S-2', 'ordem_exibicao': 7, 'texto': '7. Oferecemos benefícios adequados aos colaboradores?', 'pilar': 'Social', 'peso': 'Médio'},
    {'codigo_resposta': 'S-3', 'ordem_exibicao': 8, 'texto': '8. Temos políticas contra discriminação e assédio?', 'pilar': 'Social', 'peso': 'Médio'},
    {'codigo_resposta': 'S-4', 'ordem_exibicao': 9, 'texto': '9. Investimos em treinamento e desenvolvimento profissional?', 'pilar': 'Social', 'peso': 'Médio'},
    {'codigo_resposta': 'S-5', 'ordem_exibicao': 10, 'texto': '10. Participamos de programas de responsabilidade social?', 'pilar': 'Social', 'peso': 'Baixo'},
    {'codigo_resposta': 'G-1', 'ordem_exibicao': 11, 'texto': '11. Possuímos Conselho de Administração estruturado?', 'pilar': 'Governança', 'peso': 'Crítico'},
    {'codigo_resposta': 'G-2', 'ordem_exibicao': 12, 'texto': '12. Temos políticas de conformidade e compliance?', 'pilar': 'Governança', 'peso': 'Crítico'},
    {'codigo_resposta': 'G-3', 'ordem_exibicao': 13, 'texto': '13. Realizamos auditorias internas regularmente?', 'pilar': 'Governança', 'peso': 'Médio'},
    {'codigo_resposta': 'G-4', 'ordem_exibicao': 14, 'texto': '14. Temos código de ética e conduta definido?', 'pilar': 'Governança', 'peso': 'Médio'},
    {'codigo_resposta': 'G-5', 'ordem_exibicao': 15, 'texto': '15. Possuímos comitê de governança corporativa?', 'pilar': 'Governança', 'peso': 'Baixo'},
]


def _garantir_estrutura_perguntas_esg(cursor):
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS Pergunta (
            id_pergunta INT AUTO_INCREMENT PRIMARY KEY,
            codigo_resposta VARCHAR(20) NULL,
            ordem_exibicao INT NOT NULL DEFAULT 999,
            texto LONGTEXT NOT NULL,
            pilar ENUM('Ambiental', 'Social', 'Governança') NOT NULL,
            peso ENUM('Baixo', 'Médio', 'Alto', 'Crítico') NOT NULL,
            permite_texto TINYINT(1) NOT NULL DEFAULT 1,
            permite_anexo TINYINT(1) NOT NULL DEFAULT 1,
            criado_por INT NULL,
            data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_pergunta_codigo_resposta (codigo_resposta)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS Pergunta_Fornecedor (
            id INT AUTO_INCREMENT PRIMARY KEY,
            id_pergunta INT NOT NULL,
            id_fornecedor INT NOT NULL,
            enviado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uq_pergunta_fornecedor (id_pergunta, id_fornecedor),
            FOREIGN KEY (id_pergunta) REFERENCES Pergunta(id_pergunta) ON DELETE CASCADE,
            FOREIGN KEY (id_fornecedor) REFERENCES Usuario_Fornecedor(id_usuario) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS questionario_esg_meta (
            id INT PRIMARY KEY,
            base_seeded TINYINT(1) NOT NULL DEFAULT 0,
            atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    try:
        cursor.execute("ALTER TABLE Pergunta ADD COLUMN codigo_resposta VARCHAR(20) NULL")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE Pergunta ADD COLUMN ordem_exibicao INT NOT NULL DEFAULT 999")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE Pergunta ADD UNIQUE KEY uq_pergunta_codigo_resposta (codigo_resposta)")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE Pergunta_Fornecedor ADD UNIQUE KEY uq_pergunta_fornecedor (id_pergunta, id_fornecedor)")
    except Exception:
        pass
    cursor.execute("INSERT IGNORE INTO questionario_esg_meta (id, base_seeded) VALUES (1, 0)")


def _seed_perguntas_base_esg(cursor):
    cursor.execute("SELECT base_seeded FROM questionario_esg_meta WHERE id = 1")
    row = cursor.fetchone() or {}
    if int(row.get('base_seeded', 0) or 0) == 1:
        return

    for pergunta in PERGUNTAS_BASE_ESG:
        cursor.execute(
            """
            INSERT INTO Pergunta (codigo_resposta, ordem_exibicao, texto, pilar, peso, permite_texto, permite_anexo)
            VALUES (%s, %s, %s, %s, %s, 1, 1)
            ON DUPLICATE KEY UPDATE
                ordem_exibicao = VALUES(ordem_exibicao),
                texto = VALUES(texto),
                pilar = VALUES(pilar),
                peso = VALUES(peso)
            """,
            (
                pergunta['codigo_resposta'],
                pergunta['ordem_exibicao'],
                pergunta['texto'],
                pergunta['pilar'],
                pergunta['peso'],
            ),
        )

    cursor.execute("UPDATE questionario_esg_meta SET base_seeded = 1 WHERE id = 1")


def _garantir_perguntas_esg(cursor):
    _garantir_estrutura_perguntas_esg(cursor)
    _seed_perguntas_base_esg(cursor)


def _garantir_perguntas_base_para_fornecedor(cursor, id_fornecedor: int):
    _garantir_perguntas_esg(cursor)
    cursor.execute("SELECT id_pergunta FROM Pergunta_Fornecedor WHERE id_fornecedor = %s", (id_fornecedor,))
    associadas = {int(row['id_pergunta']) for row in (cursor.fetchall() or []) if row and row.get('id_pergunta') is not None}
    cursor.execute("SELECT id_pergunta FROM Pergunta WHERE codigo_resposta IS NOT NULL")
    ids_base = [int(row['id_pergunta']) for row in cursor.fetchall() or [] if row and row.get('id_pergunta') is not None and int(row.get('id_pergunta')) not in associadas]
    if ids_base:
        cursor.executemany(
            "INSERT IGNORE INTO Pergunta_Fornecedor (id_pergunta, id_fornecedor) VALUES (%s, %s)",
            [(id_pergunta, id_fornecedor) for id_pergunta in ids_base],
        )


def _carregar_mapa_pesos_perguntas(cursor):
    _garantir_perguntas_esg(cursor)
    cursor.execute(
        "SELECT codigo_resposta, texto, peso FROM Pergunta WHERE codigo_resposta REGEXP '^[ESG]-[0-9]+$' ORDER BY ordem_exibicao ASC"
    )
    mapa: dict[str, dict[str, object]] = {}
    peso_para_numero = {
        'Baixo': 1,
        'Médio': 3,
        'Medio': 3,
        'Alto': 5,
        'Crítico': 5,
        'Critico': 5,
    }
    for row in cursor.fetchall() or []:
        codigo = str(row.get('codigo_resposta') or '').strip()
        if not codigo:
            continue
        peso_texto = str(row.get('peso') or 'Baixo')
        mapa[codigo] = {
            'peso': int(peso_para_numero.get(peso_texto, 1)),
            'pergunta': str(row.get('texto') or f'Pergunta {codigo}'),
        }
    return mapa
    if _coluna_existe(cursor, 'fornecedor_avaliacao', 'envio_protocolo') is False:
        cursor.execute(
            "ALTER TABLE fornecedor_avaliacao ADD COLUMN envio_protocolo VARCHAR(40) NULL"
        )


def _garantir_colunas_feedback_protocolo(cursor):
    if _coluna_existe(cursor, 'feedback_gestor', 'avaliacao_respostas_json') is False:
        cursor.execute("ALTER TABLE feedback_gestor ADD COLUMN avaliacao_respostas_json LONGTEXT NULL")
    if _coluna_existe(cursor, 'feedback_gestor', 'protocolo') is False:
        cursor.execute("ALTER TABLE feedback_gestor ADD COLUMN protocolo VARCHAR(40) NULL")
    if _coluna_existe(cursor, 'feedback_gestor', 'id_avaliacao') is False:
        cursor.execute("ALTER TABLE feedback_gestor ADD COLUMN id_avaliacao INT NULL")
    if _indice_existe(cursor, 'feedback_gestor', 'idx_feedback_protocolo') is False:
        cursor.execute("CREATE INDEX idx_feedback_protocolo ON feedback_gestor(protocolo)")


def _garantir_colunas_usuario_fornecedor(cursor):
    if _coluna_existe(cursor, 'Usuario_Fornecedor', 'contato_nome') is False:
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN contato_nome VARCHAR(255) NULL")
    if _coluna_existe(cursor, 'Usuario_Fornecedor', 'contato_cargo') is False:
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN contato_cargo VARCHAR(150) NULL")
    if _coluna_existe(cursor, 'Usuario_Fornecedor', 'num_colaboradores') is False:
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN num_colaboradores VARCHAR(100) NULL")
    if _coluna_existe(cursor, 'Usuario_Fornecedor', 'faturamento_anual') is False:
        cursor.execute("ALTER TABLE Usuario_Fornecedor ADD COLUMN faturamento_anual VARCHAR(100) NULL")


def _garantir_colunas_identidade_corporativa(cursor):
    tabelas = ['Usuario_Colaborador', 'Usuario_Fornecedor']
    for tabela in tabelas:
        if _coluna_existe(cursor, tabela, 'ldap_dn') is False:
            cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN ldap_dn VARCHAR(255) NULL")
        if _coluna_existe(cursor, tabela, 'kerberos_principal') is False:
            cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN kerberos_principal VARCHAR(255) NULL")
        if _coluna_existe(cursor, tabela, 'provisionado_corporativo') is False:
            cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN provisionado_corporativo TINYINT(1) NOT NULL DEFAULT 0")
        if _coluna_existe(cursor, tabela, 'provisionado_em') is False:
            cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN provisionado_em DATETIME NULL")
        if _coluna_existe(cursor, tabela, 'provisionamento_erro') is False:
            cursor.execute(f"ALTER TABLE {tabela} ADD COLUMN provisionamento_erro TEXT NULL")


def _gerar_protocolo_feedback():
    return f"ESG-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:6].upper()}"


def _gerar_protocolo_envio_questionario():
    return f"ESGQ-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:6].upper()}"


def _gerar_protocolo_plano_acao():
    return f"ESGP-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:6].upper()}"


def _garantir_colunas_plano_acao(cursor):
    if _coluna_existe(cursor, 'plano_acao', 'protocolo') is False:
        cursor.execute("ALTER TABLE plano_acao ADD COLUMN protocolo VARCHAR(40) NULL")
    if _coluna_existe(cursor, 'plano_acao', 'resposta_fornecedor') is False:
        cursor.execute("ALTER TABLE plano_acao ADD COLUMN resposta_fornecedor TEXT NULL")
    if _coluna_existe(cursor, 'plano_acao', 'data_resposta_fornecedor') is False:
        cursor.execute("ALTER TABLE plano_acao ADD COLUMN data_resposta_fornecedor DATETIME NULL")
    if _coluna_existe(cursor, 'plano_acao', 'atualizado_em') is False:
        cursor.execute("ALTER TABLE plano_acao ADD COLUMN atualizado_em DATETIME NULL")
    if _coluna_existe(cursor, 'plano_acao', 'deleted_at') is False:
        cursor.execute("ALTER TABLE plano_acao ADD COLUMN deleted_at DATETIME NULL")
    if _coluna_existe(cursor, 'plano_acao', 'deleted_by') is False:
        cursor.execute("ALTER TABLE plano_acao ADD COLUMN deleted_by INT NULL")
    if _indice_existe(cursor, 'plano_acao', 'idx_plano_acao_protocolo') is False:
        cursor.execute("CREATE INDEX idx_plano_acao_protocolo ON plano_acao(protocolo)")

    try:
        cursor.execute("ALTER TABLE plano_acao MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'ativo'")
    except Exception:
        pass

    cursor.execute(
        "UPDATE plano_acao SET status='ativo' WHERE status IS NULL OR status='' OR status IN ('enviado','visualizado','pendente')"
    )
    cursor.execute(
        "UPDATE plano_acao SET status='respondido' WHERE (resposta_fornecedor IS NOT NULL AND TRIM(resposta_fornecedor) <> '') AND status = 'ativo'"
    )
    cursor.execute(
        "UPDATE plano_acao SET protocolo=%s WHERE protocolo IS NULL OR protocolo=''",
        (_gerar_protocolo_plano_acao(),),
    )


def _atualizar_status_planos_vencidos(cursor):
    """Marca como nao_respondido planos que venceram sem devolutiva do fornecedor."""
    cursor.execute(
        """
        UPDATE plano_acao
        SET status='nao_respondido', atualizado_em=NOW()
        WHERE status='ativo'
          AND data_prazo IS NOT NULL
          AND data_prazo < CURDATE()
          AND (resposta_fornecedor IS NULL OR TRIM(resposta_fornecedor)='')
        """
    )


def _autorizar_recurso(authorization: str | None, permissao_necessaria: str):
    if not authorization:
        raise HTTPException(status_code=401, detail="Token de autenticação ausente")

    token = authorization.strip()
    if token.lower().startswith('bearer '):
        token = token[7:].strip()

    if not token:
        raise HTTPException(status_code=401, detail="Token de autenticação ausente")

    try:
        payload = decodificar_token_jwt(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    tipo = (payload.get('tipo') or '').strip()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=403, detail="Perfil não autorizado")

    id_usuario = payload.get('id_usuario')
    if not id_usuario:
        raise HTTPException(status_code=401, detail="Token sem identidade válida")

    contexto = 'colaborador' if tipo == 'admin' else 'fornecedor'
    permissoes = obter_permissoes_usuario(int(id_usuario), contexto)
    if permissao_necessaria not in permissoes:
        raise HTTPException(status_code=403, detail="Permissão insuficiente para executar esta operação")

    return payload


def _row_get(row, key, index=0):
    if row is None:
        return None
    if isinstance(row, dict):
        return row.get(key)
    try:
        return row[index]
    except Exception:
        return None


def _agora_epoch() -> int:
    return int(time.time())


def _obter_ip_cliente(request: Request) -> str:
    forwarded_for = (request.headers.get('x-forwarded-for') or '').strip()
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return 'unknown'


def _status_bloqueio_ip(ip: str):
    if not AUTH_ENABLE_IP_RISK_GUARD:
        return False, 0

    agora = _agora_epoch()
    estado = AUTH_IP_FAILURES.get(ip)
    if not estado:
        return False, 0

    bloqueado_ate = int(estado.get('blocked_until') or 0)
    if bloqueado_ate > agora:
        return True, bloqueado_ate - agora

    if estado.get('fails'):
        estado['fails'] = [ts for ts in estado['fails'] if ts >= agora - AUTH_IP_FAIL_WINDOW_SECONDS]

    if not estado.get('fails'):
        AUTH_IP_FAILURES.pop(ip, None)

    return False, 0


def _registrar_falha_ip(ip: str):
    if not AUTH_ENABLE_IP_RISK_GUARD:
        return

    agora = _agora_epoch()
    estado = AUTH_IP_FAILURES.get(ip)
    if not estado:
        estado = {'fails': [], 'blocked_until': 0}
        AUTH_IP_FAILURES[ip] = estado

    estado['fails'] = [ts for ts in estado['fails'] if ts >= agora - AUTH_IP_FAIL_WINDOW_SECONDS]
    estado['fails'].append(agora)

    if len(estado['fails']) >= AUTH_IP_MAX_FAILS:
        estado['blocked_until'] = agora + AUTH_IP_BLOCK_SECONDS


def _limpar_falhas_ip(ip: str):
    if not AUTH_ENABLE_IP_RISK_GUARD:
        return
    AUTH_IP_FAILURES.pop(ip, None)


def _iniciar_sessao_mfa(id_usuario: int, tipo: str, email: str, usuario: dict | None = None):
    codigo = str(random.randint(100000, 999999))
    mfa_session_id = uuid4().hex
    expires_at = datetime.now() + timedelta(minutes=MFA_EXPIRACAO_MINUTOS)
    MFA_SESSIONS[mfa_session_id] = {
        "id_usuario": id_usuario,
        "tipo": tipo,
        "email": email,
        "codigo": codigo,
        "tentativas": 0,
        "expires_at": expires_at,
        "usuario": usuario or {},
        "issue_token_after_mfa": bool(usuario),
    }

    enviado, erro_envio = _enviar_email_mfa(email, codigo)
    if not enviado:
        MFA_SESSIONS.pop(mfa_session_id, None)
        raise HTTPException(status_code=500, detail=f"Nao foi possivel enviar o codigo MFA: {erro_envio}")

    return mfa_session_id, expires_at


def _enviar_email_mfa(email_destino: str, codigo_mfa: str):
    valores_invalidos = {
        '',
        'seu_email@gmail.com',
        'sua_senha_de_app_do_gmail',
        'sua_senha_app',
    }
    smtp_username = SMTP_CONFIG.get('username')
    smtp_password = SMTP_CONFIG.get('password')
    if (smtp_username or '').strip() in valores_invalidos or (smtp_password or '').strip() in valores_invalidos:
        return False, 'SMTP não configurado. Verifique SMTP_USERNAME e SMTP_PASSWORD no arquivo .env.'

    config_provedor = obter_provedor_smtp(smtp_username)
    if not config_provedor:
        return False, 'Não foi possível identificar o provedor SMTP para a conta configurada.'

    msg = MIMEMultipart()
    msg['From'] = smtp_username
    msg['To'] = email_destino
    msg['Subject'] = "Codigo MFA - Portal ESG"
    msg.attach(MIMEText(
        (
            "<html><body>"
            "<h2>Autenticacao Multifator</h2>"
            f"<p>Seu codigo de verificacao: <strong>{codigo_mfa}</strong></p>"
            f"<p>Validade: {MFA_EXPIRACAO_MINUTOS} minutos.</p>"
            "</body></html>"
        ),
        'html'
    ))

    try:
        with smtplib.SMTP(config_provedor['server'], config_provedor['port'], timeout=15) as server:
            if config_provedor.get('tls', True):
                server.starttls()
            server.login(smtp_username, smtp_password)
            server.sendmail(smtp_username, email_destino, msg.as_string())
        return True, ''
    except smtplib.SMTPAuthenticationError:
        return False, 'Falha de autenticação SMTP. Confirme credenciais e senha de app.'
    except smtplib.SMTPTimeoutError:
        return False, 'Timeout ao conectar no SMTP. Verifique rede/firewall e tente novamente.'
    except smtplib.SMTPException as exc:
        return False, f'Erro SMTP ao enviar e-mail: {str(exc)}'
    except Exception as exc:
        return False, f'Erro inesperado ao enviar e-mail: {str(exc)}'


def _enviar_email_recuperacao(email_destino: str, codigo_recuperacao: str):
    valores_invalidos = {
        '',
        'seu_email@gmail.com',
        'sua_senha_de_app_do_gmail',
        'sua_senha_app',
    }
    smtp_username = SMTP_CONFIG.get('username')
    smtp_password = SMTP_CONFIG.get('password')
    if (smtp_username or '').strip() in valores_invalidos or (smtp_password or '').strip() in valores_invalidos:
        return False, 'SMTP não configurado. Verifique SMTP_USERNAME e SMTP_PASSWORD no arquivo .env.'

    config_provedor = obter_provedor_smtp(smtp_username)
    if not config_provedor:
        return False, 'Não foi possível identificar o provedor SMTP para a conta configurada.'

    msg = MIMEMultipart()
    msg['From'] = smtp_username
    msg['To'] = email_destino
    msg['Subject'] = 'Recuperação de senha - Portal ESG'
    msg.attach(MIMEText(
        (
            '<html><body>'
            '<h2>Recuperação de senha</h2>'
            f'<p>Seu código para redefinir senha: <strong>{codigo_recuperacao}</strong></p>'
            '<p>Este código expira em 30 minutos.</p>'
            '</body></html>'
        ),
        'html'
    ))

    try:
        with smtplib.SMTP(config_provedor['server'], config_provedor['port'], timeout=15) as server:
            if config_provedor.get('tls', True):
                server.starttls()
            server.login(smtp_username, smtp_password)
            server.sendmail(smtp_username, email_destino, msg.as_string())
        return True, ''
    except smtplib.SMTPAuthenticationError:
        return False, 'Falha de autenticação SMTP. Confirme credenciais e senha de app.'
    except smtplib.SMTPTimeoutError:
        return False, 'Timeout ao conectar no SMTP. Verifique rede/firewall e tente novamente.'
    except smtplib.SMTPException as exc:
        return False, f'Erro SMTP ao enviar e-mail: {str(exc)}'
    except Exception as exc:
        return False, f'Erro inesperado ao enviar e-mail: {str(exc)}'


def _obter_status_ciclo_questionario(cursor, id_fornecedor: int):
    cursor.execute(
        "SELECT data_avaliacao, envio_protocolo FROM fornecedor_avaliacao WHERE id_usuario_fornecedor = %s ORDER BY data_avaliacao DESC LIMIT 1",
        (id_fornecedor,),
    )
    ultima_avaliacao = cursor.fetchone()
    data_ultima_avaliacao = _row_get(ultima_avaliacao, 'data_avaliacao', 0)
    protocolo_ultimo_envio = _row_get(ultima_avaliacao, 'envio_protocolo', 1)

    if not data_ultima_avaliacao:
        return {
            "tem_avaliacao": False,
            "bloqueado": False,
            "data_ultima_avaliacao": None,
            "data_ultimo_feedback": None,
            "protocolo_ultimo_envio": None,
            "mensagem": "Nenhum questionário enviado anteriormente.",
        }

    cursor.execute(
        """
        SELECT COUNT(*) AS qtd, MAX(data_envio) AS ultimo_feedback_em
        FROM feedback_gestor
        WHERE id_fornecedor = %s
          AND status IN ('enviado', 'lido')
          AND data_envio IS NOT NULL
          AND data_envio >= %s
        """,
        (id_fornecedor, data_ultima_avaliacao),
    )
    row_feedback = cursor.fetchone()
    qtd_feedback = int(_row_get(row_feedback, 'qtd', 0) or 0)
    data_ultimo_feedback = _row_get(row_feedback, 'ultimo_feedback_em', 1)
    bloqueado = qtd_feedback == 0

    return {
        "tem_avaliacao": True,
        "bloqueado": bloqueado,
        "data_ultima_avaliacao": data_ultima_avaliacao,
        "data_ultimo_feedback": data_ultimo_feedback,
        "protocolo_ultimo_envio": protocolo_ultimo_envio,
        "mensagem": (
            "Seu último questionário está em análise técnica. Por diretriz de governança ESG, um novo envio será liberado após a formalização do feedback do colaborador responsável."
            if bloqueado
            else "Feedback formalizado. O próximo ciclo de resposta já está liberado para preenchimento e envio."
        ),
    }


def _montar_respostas_para_score(detalhes: dict, avaliacao_respostas: dict):
    """Monta respostas validadas pelo colaborador para cálculo final de score."""
    respostas_para_score = {}
    faltantes = []

    for codigo, info in (detalhes or {}).items():
        if not isinstance(info, dict) or not codigo or '-' not in codigo:
            continue
        if codigo.startswith('C-'):
            continue

        resposta_original = str(info.get('resposta') or '').strip()
        resposta_normalizada = unicodedata.normalize('NFD', resposta_original.lower())
        resposta_normalizada = ''.join(ch for ch in resposta_normalizada if unicodedata.category(ch) != 'Mn')

        if resposta_normalizada in ('', 'nao', 'nao respondida', 'selecione'):
            respostas_para_score[codigo] = 'Não'
            continue

        validacao = (avaliacao_respostas or {}).get(codigo)
        if validacao not in ('Aceito', 'Negado'):
            faltantes.append(codigo)
            continue

        respostas_para_score[codigo] = resposta_original if validacao == 'Aceito' else 'Não'

    return respostas_para_score, faltantes


class LoginPayload(BaseModel):
    identificador: str
    senha: str
    tipo_esperado: str


class AnexoItem(BaseModel):
    codigo_resposta: str
    nome_arquivo: str
    mime_tipo: str | None = None
    conteudo_base64: str


class QuestionarioPayload(BaseModel):
    id_fornecedor: int
    resultado: dict
    respostas: dict
    respostas_questao: dict
    respostas_personalizadas: dict
    anexos: list[AnexoItem] = []


class FirstAccessPayload(BaseModel):
    id_usuario: int
    tipo: str
    nova_senha: str
    confirmar_senha: str


class FirstAccessStartPayload(BaseModel):
    tipo: str
    email: str


class FirstAccessValidatePayload(BaseModel):
    tipo: str
    id_usuario: int
    codigo: str


class FirstAccessCompletePayload(BaseModel):
    tipo: str
    id_usuario: int
    codigo: str
    nova_senha: str
    confirmar_senha: str


class PasswordResetStartPayload(BaseModel):
    tipo: str
    email: str


class PasswordResetValidatePayload(BaseModel):
    tipo: str
    id_usuario: int
    codigo: str


class PasswordResetCompletePayload(BaseModel):
    tipo: str
    id_usuario: int
    codigo: str
    nova_senha: str


class OAuthResolvePayload(BaseModel):
    tipo: str
    email: str


class MFAStartPayload(BaseModel):
    id_usuario: int
    tipo: str
    email: str


class MFAVerifyPayload(BaseModel):
    mfa_session_id: str
    codigo: str


class AuditLogPayload(BaseModel):
    action: str
    user_id: int | None = None
    details: str | None = None


class UsuarioCreatePayload(BaseModel):
    tipo: str
    nome: str
    email: str
    documento: str
    papel: str | None = None
    setor: str | None = None
    nome_contato: str | None = None
    cargo: str | None = None
    num_colaboradores: str | None = None
    faturamento_anual: str | None = None


class UsuarioDeletePayload(BaseModel):
    email: str


class QuestionarioProgressoPayload(BaseModel):
    id_fornecedor: int
    respostas_atuais: dict
    enviado_final: bool = False


class PerguntaPayload(BaseModel):
    texto: str
    pilar: str
    peso: str
    destinatarios: list[int]
    id_usuario: int | None = None
    permite_texto: bool = True
    permite_anexo: bool = True


class PerguntaUpdatePayload(BaseModel):
    texto: str
    pilar: str
    peso: str
    destinatarios: list[int] = []
    id_usuario: int | None = None
    permite_texto: bool = True
    permite_anexo: bool = True


class PlanoAcaoPayload(BaseModel):
    fornecedor_email: str
    pilar_esg: str
    prioridade: str
    data_prazo: str
    descricao: str
    acoes_recomendadas: str
    id_colaborador_criador: int | None = None


class PlanoAcaoStatusPayload(BaseModel):
    status: str
    id_colaborador: int | None = None


class PlanoAcaoRespostaFornecedorPayload(BaseModel):
    resposta_fornecedor: str
    id_fornecedor: int | None = None


class FeedbackColaboradorPayload(BaseModel):
    id_fornecedor: int
    id_gestor: int
    feedback_e: str | None = None
    feedback_s: str | None = None
    feedback_g: str | None = None
    feedback_geral: str | None = None
    recomendacoes: str | None = None
    avaliacao_respostas: dict | None = None
    status: str


class AnexoPayload(BaseModel):
    id_usuario_fornecedor: int
    id_avaliacao: int | None = None
    codigo_resposta: str
    nome_arquivo: str
    mime_tipo: str | None = None
    conteudo_base64: str


@app.get("/health")
def healthcheck():
    return {"status": "ok"}


@app.post("/auth/login")
def autenticar_login(payload: LoginPayload, request: Request):
    identificador = (payload.identificador or '').strip()
    senha = (payload.senha or '').strip()
    tipo_esperado = payload.tipo_esperado

    if not identificador or not senha:
        raise HTTPException(status_code=400, detail="identificador e senha são obrigatórios")

    ip_cliente = _obter_ip_cliente(request)
    ip_bloqueado, retry_after = _status_bloqueio_ip(ip_cliente)
    if ip_bloqueado:
        return {
            "autenticado": False,
            "bloqueado": True,
            "motivo": "Muitas tentativas recentes detectadas. Aguarde e tente novamente.",
            "retry_after_seconds": retry_after,
        }

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor(dictionary=True)
    try:
        if tipo_esperado == 'admin':
            tabela = 'Usuario_Colaborador'
            join_condition = "JOIN Papel p ON uc.id_papel = p.id_papel"
            select_fields = "uc.id_usuario, uc.nome_razao, uc.email, uc.senha_hash, uc.status, uc.tentativas_falhas, uc.data_bloqueio, uc.force_password_change, p.nome_papel"
            from_clause = f"FROM {tabela} uc {join_condition}"
        else:
            tabela = 'Usuario_Fornecedor'
            select_fields = "uf.id_usuario, uf.nome_razao, uf.email, uf.senha_hash, uf.status, uf.tentativas_falhas, uf.data_bloqueio, uf.force_password_change, 'Fornecedor' as nome_papel"
            from_clause = f"FROM {tabela} uf"

        cursor.execute(
            f"SELECT {select_fields} {from_clause} WHERE LOWER(email) = LOWER(%s)",
            (identificador,),
        )
        usuario = cursor.fetchone()
        if not usuario:
            _registrar_falha_ip(ip_cliente)
            return {"autenticado": False, "motivo": "Credenciais inválidas"}

        status_usuario = str(usuario.get('status') or 'Ativo')
        tentativas_falhas = int(usuario.get('tentativas_falhas') or 0)
        senha_hash = str(usuario.get('senha_hash') or '').strip()

        if status_usuario == 'Bloqueado':
            bloqueio = usuario.get('data_bloqueio')
            if bloqueio and datetime.now() < bloqueio + timedelta(minutes=AUTH_LOCKOUT_BLOQUEIO_MINUTOS):
                return {"autenticado": False, "bloqueado": True, "motivo": "Conta bloqueada temporariamente"}

        usar_auth_corporativa = enterprise_auth_enabled() and tipo_esperado == 'admin'
        autenticado = False
        motivo_auth = ''

        if usar_auth_corporativa:
            autenticado, motivo_auth = authenticate_enterprise_user(identificador, senha)
        else:
            if not senha_hash:
                _registrar_falha_ip(ip_cliente)
                return {"autenticado": False, "motivo": "Credenciais inválidas"}
            try:
                autenticado = verificar_senha(senha, senha_hash)
            except Exception:
                _registrar_falha_ip(ip_cliente)
                return {"autenticado": False, "motivo": "Credenciais inválidas"}

        if not autenticado:
            tentativas = tentativas_falhas + 1
            _registrar_falha_ip(ip_cliente)
            update_query = f"UPDATE {tabela} SET tentativas_falhas=%s WHERE id_usuario=%s"
            cursor.execute(update_query, (tentativas, usuario['id_usuario']))
            if tentativas >= AUTH_LOCKOUT_MAX_ATTEMPTS:
                cursor.execute(f"UPDATE {tabela} SET status='Bloqueado', data_bloqueio=%s WHERE id_usuario=%s", (datetime.now(), usuario['id_usuario']))
            conn.commit()
            return {"autenticado": False, "motivo": motivo_auth or "Senha incorreta", "tentativas": tentativas}

        cursor.execute(f"UPDATE {tabela} SET tentativas_falhas=0, data_bloqueio=NULL, status='Ativo' WHERE id_usuario=%s", (usuario['id_usuario'],))
        conn.commit()
        _limpar_falhas_ip(ip_cliente)

        papel_real = usuario['nome_papel']
        # Para colaborador, o usuário já foi validado pela tabela Usuario_Colaborador.
        # Mantemos a restrição explícita apenas para o perfil fornecedor.
        if tipo_esperado == 'fornecedor' and papel_real != 'Fornecedor':
            return {"autenticado": False, "motivo": "Acesso negado"}

        try:
            registrar_log(usuario['id_usuario'], 'LOGIN_API_SUCESSO', papel_real)
        except Exception:
            pass

        usuario_login = {
            "id": usuario['id_usuario'],
            "nome": usuario['nome_razao'],
            "email": usuario['email'],
            "papel": papel_real,
            "tipo": tipo_esperado,
            "force_password_change": bool(usuario.get('force_password_change', 0)),
            "permissoes": obter_permissoes_usuario(usuario['id_usuario'], 'colaborador' if tipo_esperado == 'admin' else 'fornecedor'),
        }

        if tipo_esperado == 'fornecedor' and AUTH_REQUIRE_MFA_FOR_FORNECEDOR:
            mfa_session_id, expires_at = _iniciar_sessao_mfa(
                id_usuario=usuario['id_usuario'],
                tipo=tipo_esperado,
                email=usuario['email'],
                usuario=usuario_login,
            )
            return {
                "autenticado": True,
                "mfa_required": True,
                "mfa_session_id": mfa_session_id,
                "mfa_expires_at": expires_at.isoformat(),
                "usuario": usuario_login,
            }

        # Gerar token JWT
        token = gerar_token_jwt(
            id_usuario=usuario['id_usuario'],
            email=usuario['email'],
            tipo=tipo_esperado
        )

        return {
            "autenticado": True,
            "token": token,
            "usuario": usuario_login,
        }
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/mfa/start")
def iniciar_mfa(payload: MFAStartPayload):
    if payload.tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")

    mfa_session_id, expires_at = _iniciar_sessao_mfa(
        id_usuario=payload.id_usuario,
        tipo=payload.tipo,
        email=payload.email,
    )

    return {"ok": True, "mfa_session_id": mfa_session_id, "expires_at": expires_at.isoformat()}


@app.post("/auth/mfa/verify")
def validar_mfa(payload: MFAVerifyPayload):
    sessao = MFA_SESSIONS.get(payload.mfa_session_id)
    if not sessao:
        return {"ok": False, "motivo": "sessao_invalida"}

    if datetime.now() > sessao['expires_at']:
        MFA_SESSIONS.pop(payload.mfa_session_id, None)
        return {"ok": False, "motivo": "codigo_expirado"}

    sessao['tentativas'] += 1
    if sessao['tentativas'] > MFA_MAX_TENTATIVAS:
        MFA_SESSIONS.pop(payload.mfa_session_id, None)
        return {"ok": False, "motivo": "limite_tentativas"}

    if (payload.codigo or '').strip() != sessao['codigo']:
        return {"ok": False, "motivo": "codigo_invalido"}

    MFA_SESSIONS.pop(payload.mfa_session_id, None)

    if sessao.get('issue_token_after_mfa'):
        usuario = sessao.get('usuario') or {}
        token = gerar_token_jwt(
            id_usuario=sessao['id_usuario'],
            email=sessao.get('email') or usuario.get('email') or '',
            tipo=sessao['tipo'],
        )
        return {
            "ok": True,
            "token": token,
            "usuario": usuario,
            "tipo": sessao['tipo'],
        }

    return {"ok": True}


@app.post("/audit/log")
def registrar_log_frontend(payload: AuditLogPayload):
    try:
        registrar_log(
            payload.user_id or 0,
            payload.action,
            'frontend-react',
            payload.details or ''
        )
    except Exception as exc:
        # Auditoria é best-effort: não deve derrubar fluxos críticos como login/MFA.
        return {"ok": False, "warning": f"Falha ao registrar auditoria: {str(exc)}"}

    return {"ok": True}


@app.get("/audit/logs")
def listar_logs_auditoria(limit: int = 200, authorization: str | None = Header(default=None)):
    _autorizar_recurso(authorization, 'ver_logs')
    logs = obter_logs(limit=limit)
    return {"logs": logs, "total": len(logs)}


@app.post("/auth/first-access")
def concluir_primeiro_acesso(payload: FirstAccessPayload):
    if payload.nova_senha != payload.confirmar_senha:
        raise HTTPException(status_code=400, detail="As senhas não correspondem")

    senha_valida, erros = validar_senha_forte(payload.nova_senha)
    if not senha_valida:
        raise HTTPException(status_code=400, detail="; ".join(erros))

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    tabela = 'Usuario_Colaborador' if payload.tipo == 'admin' else 'Usuario_Fornecedor'
    cursor = conn.cursor(dictionary=True)
    try:
        senha_hash = gerar_hash_senha(payload.nova_senha)
        cursor.execute(
            f"""
            UPDATE {tabela}
            SET senha_hash=%s, force_password_change=0,
                tentativas_falhas=0, status='Ativo', data_bloqueio=NULL
            WHERE id_usuario=%s
            """,
            (senha_hash, payload.id_usuario),
        )
        conn.commit()
        return {"ok": True}
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/first-access/start")
def iniciar_primeiro_acesso(payload: FirstAccessStartPayload):
    tipo = (payload.tipo or '').strip()
    email = (payload.email or '').strip().lower()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    if not email:
        raise HTTPException(status_code=400, detail="E-mail obrigatório")

    tabela = 'Usuario_Colaborador' if tipo == 'admin' else 'Usuario_Fornecedor'
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT id_usuario, nome_razao, email, force_password_change FROM {tabela} WHERE LOWER(email)=LOWER(%s) LIMIT 1",
            (email,),
        )
        usuario = cursor.fetchone()
        if not usuario:
            raise HTTPException(status_code=404, detail="E-mail não cadastrado")

        if not bool(usuario.get('force_password_change', 0)):
            raise HTTPException(status_code=400, detail="Este usuário já concluiu o primeiro acesso")

        codigo = str(random.randint(100000, 999999))
        cursor.execute(
            f"UPDATE {tabela} SET password_reset_code=%s, password_reset_expires=%s WHERE id_usuario=%s",
            (codigo, datetime.now() + timedelta(minutes=30), usuario['id_usuario']),
        )
        conn.commit()

        enviado, erro_envio = enviar_email_codigo_primeiro_acesso(
            usuario['email'],
            codigo,
            nome_destinatario=usuario.get('nome_razao'),
            tipo_usuario='colaborador' if tipo == 'admin' else 'fornecedor',
        )
        if not enviado:
            raise HTTPException(status_code=500, detail=f"Código gerado, mas não foi possível enviar o e-mail: {erro_envio}")

        return {
            "ok": True,
            "id_usuario": usuario['id_usuario'],
            "email": usuario['email'],
            "codigo_enviado": True,
        }
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/first-access/validate")
def validar_codigo_primeiro_acesso(payload: FirstAccessValidatePayload):
    tipo = (payload.tipo or '').strip()
    codigo = (payload.codigo or '').strip()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")

    tabela = 'Usuario_Colaborador' if tipo == 'admin' else 'Usuario_Fornecedor'
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT password_reset_code, password_reset_expires, force_password_change FROM {tabela} WHERE id_usuario=%s",
            (payload.id_usuario,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Usuário não encontrado")
        if not bool(row.get('force_password_change', 0)):
            return {"ok": False, "motivo": "primeiro_acesso_ja_concluido"}
        if row.get('password_reset_code') != codigo:
            return {"ok": False, "motivo": "codigo_invalido"}
        expires = row.get('password_reset_expires')
        if not expires or datetime.now() > expires:
            return {"ok": False, "motivo": "codigo_expirado"}
        return {"ok": True}
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/first-access/complete")
def concluir_primeiro_acesso_codigo(payload: FirstAccessCompletePayload):
    tipo = (payload.tipo or '').strip()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")

    if payload.nova_senha != payload.confirmar_senha:
        raise HTTPException(status_code=400, detail="As senhas não correspondem")

    senha_valida, erros = validar_senha_forte(payload.nova_senha)
    if not senha_valida:
        raise HTTPException(status_code=400, detail="; ".join(erros))

    tabela = 'Usuario_Colaborador' if tipo == 'admin' else 'Usuario_Fornecedor'
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT password_reset_code, password_reset_expires, force_password_change FROM {tabela} WHERE id_usuario=%s",
            (payload.id_usuario,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Usuário não encontrado")
        if not bool(row.get('force_password_change', 0)):
            raise HTTPException(status_code=400, detail="Primeiro acesso já concluído")
        if row.get('password_reset_code') != (payload.codigo or '').strip():
            raise HTTPException(status_code=400, detail="Código inválido")
        expires = row.get('password_reset_expires')
        if not expires or datetime.now() > expires:
            raise HTTPException(status_code=400, detail="Código expirado")

        senha_hash = gerar_hash_senha(payload.nova_senha)
        cursor.execute(
            f"UPDATE {tabela} SET senha_hash=%s, force_password_change=0, password_reset_code=NULL, password_reset_expires=NULL, tentativas_falhas=0, status='Ativo', data_bloqueio=NULL WHERE id_usuario=%s",
            (senha_hash, payload.id_usuario),
        )
        conn.commit()
        return {"ok": True}
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/password-reset/start")
def iniciar_recuperacao_senha(payload: PasswordResetStartPayload):
    tipo = (payload.tipo or '').strip()
    email = (payload.email or '').strip().lower()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    if not email:
        raise HTTPException(status_code=400, detail="E-mail obrigatório")

    tabela = 'Usuario_Colaborador' if tipo == 'admin' else 'Usuario_Fornecedor'
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(f"SELECT id_usuario, email FROM {tabela} WHERE LOWER(email)=LOWER(%s) LIMIT 1", (email,))
        usuario = cursor.fetchone()
        if not usuario:
            raise HTTPException(status_code=404, detail="E-mail não cadastrado")

        codigo = str(__import__('random').randint(100000, 999999))
        cursor.execute(
            f"UPDATE {tabela} SET password_reset_code=%s, password_reset_expires=%s WHERE id_usuario=%s",
            (codigo, datetime.now() + timedelta(minutes=30), usuario['id_usuario']),
        )
        conn.commit()

        enviado, erro_envio = _enviar_email_recuperacao(usuario['email'], codigo)
        if not enviado:
            raise HTTPException(status_code=500, detail=f"Codigo gerado, mas nao foi possivel enviar o e-mail: {erro_envio}")

        return {
            "ok": True,
            "id_usuario": usuario['id_usuario'],
            "email": usuario['email'],
            "email_enviado": True,
        }
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/password-reset/validate")
def validar_codigo_recuperacao(payload: PasswordResetValidatePayload):
    tipo = (payload.tipo or '').strip()
    codigo = (payload.codigo or '').strip()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")

    tabela = 'Usuario_Colaborador' if tipo == 'admin' else 'Usuario_Fornecedor'
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT password_reset_code, password_reset_expires FROM {tabela} WHERE id_usuario=%s",
            (payload.id_usuario,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Usuário não encontrado")
        if row.get('password_reset_code') != codigo:
            return {"ok": False, "motivo": "codigo_invalido"}
        expires = row.get('password_reset_expires')
        if not expires or datetime.now() > expires:
            return {"ok": False, "motivo": "codigo_expirado"}
        return {"ok": True}
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/password-reset/complete")
def concluir_recuperacao_senha(payload: PasswordResetCompletePayload):
    tipo = (payload.tipo or '').strip()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")

    senha_valida, erros = validar_senha_forte(payload.nova_senha)
    if not senha_valida:
        raise HTTPException(status_code=400, detail="; ".join(erros))

    tabela = 'Usuario_Colaborador' if tipo == 'admin' else 'Usuario_Fornecedor'
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT password_reset_code, password_reset_expires FROM {tabela} WHERE id_usuario=%s",
            (payload.id_usuario,),
        )
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Usuário não encontrado")
        if row.get('password_reset_code') != (payload.codigo or '').strip():
            raise HTTPException(status_code=400, detail="Código inválido")
        expires = row.get('password_reset_expires')
        if not expires or datetime.now() > expires:
            raise HTTPException(status_code=400, detail="Código expirado")

        senha_hash = gerar_hash_senha(payload.nova_senha)
        cursor.execute(
            f"UPDATE {tabela} SET senha_hash=%s, password_reset_code=NULL, password_reset_expires=NULL, tentativas_falhas=0, status='Ativo', data_bloqueio=NULL WHERE id_usuario=%s",
            (senha_hash, payload.id_usuario),
        )
        conn.commit()

        if tipo == 'admin':
            cursor.execute(
                """
                SELECT uc.id_usuario, uc.nome_razao, uc.email, p.nome_papel
                FROM Usuario_Colaborador uc
                JOIN Papel p ON uc.id_papel = p.id_papel
                WHERE uc.id_usuario=%s
                LIMIT 1
                """,
                (payload.id_usuario,),
            )
            usuario = cursor.fetchone()
            papel = usuario.get('nome_papel') if usuario else 'Sem Perfil'
            contexto = 'colaborador'
        else:
            cursor.execute(
                "SELECT id_usuario, nome_razao, email FROM Usuario_Fornecedor WHERE id_usuario=%s LIMIT 1",
                (payload.id_usuario,),
            )
            usuario = cursor.fetchone()
            papel = 'Fornecedor'
            contexto = 'fornecedor'

        if not usuario:
            raise HTTPException(status_code=404, detail="Usuário não encontrado após redefinição")

        return {
            "ok": True,
            "usuario": {
                "id_usuario": usuario.get('id_usuario'),
                "nome_razao": usuario.get('nome_razao'),
                "email": usuario.get('email'),
                "papel": papel,
                "permissoes": obter_permissoes_usuario(usuario.get('id_usuario'), contexto),
            },
        }
    finally:
        cursor.close()
        conn.close()


@app.post("/auth/oauth/resolve-user")
def resolver_usuario_oauth(payload: OAuthResolvePayload):
    tipo = (payload.tipo or '').strip()
    email = (payload.email or '').strip().lower()
    if tipo not in ('admin', 'fornecedor'):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    if not email:
        raise HTTPException(status_code=400, detail="E-mail obrigatório")

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        if tipo == 'admin':
            cursor.execute(
                """
                SELECT uc.id_usuario, uc.nome_razao, uc.email, uc.status, uc.force_password_change, p.nome_papel
                FROM Usuario_Colaborador uc
                JOIN Papel p ON uc.id_papel = p.id_papel
                WHERE LOWER(uc.email)=LOWER(%s)
                LIMIT 1
                """,
                (email,),
            )
            usuario = cursor.fetchone()
            contexto = 'colaborador'
        else:
            cursor.execute(
                """
                SELECT uf.id_usuario, uf.nome_razao, uf.email, uf.status, uf.force_password_change, 'Fornecedor' AS nome_papel
                FROM Usuario_Fornecedor uf
                WHERE LOWER(uf.email)=LOWER(%s)
                LIMIT 1
                """,
                (email,),
            )
            usuario = cursor.fetchone()
            contexto = 'fornecedor'

        if not usuario:
            raise HTTPException(status_code=404, detail="Usuário não existe no backend local")

        return {
            "ok": True,
            "usuario": {
                "id_usuario": usuario.get('id_usuario'),
                "nome_razao": usuario.get('nome_razao'),
                "email": usuario.get('email'),
                "status": usuario.get('status'),
                "force_password_change": bool(usuario.get('force_password_change', 0)),
                "nome_papel": usuario.get('nome_papel'),
                "permissoes": obter_permissoes_usuario(usuario.get('id_usuario'), contexto),
            },
        }
    finally:
        cursor.close()
        conn.close()


@app.get("/users")
def listar_usuarios(authorization: str | None = Header(default=None)):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor(dictionary=True)
    try:
        _autorizar_recurso(authorization, 'gestao_usuarios')
        _garantir_colunas_usuario_fornecedor(cursor)
        _garantir_colunas_identidade_corporativa(cursor)
        conn.commit()
        cursor.execute("SELECT id_usuario, nome_razao, email, id_papel, documento, ldap_dn, kerberos_principal, provisionado_corporativo, provisionado_em, provisionamento_erro FROM Usuario_Colaborador ORDER BY id_usuario")
        colaboradores = cursor.fetchall()
        cursor.execute("SELECT id_usuario, nome_razao, email, documento, setor, contato_nome, contato_cargo, num_colaboradores, faturamento_anual, ldap_dn, kerberos_principal, provisionado_corporativo, provisionado_em, provisionamento_erro FROM Usuario_Fornecedor ORDER BY id_usuario")
        fornecedores = cursor.fetchall()
        return {"colaboradores": colaboradores, "fornecedores": fornecedores}
    finally:
        cursor.close()
        conn.close()


@app.post("/users")
def criar_usuario(payload: UsuarioCreatePayload, authorization: str | None = Header(default=None)):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor()
    try:
        _autorizar_recurso(authorization, 'criar_usuario')
        _garantir_colunas_usuario_fornecedor(cursor)
        _garantir_colunas_identidade_corporativa(cursor)
        conn.commit()

        documento = ''.join(ch for ch in str(payload.documento or '') if ch.isdigit())
        email = (payload.email or '').strip().lower()
        nome = (payload.nome or '').strip()
        tipo = (payload.tipo or '').strip()

        if tipo not in ('colaborador', 'fornecedor'):
            raise HTTPException(status_code=400, detail='tipo inválido')

        if not nome or not email or not documento:
            raise HTTPException(status_code=400, detail='nome, email e documento são obrigatórios')

        if '@' not in email or '.' not in email.split('@')[-1]:
            raise HTTPException(status_code=400, detail='email inválido')

        if tipo == 'colaborador':
            if not payload.papel:
                raise HTTPException(status_code=400, detail='papel é obrigatório para colaborador')
            if len(documento) != 11:
                raise HTTPException(status_code=400, detail='CPF inválido. Informe 11 dígitos numéricos')
        else:
            if not payload.setor or not payload.nome_contato or not payload.cargo:
                raise HTTPException(status_code=400, detail='setor, nome do contato e cargo são obrigatórios para fornecedor')
            if not payload.num_colaboradores or not payload.faturamento_anual:
                raise HTTPException(status_code=400, detail='porte e faturamento anual são obrigatórios para fornecedor')
            if len(documento) != 14:
                raise HTTPException(status_code=400, detail='CNPJ inválido. Informe 14 dígitos numéricos')

        cursor.execute(
            """
            SELECT 1 FROM Usuario_Colaborador WHERE documento=%s
            UNION
            SELECT 1 FROM Usuario_Fornecedor WHERE documento=%s
            LIMIT 1
            """,
            (documento, documento),
        )
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail='documento já cadastrado')

        cursor.execute(
            """
            SELECT 1 FROM Usuario_Colaborador WHERE LOWER(email)=LOWER(%s)
            UNION
            SELECT 1 FROM Usuario_Fornecedor WHERE LOWER(email)=LOWER(%s)
            LIMIT 1
            """,
            (email, email),
        )
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail='email já cadastrado')

        if tipo == 'colaborador':
            cursor.execute("SELECT 1 FROM Usuario_Colaborador WHERE LOWER(TRIM(nome_razao)) = LOWER(TRIM(%s)) LIMIT 1", (nome,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail='nome do colaborador já cadastrado')

            cursor.execute("SELECT id_papel FROM Papel WHERE nome_papel = %s LIMIT 1", (payload.papel,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=400, detail='papel inválido')
            id_papel = row[0]

            codigo_primeiro_acesso = str(random.randint(100000, 999999))
            senha_temporaria = codigo_primeiro_acesso
            senha_hash = gerar_hash_senha(senha_temporaria)
            cursor.execute(
                "INSERT INTO Usuario_Colaborador (id_papel, documento, nome_razao, email, senha_hash, force_password_change, provisionado_corporativo) VALUES (%s, %s, %s, %s, %s, 1, 0)",
                (id_papel, documento, nome, email, senha_hash),
            )
            id_usuario_criado = cursor.lastrowid
        else:
            cursor.execute("SELECT 1 FROM Usuario_Fornecedor WHERE LOWER(TRIM(nome_razao)) = LOWER(TRIM(%s)) LIMIT 1", (nome,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail='nome da empresa já cadastrado')

            codigo_primeiro_acesso = str(random.randint(100000, 999999))
            senha_temporaria = codigo_primeiro_acesso
            senha_hash = gerar_hash_senha(senha_temporaria)
            try:
                cursor.execute(
                    """INSERT INTO Usuario_Fornecedor (documento, nome_razao, setor, email, senha_hash, contato_nome, contato_cargo, num_colaboradores, faturamento_anual, force_password_change, provisionado_corporativo) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1, 0)""",
                    (documento, nome, payload.setor, email, senha_hash, payload.nome_contato, payload.cargo, payload.num_colaboradores, payload.faturamento_anual),
                )
            except Exception:
                cursor.execute(
                    """INSERT INTO Usuario_Fornecedor (documento, nome_razao, email, senha_hash, contato_nome, contato_cargo, num_colaboradores, faturamento_anual, force_password_change, provisionado_corporativo) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 1, 0)""",
                    (documento, nome, email, senha_hash, payload.nome_contato, payload.cargo, payload.num_colaboradores, payload.faturamento_anual),
                )
            id_usuario_criado = cursor.lastrowid

        provisionamento = provisionar_identidade_corporativa(nome, email, senha_temporaria, tipo)
        if not provisionamento.ok:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f'Usuário criado, mas falha no provisionamento corporativo: {provisionamento.detail}')

        tabela = 'Usuario_Colaborador' if tipo == 'colaborador' else 'Usuario_Fornecedor'
        cursor.execute(
            f"""
            UPDATE {tabela}
            SET ldap_dn=%s,
                kerberos_principal=%s,
                provisionado_corporativo=1,
                provisionado_em=NOW(),
                provisionamento_erro=NULL
            WHERE id_usuario=%s
            """,
            (provisionamento.ldap_dn, provisionamento.kerberos_principal, id_usuario_criado),
        )

        conn.commit()

        try:
            cursor.execute(
                f"UPDATE {tabela} SET password_reset_code=%s, password_reset_expires=%s WHERE id_usuario=%s",
                (codigo_primeiro_acesso, datetime.now() + timedelta(minutes=30), id_usuario_criado),
            )
            conn.commit()
        except Exception:
            # Se as colunas não existirem, mantém fluxo legado com senha temporária.
            codigo_primeiro_acesso = ''

        if codigo_primeiro_acesso:
            email_enviado, erro_email = enviar_email_codigo_primeiro_acesso(
                email,
                codigo_primeiro_acesso,
                nome_destinatario=nome,
                tipo_usuario=payload.tipo,
            )
        else:
            email_enviado, erro_email = enviar_email_credenciais_iniciais(
                email,
                senha_temporaria,
                nome_destinatario=nome,
                tipo_usuario=payload.tipo,
            )
        if not email_enviado:
            raise HTTPException(status_code=500, detail=f'Usuário criado, mas falha ao enviar e-mail: {erro_email}')

        return {"ok": True, "email": email, "provisionado_corporativo": True, "ldap_dn": provisionamento.ldap_dn, "kerberos_principal": provisionamento.kerberos_principal}
    finally:
        cursor.close()
        conn.close()


@app.delete("/users")
def deletar_usuario(email: str, authorization: str | None = Header(default=None)):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor()
    try:
        _autorizar_recurso(authorization, 'gestao_usuarios')
        _garantir_colunas_identidade_corporativa(cursor)

        cursor.execute("SELECT id_usuario, nome_razao, email, ldap_dn, kerberos_principal FROM Usuario_Colaborador WHERE LOWER(email)=LOWER(%s)", (email,))
        row_col = cursor.fetchone()
        if row_col:
            revogar_identidade_corporativa(row_col[2] or email, row_col[3], row_col[4])

        cursor.execute("SELECT id_usuario FROM Usuario_Colaborador WHERE LOWER(email)=LOWER(%s)", (email,))
        colaboradores_ids = [row[0] for row in cursor.fetchall()]
        if colaboradores_ids:
            try:
                cursor.executemany("DELETE FROM feedback_gestor WHERE id_gestores=%s", [(cid,) for cid in colaboradores_ids])
            except Exception:
                pass

        cursor.execute("DELETE FROM Usuario_Colaborador WHERE LOWER(email)=LOWER(%s)", (email,))
        deletados_colab = cursor.rowcount

        cursor.execute("SELECT id_usuario FROM Usuario_Fornecedor WHERE LOWER(email)=LOWER(%s)", (email,))
        fornecedores_ids = [row[0] for row in cursor.fetchall()]
        if fornecedores_ids:
            cursor.execute("SELECT id_usuario, nome_razao, email, ldap_dn, kerberos_principal FROM Usuario_Fornecedor WHERE LOWER(email)=LOWER(%s)", (email,))
            row_forn = cursor.fetchone()
            if row_forn:
                revogar_identidade_corporativa(row_forn[2] or email, row_forn[3], row_forn[4])
        if fornecedores_ids:
            try:
                cursor.executemany("DELETE FROM cofre_anexo_fornecedor WHERE id_usuario_fornecedor=%s", [(fid,) for fid in fornecedores_ids])
            except Exception:
                pass
            try:
                cursor.executemany("DELETE FROM feedback_gestor WHERE id_fornecedor=%s", [(fid,) for fid in fornecedores_ids])
            except Exception:
                pass
            try:
                cursor.executemany("DELETE FROM plano_acao WHERE id_fornecedor=%s", [(fid,) for fid in fornecedores_ids])
            except Exception:
                pass
            try:
                cursor.executemany("DELETE FROM Pergunta_Fornecedor WHERE id_fornecedor=%s", [(fid,) for fid in fornecedores_ids])
            except Exception:
                pass
            try:
                cursor.executemany("DELETE FROM fornecedor_avaliacao WHERE id_usuario_fornecedor=%s", [(fid,) for fid in fornecedores_ids])
            except Exception:
                pass
            try:
                cursor.executemany("DELETE FROM fornecedor_questionario_progresso WHERE id_usuario_fornecedor=%s", [(fid,) for fid in fornecedores_ids])
            except Exception:
                pass

        cursor.execute("DELETE FROM Usuario_Fornecedor WHERE LOWER(email)=LOWER(%s)", (email,))
        deletados_forn = cursor.rowcount
        conn.commit()
        return {"ok": True, "deletados": deletados_colab + deletados_forn}
    finally:
        cursor.close()
        conn.close()


@app.get("/reports/metrics")
def relatorio_metricas():
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_fluxo_avaliacao(cursor)
        cursor.execute("SELECT COUNT(*) as total FROM Usuario_Fornecedor WHERE status='Ativo'")
        total_fornecedores = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(DISTINCT id_usuario_fornecedor) as respondidos FROM fornecedor_avaliacao")
        respondidos = cursor.fetchone()['respondidos'] or 0
        cursor.execute(
            """
            SELECT COUNT(*) as respostas, AVG(score_final) as score_medio, SUM(score_final < 50) as risco_alto
            FROM fornecedor_avaliacao
            WHERE score_final IS NOT NULL AND COALESCE(avaliado_colaborador, 1) = 1
            """
        )
        resumo = cursor.fetchone()
        return {
            "total_fornecedores": total_fornecedores,
            "respondidos": respondidos,
            "nao_respondidos": total_fornecedores - respondidos,
            "score_medio": round(float(resumo['score_medio'] or 0), 2),
            "risco_alto": int(resumo['risco_alto'] or 0),
        }
    finally:
        cursor.close()
        conn.close()


@app.get("/reports/ranking")
def relatorio_ranking():
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_fluxo_avaliacao(cursor)
        cursor.execute(
            """
            SELECT
                ROW_NUMBER() OVER (
                    ORDER BY base.score_final DESC, base.data_referencia DESC, base.fornecedor ASC
                ) AS posicao,
                base.id_usuario_fornecedor,
                base.fornecedor,
                base.setor,
                base.score_final,
                base.score_ambiental,
                base.score_social,
                base.score_governanca,
                base.rating,
                base.data_referencia AS data_avaliacao,
                CASE
                    WHEN base.score_final >= 70 THEN 'Baixo Risco'
                    WHEN base.score_final >= 50 THEN 'Médio Risco'
                    ELSE 'Alto Risco'
                END AS categoria
            FROM (
                SELECT
                    av.id_usuario_fornecedor,
                    uf.nome_razao AS fornecedor,
                    COALESCE(uf.setor, 'Não informado') AS setor,
                    av.score_final,
                    av.score_ambiental,
                    av.score_social,
                    av.score_governanca,
                    av.rating,
                    COALESCE(av.data_feedback_colaborador, av.data_avaliacao) AS data_referencia,
                    ROW_NUMBER() OVER (
                        PARTITION BY av.id_usuario_fornecedor
                        ORDER BY COALESCE(av.data_feedback_colaborador, av.data_avaliacao) DESC
                    ) AS rn
                FROM fornecedor_avaliacao av
                JOIN Usuario_Fornecedor uf ON av.id_usuario_fornecedor = uf.id_usuario
                WHERE av.score_final IS NOT NULL AND COALESCE(av.avaliado_colaborador, 1) = 1
            ) base
            WHERE base.rn = 1
            ORDER BY base.score_final DESC, base.data_referencia DESC, base.fornecedor ASC
            """
        )
        ranking_raw = cursor.fetchall() or []

        # Defesa extra: garante unicidade por fornecedor mesmo com legado inconsistente.
        ranking_unico = []
        vistos = set()
        for item in ranking_raw:
            fid = item.get('id_usuario_fornecedor')
            if fid in vistos:
                continue
            vistos.add(fid)
            ranking_unico.append(item)

        for idx, item in enumerate(ranking_unico, start=1):
            item['posicao'] = idx

        return {"ranking": ranking_unico}
    finally:
        cursor.close()
        conn.close()


@app.get("/questionarios/perguntas-personalizadas/{id_fornecedor}")
def perguntas_personalizadas(id_fornecedor: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_perguntas_base_para_fornecedor(cursor, id_fornecedor)
        conn.commit()
        cursor.execute(
            "SELECT p.id_pergunta, p.codigo_resposta, p.ordem_exibicao, p.texto, p.pilar, p.peso, p.permite_texto, p.permite_anexo, p.data_criacao FROM Pergunta_Fornecedor pf JOIN Pergunta p ON pf.id_pergunta = p.id_pergunta WHERE pf.id_fornecedor = %s ORDER BY COALESCE(p.ordem_exibicao, 999), p.data_criacao DESC",
            (id_fornecedor,),
        )
        return {"perguntas": cursor.fetchall()}
    finally:
        cursor.close()
        conn.close()


@app.get("/questionarios/progresso/{id_fornecedor}")
def carregar_progresso_questionario(id_fornecedor: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS fornecedor_questionario_progresso (
                id_usuario_fornecedor INT PRIMARY KEY,
                respostas_json LONGTEXT NOT NULL,
                respostas_nonce_bin VARBINARY(12) NULL,
                respostas_cifrado LONGBLOB NULL,
                respostas_hash_sha256 CHAR(64) NULL,
                enviado_final TINYINT(1) NOT NULL DEFAULT 0,
                atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        _garantir_colunas_criptografia_questionario(cursor)
        conn.commit()
        cursor.execute(
            "SELECT respostas_json, respostas_nonce_bin, respostas_cifrado, respostas_hash_sha256, enviado_final FROM fornecedor_questionario_progresso WHERE id_usuario_fornecedor = %s LIMIT 1",
            (id_fornecedor,),
        )
        row = cursor.fetchone()
        if not row:
            return {"respostas": {}, "enviado_final": False}

        payload = {}
        if row.get('respostas_cifrado') and row.get('respostas_nonce_bin'):
            try:
                payload = descriptografar_payload_json(
                    row.get('respostas_nonce_bin'),
                    row.get('respostas_cifrado'),
                    row.get('respostas_key_version', 1),
                    row.get('respostas_hash_sha256'),
                )
            except Exception:
                payload = {}
        else:
            payload = json.loads(row.get('respostas_json') or "{}")

        return {"respostas": payload if isinstance(payload, dict) else {}, "enviado_final": bool(row.get('enviado_final', 0))}
    finally:
        cursor.close()
        conn.close()


@app.post("/questionarios/progresso")
def salvar_progresso_questionario(payload: QuestionarioProgressoPayload):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS fornecedor_questionario_progresso (
                id_usuario_fornecedor INT PRIMARY KEY,
                respostas_json LONGTEXT NOT NULL,
                respostas_nonce_bin VARBINARY(12) NULL,
                respostas_cifrado LONGBLOB NULL,
                respostas_hash_sha256 CHAR(64) NULL,
                enviado_final TINYINT(1) NOT NULL DEFAULT 0,
                atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        _garantir_colunas_criptografia_questionario(cursor)
        conn.commit()
        respostas_json = json.dumps(payload.respostas_atuais, ensure_ascii=False)
        nonce_bin, respostas_cifrado, hash_sha, key_version = criptografar_payload_json(payload.respostas_atuais)
        cursor.execute(
            """
            INSERT INTO fornecedor_questionario_progresso (id_usuario_fornecedor, respostas_json, respostas_nonce_bin, respostas_cifrado, respostas_hash_sha256, respostas_key_version, enviado_final)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                respostas_json = VALUES(respostas_json),
                respostas_nonce_bin = VALUES(respostas_nonce_bin),
                respostas_cifrado = VALUES(respostas_cifrado),
                respostas_hash_sha256 = VALUES(respostas_hash_sha256),
                respostas_key_version = VALUES(respostas_key_version),
                enviado_final = VALUES(enviado_final),
                atualizado_em = NOW()
            """,
            (
                payload.id_fornecedor,
                "{}",
                nonce_bin,
                respostas_cifrado,
                hash_sha,
                key_version,
                1 if payload.enviado_final else 0,
            ),
        )
        conn.commit()
        return {"ok": True}
    finally:
        cursor.close()
        conn.close()


@app.get("/questionarios/status-envio/{id_fornecedor}")
def obter_status_envio_questionario(id_fornecedor: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback_gestor (
                id_feedback INT PRIMARY KEY AUTO_INCREMENT,
                id_fornecedor INT NOT NULL,
                id_gestores INT NOT NULL,
                feedback_E TEXT,
                feedback_S TEXT,
                feedback_G TEXT,
                feedback_geral TEXT,
                recomendacoes TEXT,
                status ENUM('rascunho','enviado','lido') NOT NULL DEFAULT 'rascunho',
                data_envio DATETIME NULL,
                data_leitura DATETIME NULL,
                data_atualizacao DATETIME NULL,
                FOREIGN KEY (id_fornecedor) REFERENCES usuario_fornecedor(id_usuario) ON DELETE CASCADE,
                FOREIGN KEY (id_gestores) REFERENCES usuario_colaborador(id_usuario) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS fornecedor_questionario_progresso (
                id_usuario_fornecedor INT PRIMARY KEY,
                respostas_json LONGTEXT NOT NULL,
                respostas_nonce_bin VARBINARY(12) NULL,
                respostas_cifrado LONGBLOB NULL,
                respostas_hash_sha256 CHAR(64) NULL,
                enviado_final TINYINT(1) NOT NULL DEFAULT 0,
                atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        _garantir_colunas_criptografia_questionario(cursor)
        conn.commit()

        status_ciclo = _obter_status_ciclo_questionario(cursor, id_fornecedor)

        cursor.execute(
            "SELECT enviado_final FROM fornecedor_questionario_progresso WHERE id_usuario_fornecedor = %s LIMIT 1",
            (id_fornecedor,),
        )
        progresso_row = cursor.fetchone()
        enviado_final = bool((progresso_row or {}).get('enviado_final', 0))

        deve_resetar_formulario = bool(status_ciclo.get('tem_avaliacao') and (not status_ciclo.get('bloqueado')) and enviado_final)

        if deve_resetar_formulario:
            payload_vazio = {}
            nonce_bin, respostas_cifrado, hash_sha, key_version = criptografar_payload_json(payload_vazio)
            cursor.execute(
                """
                UPDATE fornecedor_questionario_progresso
                SET respostas_json = %s,
                    respostas_nonce_bin = %s,
                    respostas_cifrado = %s,
                    respostas_hash_sha256 = %s,
                    respostas_key_version = %s,
                    enviado_final = 0,
                    atualizado_em = NOW()
                WHERE id_usuario_fornecedor = %s
                """,
                ("{}", nonce_bin, respostas_cifrado, hash_sha, key_version, id_fornecedor),
            )
            conn.commit()

        return {
            "bloqueado": bool(status_ciclo.get('bloqueado')),
            "mensagem": status_ciclo.get('mensagem'),
            "data_ultima_avaliacao": status_ciclo.get('data_ultima_avaliacao'),
            "data_ultimo_feedback": status_ciclo.get('data_ultimo_feedback'),
            "protocolo_ultimo_envio": status_ciclo.get('protocolo_ultimo_envio'),
            "deve_resetar_formulario": deve_resetar_formulario,
        }
    finally:
        cursor.close()
        conn.close()


@app.get("/questionarios/gestao/fornecedores")
def fornecedores_gestao_questionario():
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        try:
            cursor.execute("SELECT id_usuario, nome_razao, email FROM Usuario_Fornecedor WHERE status='Ativo' ORDER BY nome_razao")
        except Exception:
            cursor.execute("SELECT id_usuario, nome_razao, email FROM Usuario_Fornecedor ORDER BY nome_razao")
        return {"fornecedores": cursor.fetchall()}
    finally:
        cursor.close()
        conn.close()


@app.post("/questionarios/gestao/perguntas")
def criar_pergunta_gestao(payload: PerguntaPayload):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor()
    try:
        _garantir_estrutura_perguntas_esg(cursor)
        conn.commit()

        cursor.execute(
            "INSERT INTO Pergunta (codigo_resposta, ordem_exibicao, texto, pilar, peso, permite_texto, permite_anexo, criado_por) VALUES (NULL, 999, %s, %s, %s, %s, %s, %s)",
            (payload.texto, payload.pilar, payload.peso, 1 if payload.permite_texto else 0, 1 if payload.permite_anexo else 0, payload.id_usuario),
        )
        id_pergunta = cursor.lastrowid
        if payload.destinatarios:
            cursor.executemany(
                "INSERT INTO Pergunta_Fornecedor (id_pergunta, id_fornecedor) VALUES (%s, %s)",
                [(id_pergunta, f) for f in payload.destinatarios],
            )
        conn.commit()
        return {"ok": True, "id_pergunta": id_pergunta}
    finally:
        cursor.close()
        conn.close()


@app.put("/questionarios/gestao/perguntas/{id_pergunta}")
def atualizar_pergunta_gestao(id_pergunta: int, payload: PerguntaUpdatePayload):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor()
    try:
        _garantir_estrutura_perguntas_esg(cursor)
        conn.commit()

        cursor.execute("SELECT id_pergunta FROM Pergunta WHERE id_pergunta = %s", (id_pergunta,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Pergunta não encontrada")

        cursor.execute(
            "UPDATE Pergunta SET texto = %s, pilar = %s, peso = %s, permite_texto = %s, permite_anexo = %s, criado_por = %s WHERE id_pergunta = %s",
            (payload.texto, payload.pilar, payload.peso, 1 if payload.permite_texto else 0, 1 if payload.permite_anexo else 0, payload.id_usuario, id_pergunta),
        )
        cursor.execute("DELETE FROM Pergunta_Fornecedor WHERE id_pergunta = %s", (id_pergunta,))
        if payload.destinatarios:
            cursor.executemany(
                "INSERT INTO Pergunta_Fornecedor (id_pergunta, id_fornecedor) VALUES (%s, %s)",
                [(id_pergunta, destinatario) for destinatario in payload.destinatarios],
            )
        conn.commit()
        return {"ok": True, "id_pergunta": id_pergunta}
    finally:
        cursor.close()
        conn.close()


@app.get("/questionarios/gestao/perguntas")
def listar_perguntas_gestao():
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_estrutura_perguntas_esg(cursor)
        _seed_perguntas_base_esg(cursor)
        conn.commit()
        cursor.execute(
            "SELECT p.id_pergunta, p.codigo_resposta, p.ordem_exibicao, p.texto, p.pilar, p.peso, p.permite_texto, p.permite_anexo, p.data_criacao, p.criado_por, COUNT(pf.id) AS fornecedores_enviados FROM Pergunta p LEFT JOIN Pergunta_Fornecedor pf ON p.id_pergunta = pf.id_pergunta GROUP BY p.id_pergunta, p.codigo_resposta, p.ordem_exibicao, p.texto, p.pilar, p.peso, p.permite_texto, p.permite_anexo, p.data_criacao, p.criado_por ORDER BY COALESCE(p.ordem_exibicao, 999), p.data_criacao DESC"
        )
        return {"perguntas": cursor.fetchall()}
    finally:
        cursor.close()
        conn.close()


@app.get("/questionarios/gestao/perguntas/{id_pergunta}/fornecedores")
def listar_fornecedores_pergunta(id_pergunta: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT uf.id_usuario, uf.nome_razao, uf.email FROM Pergunta_Fornecedor pf JOIN Usuario_Fornecedor uf ON pf.id_fornecedor = uf.id_usuario WHERE pf.id_pergunta = %s ORDER BY uf.nome_razao",
            (id_pergunta,),
        )
        return {"fornecedores": cursor.fetchall()}
    finally:
        cursor.close()
        conn.close()


@app.delete("/questionarios/gestao/perguntas/{id_pergunta}")
def deletar_pergunta(id_pergunta: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor()
    try:
        # Deletar registros relacionados na tabela Pergunta_Fornecedor
        cursor.execute("DELETE FROM Pergunta_Fornecedor WHERE id_pergunta = %s", (id_pergunta,))
        
        # Deletar a pergunta
        cursor.execute("DELETE FROM Pergunta WHERE id_pergunta = %s", (id_pergunta,))
        
        conn.commit()
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Pergunta não encontrada")
        
        return {"ok": True, "id_pergunta": id_pergunta}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


@app.get("/fornecedor/feedback/{id_fornecedor}")
def feedback_fornecedor(
    id_fornecedor: int,
    protocolo: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_criptografia_questionario(cursor)
        conn.commit()

        dt_inicio = None
        dt_fim = None
        if data_inicio:
            try:
                dt_inicio = datetime.fromisoformat(data_inicio.replace("Z", ""))
            except ValueError:
                raise HTTPException(status_code=400, detail="data_inicio inválida")
        if data_fim:
            try:
                dt_fim = datetime.fromisoformat(data_fim.replace("Z", ""))
            except ValueError:
                raise HTTPException(status_code=400, detail="data_fim inválida")

        feedbacks = []
        planos = []
        try:
            query = (
                """
                SELECT
                    fg.id_feedback,
                    fg.protocolo,
                    fg.feedback_E,
                    fg.feedback_S,
                    fg.feedback_G,
                    fg.feedback_geral,
                    fg.recomendacoes,
                    fg.avaliacao_respostas_json,
                    fg.status,
                    fg.data_envio,
                    fg.data_leitura,
                    fg.data_atualizacao,
                    uc.nome_razao as gestor_nome,
                    fa.id_avaliacao,
                    fa.score_final AS score_esg,
                    fa.rating_nome,
                    fa.data_avaliacao,
                    fa.respostas_json,
                    fa.respostas_nonce_bin,
                    fa.respostas_cifrado,
                    fa.respostas_hash_sha256,
                    fa.respostas_key_version
                FROM feedback_gestor fg
                JOIN usuario_colaborador uc ON fg.id_gestores = uc.id_usuario
                LEFT JOIN fornecedor_avaliacao fa ON fa.id_avaliacao = fg.id_avaliacao
                WHERE fg.id_fornecedor = %s
                  AND fg.status IN ('enviado', 'lido')
                """
            )
            params = [id_fornecedor]

            if protocolo:
                query += " AND fg.protocolo = %s"
                params.append(protocolo.strip())

            if dt_inicio:
                query += " AND COALESCE(fg.data_envio, fg.data_atualizacao) >= %s"
                params.append(dt_inicio)

            if dt_fim:
                query += " AND COALESCE(fg.data_envio, fg.data_atualizacao) <= %s"
                params.append(dt_fim)

            query += " ORDER BY COALESCE(fg.data_envio, fg.data_atualizacao) DESC"

            cursor.execute(query, tuple(params))
            feedbacks = cursor.fetchall()

            ordem = [
                'E-1', 'E-2', 'E-3', 'E-4', 'E-5',
                'S-1', 'S-2', 'S-3', 'S-4', 'S-5',
                'G-1', 'G-2', 'G-3', 'G-4', 'G-5',
            ]

            for fb in feedbacks:
                try:
                    avaliacao_respostas = json.loads(fb.get('avaliacao_respostas_json') or '{}')
                except Exception:
                    avaliacao_respostas = {}

                respostas_payload = {}
                if fb.get('respostas_cifrado') and fb.get('respostas_nonce_bin'):
                    try:
                        respostas_payload = descriptografar_payload_json(
                            fb.get('respostas_nonce_bin'),
                            fb.get('respostas_cifrado'),
                            fb.get('respostas_key_version', 1),
                            fb.get('respostas_hash_sha256'),
                        )
                    except Exception:
                        respostas_payload = {}
                else:
                    raw = fb.get('respostas_json')
                    if isinstance(raw, str):
                        try:
                            respostas_payload = json.loads(raw)
                        except Exception:
                            respostas_payload = {}
                    elif isinstance(raw, dict):
                        respostas_payload = raw

                detalhes = respostas_payload.get('detalhes') if isinstance(respostas_payload, dict) else {}
                itens_avaliacao = []
                for codigo in ordem:
                    info = (detalhes or {}).get(codigo)
                    if not isinstance(info, dict):
                        continue

                    validacao = avaliacao_respostas.get(codigo)
                    if validacao not in ('Aceito', 'Negado'):
                        continue

                    itens_avaliacao.append(
                        {
                            'codigo': codigo,
                            'pergunta': info.get('pergunta') or f'Pergunta {codigo}',
                            'resposta_fornecedor': info.get('resposta') or 'Não respondida',
                            'validacao': validacao,
                            'comentario': info.get('comentario') or info.get('texto_adicional') or '',
                            'texto_adicional': info.get('texto_adicional') or info.get('comentario') or '',
                            'arquivo_nome': info.get('arquivo_nome') or None,
                            'arquivo_cofre_id': info.get('arquivo_cofre_id') or None,
                        }
                    )

                fb['avaliacao_respostas'] = avaliacao_respostas
                fb['itens_avaliacao'] = itens_avaliacao

                fb['respostas_json'] = None
                fb['respostas_nonce_bin'] = None
                fb['respostas_cifrado'] = None
                fb['respostas_hash_sha256'] = None
                fb['avaliacao_respostas_json'] = None
        except Exception:
            feedbacks = []

        try:
            cursor.execute(
                "SELECT id_plano, pilar_esg, prioridade, data_prazo, descricao, acoes_recomendadas, data_criacao, status FROM plano_acao WHERE id_fornecedor = %s ORDER BY data_criacao DESC",
                (id_fornecedor,),
            )
            planos = cursor.fetchall()
        except Exception:
            planos = []

        return {"feedbacks": feedbacks, "planos": planos}
    finally:
        cursor.close()
        conn.close()


@app.post("/fornecedor/feedback/{id_feedback}/marcar-lido")
def marcar_feedback_lido(id_feedback: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE feedback_gestor SET status='lido', data_leitura = NOW() WHERE id_feedback=%s", (id_feedback,))
        conn.commit()
        return {"ok": True}
    finally:
        cursor.close()
        conn.close()


@app.post("/planos-acao")
def criar_plano_acao(payload: PlanoAcaoPayload):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS plano_acao (
                id_plano INT PRIMARY KEY AUTO_INCREMENT,
                id_fornecedor INT NOT NULL,
                email_fornecedor VARCHAR(100) NOT NULL,
                pilar_esg CHAR(1) NOT NULL,
                prioridade VARCHAR(20) NOT NULL,
                data_prazo DATE NOT NULL,
                descricao TEXT NOT NULL,
                acoes_recomendadas TEXT NOT NULL,
                data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                data_envio TIMESTAMP NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'ativo',
                protocolo VARCHAR(40) NULL,
                resposta_fornecedor TEXT NULL,
                data_resposta_fornecedor DATETIME NULL,
                atualizado_em DATETIME NULL,
                deleted_at DATETIME NULL,
                deleted_by INT NULL,
                id_colaborador_criador INT NOT NULL,
                FOREIGN KEY (id_fornecedor) REFERENCES usuario_fornecedor(id_usuario) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        _garantir_colunas_plano_acao(cursor)
        conn.commit()

        cursor.execute("SELECT id_usuario FROM usuario_fornecedor WHERE LOWER(email)=LOWER(%s)", (payload.fornecedor_email.strip(),))
        fornecedor = cursor.fetchone()
        if not fornecedor:
            raise HTTPException(status_code=404, detail="Fornecedor não encontrado")

        protocolo = _gerar_protocolo_plano_acao()
        pilar = str(payload.pilar_esg or '').strip().upper()[:1] or 'G'
        if pilar not in ('E', 'S', 'G'):
            pilar = 'G'

        prioridade = str(payload.prioridade or '').strip() or '🟡 Média'

        cursor.execute(
            """
            INSERT INTO plano_acao (
                id_fornecedor, email_fornecedor, pilar_esg, prioridade, data_prazo,
                descricao, acoes_recomendadas, data_envio, status, protocolo,
                atualizado_em, id_colaborador_criador
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), %s, %s, NOW(), %s)
            """,
            (
                fornecedor[0],
                payload.fornecedor_email.strip(),
                pilar,
                prioridade,
                payload.data_prazo,
                payload.descricao,
                payload.acoes_recomendadas,
                'ativo',
                protocolo,
                payload.id_colaborador_criador,
            ),
        )
        id_plano = cursor.lastrowid

        try:
            registrar_log(
                int(payload.id_colaborador_criador or 0),
                'PLANO_ACAO_CRIADO',
                f"plano={id_plano}; fornecedor={payload.fornecedor_email.strip()}; protocolo={protocolo}; status=ativo"
            )
        except Exception:
            pass

        conn.commit()
        return {"ok": True, "id_plano": id_plano, "protocolo": protocolo, "status": 'ativo'}
    finally:
        cursor.close()
        conn.close()


@app.get("/planos-acao")
def listar_planos_acao(id_fornecedor: int | None = None):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_plano_acao(cursor)
        _atualizar_status_planos_vencidos(cursor)
        conn.commit()
        if id_fornecedor is not None:
            cursor.execute(
                """
                SELECT id_plano, protocolo, id_fornecedor, email_fornecedor, pilar_esg, prioridade,
                       data_prazo, descricao, acoes_recomendadas, resposta_fornecedor,
                       data_resposta_fornecedor, data_criacao, atualizado_em, status
                FROM plano_acao
                WHERE id_fornecedor = %s
                ORDER BY data_criacao DESC
                """,
                (id_fornecedor,),
            )
        else:
            cursor.execute(
                """
                SELECT pa.id_plano, pa.protocolo, pa.id_fornecedor,
                       COALESCE(uf.nome_razao, pa.email_fornecedor) AS fornecedor,
                       pa.email_fornecedor, pa.pilar_esg, pa.prioridade, pa.data_prazo,
                       pa.descricao, pa.acoes_recomendadas, pa.resposta_fornecedor,
                       pa.data_resposta_fornecedor, pa.status, pa.data_criacao, pa.atualizado_em
                FROM plano_acao pa
                LEFT JOIN usuario_fornecedor uf ON uf.id_usuario = pa.id_fornecedor
                ORDER BY pa.data_criacao DESC
                """
            )
        planos = cursor.fetchall() or []
        return {"planos": planos}
    finally:
        cursor.close()
        conn.close()


@app.patch("/planos-acao/{id_plano}/status")
def atualizar_status_plano_acao(id_plano: int, payload: PlanoAcaoStatusPayload):
    status_novo = (payload.status or '').strip().lower()
    status_validos = {'ativo', 'respondido', 'inativo', 'finalizado', 'nao_respondido', 'deletado'}
    if status_novo not in status_validos:
        raise HTTPException(status_code=400, detail='Status inválido. Use: ativo, respondido, inativo, finalizado, nao_respondido ou deletado')

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_plano_acao(cursor)
        conn.commit()

        cursor.execute("SELECT id_plano, protocolo, id_fornecedor, status FROM plano_acao WHERE id_plano=%s LIMIT 1", (id_plano,))
        plano = cursor.fetchone()
        if not plano:
            raise HTTPException(status_code=404, detail='Plano não encontrado')

        deleted_at = datetime.now() if status_novo == 'deletado' else None
        deleted_by = int(payload.id_colaborador or 0) if status_novo == 'deletado' else None
        cursor.execute(
            """
            UPDATE plano_acao
            SET status=%s,
                atualizado_em=NOW(),
                deleted_at=%s,
                deleted_by=%s
            WHERE id_plano=%s
            """,
            (status_novo, deleted_at, deleted_by, id_plano),
        )

        try:
            registrar_log(
                int(payload.id_colaborador or 0),
                'PLANO_ACAO_STATUS_ATUALIZADO',
                f"plano={id_plano}; protocolo={plano.get('protocolo')}; status_antigo={plano.get('status')}; status_novo={status_novo}"
            )
        except Exception:
            pass

        conn.commit()
        return {"ok": True, "id_plano": id_plano, "status": status_novo}
    finally:
        cursor.close()
        conn.close()


@app.post("/planos-acao/{id_plano}/responder")
def responder_plano_acao_fornecedor(id_plano: int, payload: PlanoAcaoRespostaFornecedorPayload):
    resposta = (payload.resposta_fornecedor or '').strip()
    if not resposta:
        raise HTTPException(status_code=400, detail='Informe a resposta do fornecedor para este plano')

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_plano_acao(cursor)
        conn.commit()

        cursor.execute("SELECT id_plano, id_fornecedor, protocolo, status FROM plano_acao WHERE id_plano=%s LIMIT 1", (id_plano,))
        plano = cursor.fetchone()
        if not plano:
            raise HTTPException(status_code=404, detail='Plano não encontrado')

        cursor.execute(
            """
            SELECT data_prazo,
                   CASE
                     WHEN data_prazo IS NOT NULL AND data_prazo < CURDATE() THEN 1
                     ELSE 0
                   END AS fora_do_prazo
            FROM plano_acao
            WHERE id_plano=%s
            LIMIT 1
            """,
            (id_plano,),
        )
        prazo_info = cursor.fetchone() or {}

        if int(prazo_info.get('fora_do_prazo') or 0) == 1:
            if str(plano.get('status') or '').strip().lower() == 'ativo':
                cursor.execute(
                    "UPDATE plano_acao SET status='nao_respondido', atualizado_em=NOW() WHERE id_plano=%s",
                    (id_plano,),
                )
                conn.commit()
            raise HTTPException(
                status_code=409,
                detail='Prazo expirado para resposta deste plano. O status foi atualizado para nao_respondido.',
            )

        if str(plano.get('status') or '').strip().lower() in ('inativo', 'finalizado', 'deletado', 'nao_respondido'):
            raise HTTPException(status_code=409, detail='Este plano não permite nova resposta no status atual.')

        if payload.id_fornecedor and int(payload.id_fornecedor) != int(plano.get('id_fornecedor') or 0):
            raise HTTPException(status_code=403, detail='Este plano não pertence ao fornecedor informado')

        cursor.execute(
            """
            UPDATE plano_acao
            SET resposta_fornecedor=%s,
                data_resposta_fornecedor=NOW(),
                status='respondido',
                atualizado_em=NOW()
            WHERE id_plano=%s
            """,
            (resposta, id_plano),
        )

        try:
            registrar_log(
                int(payload.id_fornecedor or plano.get('id_fornecedor') or 0),
                'PLANO_ACAO_RESPONDIDO_FORNECEDOR',
                f"plano={id_plano}; protocolo={plano.get('protocolo')}; status_novo=respondido"
            )
        except Exception:
            pass

        conn.commit()
        return {"ok": True, "id_plano": id_plano, "status": 'respondido', "protocolo": plano.get('protocolo')}
    finally:
        cursor.close()
        conn.close()


@app.get("/colaborador/avaliacoes")
def listar_avaliacoes_colaborador(id_gestor: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_criptografia_questionario(cursor)
        _garantir_colunas_fluxo_avaliacao(cursor)
        cursor.execute(
            """
            SELECT 
                fa.id_avaliacao,
                fa.id_usuario_fornecedor AS id_fornecedor,
                fa.score_final AS score_esg,
                fa.score_ambiental,
                fa.score_social,
                fa.score_governanca,
                fa.rating,
                fa.rating_nome,
                fa.avaliado_colaborador,
                fa.data_avaliacao,
                fa.respostas_json,
                fa.respostas_nonce_bin,
                fa.respostas_cifrado,
                fa.respostas_hash_sha256,
                fa.respostas_key_version,
                uf.nome_razao AS nome_empresa,
                uf.email AS fornecedor_email,
                uf.documento AS cnpj
            FROM fornecedor_avaliacao fa
            JOIN usuario_fornecedor uf ON fa.id_usuario_fornecedor = uf.id_usuario
            LIMIT 50
            """
        )
        avaliacoes = cursor.fetchall()

        feedback_enviados = 0
        try:
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM feedback_gestor WHERE id_gestores = %s AND status IN ('enviado', 'lido')",
                (id_gestor,),
            )
            feedback_enviados = cursor.fetchone().get('cnt', 0)
        except Exception:
            feedback_enviados = 0

        for av in avaliacoes:
            if av.get('respostas_cifrado') and av.get('respostas_nonce_bin'):
                try:
                    av['respostas_json'] = descriptografar_payload_json(
                        av.get('respostas_nonce_bin'),
                        av.get('respostas_cifrado'),
                        av.get('respostas_key_version', 1),
                        av.get('respostas_hash_sha256'),
                    )
                except Exception:
                    av['respostas_json'] = {}
            else:
                raw = av.get('respostas_json')
                if isinstance(raw, str):
                    try:
                        av['respostas_json'] = json.loads(raw)
                    except Exception:
                        av['respostas_json'] = {}
                elif not isinstance(raw, dict):
                    av['respostas_json'] = {}

            av['respostas_nonce_bin'] = None
            av['respostas_cifrado'] = None
            av['respostas_hash_sha256'] = None

            try:
                cursor.execute(
                    "SELECT id_feedback, status FROM feedback_gestor WHERE id_fornecedor = %s AND id_gestores = %s ORDER BY data_envio DESC LIMIT 1",
                    (av['id_fornecedor'], id_gestor),
                )
                av['feedback_existente'] = cursor.fetchone()
            except Exception:
                av['feedback_existente'] = None

        return {"avaliacoes": avaliacoes, "feedback_enviados": feedback_enviados}
    finally:
        cursor.close()
        conn.close()


@app.get("/colaborador/feedback/{id_fornecedor}/{id_gestor}")
def obter_feedback_colaborador(id_fornecedor: int, id_gestor: int):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_feedback_protocolo(cursor)
        conn.commit()
        cursor.execute(
            """
            SELECT id_feedback, protocolo, feedback_E, feedback_S, feedback_G, feedback_geral, recomendacoes, status, avaliacao_respostas_json
            FROM feedback_gestor
            WHERE id_fornecedor = %s AND id_gestores = %s
            ORDER BY COALESCE(data_envio, data_atualizacao) DESC
            LIMIT 1
            """,
            (id_fornecedor, id_gestor),
        )
        row = cursor.fetchone()
        if row and row.get('avaliacao_respostas_json'):
            try:
                row['avaliacao_respostas'] = json.loads(row.get('avaliacao_respostas_json') or '{}')
            except Exception:
                row['avaliacao_respostas'] = {}
        return {"feedback": row}
    finally:
        cursor.close()
        conn.close()


@app.get("/colaborador/avaliacoes/{id_avaliacao}/detalhes")
def obter_detalhes_avaliacao(id_avaliacao: int):
    """Busca os detalhes completos das respostas de uma avaliação específica"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_criptografia_questionario(cursor)
        _garantir_colunas_fluxo_avaliacao(cursor)
        
        # Buscar a avaliação específica
        cursor.execute(
            """
            SELECT 
                fa.id_avaliacao,
                fa.id_usuario_fornecedor AS id_fornecedor,
                fa.score_final AS score_esg,
                fa.score_ambiental,
                fa.score_social,
                fa.score_governanca,
                fa.rating,
                fa.rating_nome,
                fa.data_avaliacao,
                fa.respostas_json,
                fa.respostas_nonce_bin,
                fa.respostas_cifrado,
                fa.respostas_hash_sha256,
                fa.respostas_key_version,
                uf.nome_razao AS nome_empresa,
                uf.email AS fornecedor_email
            FROM fornecedor_avaliacao fa
            JOIN usuario_fornecedor uf ON fa.id_usuario_fornecedor = uf.id_usuario
            WHERE fa.id_avaliacao = %s
            """,
            (id_avaliacao,)
        )
        avaliacao = cursor.fetchone()
        
        if not avaliacao:
            raise HTTPException(status_code=404, detail="Avaliação não encontrada")
        
        # Descriptografar respostas se necessário
        if avaliacao.get('respostas_cifrado') and avaliacao.get('respostas_nonce_bin'):
            try:
                respostas_payload = descriptografar_payload_json(
                    avaliacao.get('respostas_nonce_bin'),
                    avaliacao.get('respostas_cifrado'),
                    avaliacao.get('respostas_key_version', 1),
                    avaliacao.get('respostas_hash_sha256'),
                )
            except Exception:
                respostas_payload = {}
        else:
            raw = avaliacao.get('respostas_json')
            if isinstance(raw, str):
                try:
                    respostas_payload = json.loads(raw)
                except Exception:
                    respostas_payload = {}
            elif isinstance(raw, dict):
                respostas_payload = raw
            else:
                respostas_payload = {}
        
        # Extrair detalhes das respostas
        detalhes = respostas_payload.get('detalhes', {})
        
        # Organizar por pilar
        respostas_por_pilar = {'E': [], 'S': [], 'G': []}
        if isinstance(detalhes, dict):
            for codigo_resposta, info in detalhes.items():
                if not isinstance(info, dict):
                    info = {
                        'pergunta': f'Pergunta {codigo_resposta}',
                        'resposta': str(info or ''),
                        'permite_texto': True,
                        'texto_adicional': '',
                    }
                    
                # Extrair pilar do código (E-1, S-2, G-3, etc)
                pilar = codigo_resposta[0] if codigo_resposta and len(codigo_resposta) > 0 else 'E'
                if pilar not in ['E', 'S', 'G']:
                    pilar = 'E'
                
                resposta_item = {
                    'codigo': codigo_resposta,
                    'pilar': pilar,
                    'pergunta': info.get('pergunta', ''),
                    'resposta': info.get('resposta', ''),
                    'permite_texto': info.get('permite_texto', False),
                    'texto_adicional': info.get('texto_adicional', ''),
                    'arquivo_nome': info.get('arquivo_nome'),
                    'arquivo_tipo': info.get('arquivo_tipo'),
                    'arquivo_cofre_id': info.get('arquivo_cofre_id'),
                    'validacao': 'Pendente'  # Será preenchido com Aceito/Negado
                }
                
                respostas_por_pilar[pilar].append(resposta_item)
        
        return {
            "avaliacao": {
                "id_avaliacao": avaliacao['id_avaliacao'],
                "id_fornecedor": avaliacao['id_fornecedor'],
                "nome_empresa": avaliacao['nome_empresa'],
                "fornecedor_email": avaliacao['fornecedor_email'],
                "score_esg": float(avaliacao['score_esg'] or 0),
                "score_ambiental": float(avaliacao['score_ambiental'] or 0),
                "score_social": float(avaliacao['score_social'] or 0),
                "score_governanca": float(avaliacao['score_governanca'] or 0),
                "rating": avaliacao['rating'],
                "rating_nome": avaliacao['rating_nome'],
                "data_avaliacao": str(avaliacao['data_avaliacao'])
            },
            "respostas_por_pilar": respostas_por_pilar
        }
    finally:
        cursor.close()
        conn.close()


@app.get("/colaborador/feedback/historico")
def listar_historico_feedback_colaborador(id_gestor: int, protocolo: str | None = None):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_feedback_protocolo(cursor)
        conn.commit()

        query = (
            """
            SELECT
                fg.id_feedback,
                fg.protocolo,
                fg.id_avaliacao,
                fg.id_fornecedor,
                uf.nome_razao AS nome_empresa,
                uf.email AS fornecedor_email,
                fg.feedback_geral,
                fg.status,
                fg.data_envio,
                fg.data_leitura,
                fa.score_final AS score_esg,
                fa.rating_nome,
                fa.data_avaliacao
            FROM feedback_gestor fg
            JOIN usuario_fornecedor uf ON uf.id_usuario = fg.id_fornecedor
            LEFT JOIN fornecedor_avaliacao fa ON fa.id_usuario_fornecedor = fg.id_fornecedor
            WHERE fg.id_gestores = %s
              AND fg.status IN ('enviado', 'lido')
            """
        )
        params = [id_gestor]

        if protocolo:
            query += " AND fg.protocolo = %s"
            params.append(protocolo.strip())

        query += " ORDER BY COALESCE(fg.data_envio, fg.data_atualizacao) DESC LIMIT 200"

        cursor.execute(query, tuple(params))
        historico = cursor.fetchall()
        return {"historico": historico}
    finally:
        cursor.close()
        conn.close()


@app.post("/colaborador/feedback")
def salvar_feedback_colaborador(payload: FeedbackColaboradorPayload):
    if payload.status not in ('rascunho', 'enviado', 'lido'):
        raise HTTPException(status_code=400, detail="Status inválido")

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")
    cursor = conn.cursor(dictionary=True)
    try:
        _garantir_colunas_fluxo_avaliacao(cursor)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback_gestor (
                id_feedback INT PRIMARY KEY AUTO_INCREMENT,
                id_fornecedor INT NOT NULL,
                id_gestores INT NOT NULL,
                feedback_E TEXT,
                feedback_S TEXT,
                feedback_G TEXT,
                feedback_geral TEXT,
                recomendacoes TEXT,
                protocolo VARCHAR(40) NULL,
                id_avaliacao INT NULL,
                avaliacao_respostas_json LONGTEXT NULL,
                status ENUM('rascunho','enviado','lido') NOT NULL DEFAULT 'rascunho',
                data_envio DATETIME NULL,
                data_leitura DATETIME NULL,
                data_atualizacao DATETIME NULL,
                FOREIGN KEY (id_fornecedor) REFERENCES usuario_fornecedor(id_usuario) ON DELETE CASCADE,
                FOREIGN KEY (id_gestores) REFERENCES usuario_colaborador(id_usuario) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        _garantir_colunas_feedback_protocolo(cursor)
        conn.commit()

        avaliacao_respostas = payload.avaliacao_respostas if isinstance(payload.avaliacao_respostas, dict) else {}
        avaliacao_respostas_json = json.dumps(avaliacao_respostas, ensure_ascii=False) if avaliacao_respostas else None

        resultado_validado = None
        protocolo_gerado = None
        id_avaliacao = None
        if payload.status == 'enviado':
            cursor.execute(
                """
                SELECT id_avaliacao, respostas_json, respostas_nonce_bin, respostas_cifrado, respostas_hash_sha256, respostas_key_version
                FROM fornecedor_avaliacao
                WHERE id_usuario_fornecedor = %s
                LIMIT 1
                """,
                (payload.id_fornecedor,),
            )
            avaliacao_row = cursor.fetchone()
            if not avaliacao_row:
                raise HTTPException(status_code=404, detail="Questionário do fornecedor não encontrado para avaliação")

            id_avaliacao = avaliacao_row.get('id_avaliacao')

            if avaliacao_row.get('respostas_cifrado') and avaliacao_row.get('respostas_nonce_bin'):
                respostas_payload = descriptografar_payload_json(
                    avaliacao_row.get('respostas_nonce_bin'),
                    avaliacao_row.get('respostas_cifrado'),
                    avaliacao_row.get('respostas_key_version', 1),
                    avaliacao_row.get('respostas_hash_sha256'),
                )
            else:
                try:
                    respostas_payload = json.loads(avaliacao_row.get('respostas_json') or '{}')
                except Exception:
                    respostas_payload = {}

            detalhes = respostas_payload.get('detalhes') if isinstance(respostas_payload, dict) else {}
            respostas_para_score, faltantes = _montar_respostas_para_score(detalhes, avaliacao_respostas)
            if faltantes:
                raise HTTPException(
                    status_code=400,
                    detail="Validação por pergunta incompleta. Avalie todas as respostas diferentes de 'Não': " + ", ".join(sorted(faltantes)),
                )

            pesos_perguntas_atualizados = _carregar_mapa_pesos_perguntas(cursor)
            resultado_validado = calcular_score_esg(respostas_para_score, pesos_perguntas_atualizados)
            cursor.execute(
                """
                UPDATE fornecedor_avaliacao
                SET score_final = %s,
                    score_ambiental = %s,
                    score_social = %s,
                    score_governanca = %s,
                    rating = %s,
                    rating_nome = %s,
                    rating_cor = %s,
                    avaliado_colaborador = 1,
                    data_feedback_colaborador = NOW(),
                    atualizado_em = NOW()
                WHERE id_usuario_fornecedor = %s
                """,
                (
                    float(resultado_validado.get('score_final', 0)),
                    float(resultado_validado.get('scores_pilares', {}).get('E', 0)),
                    float(resultado_validado.get('scores_pilares', {}).get('S', 0)),
                    float(resultado_validado.get('scores_pilares', {}).get('G', 0)),
                    resultado_validado.get('rating', 'D'),
                    resultado_validado.get('rating_nome', 'Crítico'),
                    resultado_validado.get('rating_cor', 'red'),
                    payload.id_fornecedor,
                ),
            )

            protocolo_gerado = _gerar_protocolo_feedback()

        cursor.execute(
            """
            SELECT id_feedback
            FROM feedback_gestor
            WHERE id_fornecedor = %s AND id_gestores = %s AND status = 'rascunho'
            ORDER BY COALESCE(data_atualizacao, data_envio) DESC
            LIMIT 1
            """,
            (payload.id_fornecedor, payload.id_gestor),
        )
        rascunho_existente = cursor.fetchone()
        data_envio = datetime.now() if payload.status == 'enviado' else None

        if payload.status == 'enviado':
            cursor.execute(
                """
                INSERT INTO feedback_gestor
                (id_fornecedor, id_gestores, feedback_E, feedback_S, feedback_G, feedback_geral, recomendacoes, protocolo, id_avaliacao, avaliacao_respostas_json, status, data_envio, data_atualizacao)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """,
                (
                    payload.id_fornecedor,
                    payload.id_gestor,
                    payload.feedback_e,
                    payload.feedback_s,
                    payload.feedback_g,
                    payload.feedback_geral,
                    payload.recomendacoes,
                    protocolo_gerado,
                    id_avaliacao,
                    avaliacao_respostas_json,
                    payload.status,
                    data_envio,
                ),
            )
        elif rascunho_existente:
            cursor.execute(
                """
                UPDATE feedback_gestor
                SET feedback_E = %s,
                    feedback_S = %s,
                    feedback_G = %s,
                    feedback_geral = %s,
                    recomendacoes = %s,
                    avaliacao_respostas_json = %s,
                    status = %s,
                    data_envio = NULL,
                    data_atualizacao = NOW()
                WHERE id_feedback = %s
                """,
                (
                    payload.feedback_e,
                    payload.feedback_s,
                    payload.feedback_g,
                    payload.feedback_geral,
                    payload.recomendacoes,
                    avaliacao_respostas_json,
                    payload.status,
                    rascunho_existente.get('id_feedback'),
                ),
            )
        else:
            cursor.execute(
                """
                INSERT INTO feedback_gestor
                (id_fornecedor, id_gestores, feedback_E, feedback_S, feedback_G, feedback_geral, recomendacoes, avaliacao_respostas_json, status, data_envio, data_atualizacao)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NULL, NOW())
                """,
                (
                    payload.id_fornecedor,
                    payload.id_gestor,
                    payload.feedback_e,
                    payload.feedback_s,
                    payload.feedback_g,
                    payload.feedback_geral,
                    payload.recomendacoes,
                    avaliacao_respostas_json,
                    payload.status,
                ),
            )

        if payload.status == 'enviado':
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS fornecedor_questionario_progresso (
                    id_usuario_fornecedor INT PRIMARY KEY,
                    respostas_json LONGTEXT NOT NULL,
                    respostas_nonce_bin VARBINARY(12) NULL,
                    respostas_cifrado LONGBLOB NULL,
                    respostas_hash_sha256 CHAR(64) NULL,
                    enviado_final TINYINT(1) NOT NULL DEFAULT 0,
                    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
            _garantir_colunas_criptografia_questionario(cursor)
            payload_vazio = {}
            nonce_reset, cifrado_reset, hash_reset, key_version_reset = criptografar_payload_json(payload_vazio)
            cursor.execute(
                """
                INSERT INTO fornecedor_questionario_progresso (id_usuario_fornecedor, respostas_json, respostas_nonce_bin, respostas_cifrado, respostas_hash_sha256, respostas_key_version, enviado_final)
                VALUES (%s, %s, %s, %s, %s, %s, 0)
                ON DUPLICATE KEY UPDATE
                    respostas_json = VALUES(respostas_json),
                    respostas_nonce_bin = VALUES(respostas_nonce_bin),
                    respostas_cifrado = VALUES(respostas_cifrado),
                    respostas_hash_sha256 = VALUES(respostas_hash_sha256),
                    respostas_key_version = VALUES(respostas_key_version),
                    enviado_final = 0,
                    atualizado_em = NOW()
                """,
                (payload.id_fornecedor, "{}", nonce_reset, cifrado_reset, hash_reset, key_version_reset),
            )

        conn.commit()
        return {
            "ok": True,
            "protocolo": protocolo_gerado,
            "score_validado": resultado_validado.get('score_final') if resultado_validado else None,
            "rating_validado": resultado_validado.get('rating_nome') if resultado_validado else None,
        }
    finally:
        cursor.close()
        conn.close()


@app.post("/questionarios/submeter")
def submeter_questionario(payload: QuestionarioPayload):
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail=ultimo_erro_db or "Banco indisponível")

    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'Fornecedor_Avaliacao'")
        if cursor.fetchone()[0] == 0:
            raise HTTPException(status_code=400, detail="Tabela de avaliações não encontrada")
        _garantir_colunas_fluxo_avaliacao(cursor)

        # Bloqueia novo envio até feedback do colaborador para o ciclo anterior.
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback_gestor (
                id_feedback INT PRIMARY KEY AUTO_INCREMENT,
                id_fornecedor INT NOT NULL,
                id_gestores INT NOT NULL,
                feedback_E TEXT,
                feedback_S TEXT,
                feedback_G TEXT,
                feedback_geral TEXT,
                recomendacoes TEXT,
                status ENUM('rascunho','enviado','lido') NOT NULL DEFAULT 'rascunho',
                data_envio DATETIME NULL,
                data_leitura DATETIME NULL,
                data_atualizacao DATETIME NULL,
                FOREIGN KEY (id_fornecedor) REFERENCES usuario_fornecedor(id_usuario) ON DELETE CASCADE,
                FOREIGN KEY (id_gestores) REFERENCES usuario_colaborador(id_usuario) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )

        status_ciclo = _obter_status_ciclo_questionario(cursor, payload.id_fornecedor)
        if status_ciclo.get('bloqueado'):
            raise HTTPException(
                status_code=409,
                detail=status_ciclo.get('mensagem') or "Você já enviou um questionário. Aguarde o feedback do colaborador para enviar novamente.",
            )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS fornecedor_questionario_progresso (
                id_usuario_fornecedor INT PRIMARY KEY,
                respostas_json LONGTEXT NOT NULL,
                respostas_nonce_bin VARBINARY(12) NULL,
                respostas_cifrado LONGBLOB NULL,
                respostas_hash_sha256 CHAR(64) NULL,
                enviado_final TINYINT(1) NOT NULL DEFAULT 0,
                atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        _garantir_colunas_criptografia_questionario(cursor)

        # A nota final agora é definida somente após validação do colaborador.
        score_e = 0
        score_s = 0
        score_g = 0
        score_final = 0
        rating = 'D'
        rating_nome = 'Aguardando validação'
        rating_cor = 'gray'
        protocolo_envio_questionario = _gerar_protocolo_envio_questionario()

        respostas_questao = dict(payload.respostas_questao)
        anexos_preparados = []
        for anexo in payload.anexos:
            anexos_preparados.append((
                anexo.codigo_resposta,
                anexo.nome_arquivo,
                anexo.mime_tipo,
                base64.b64decode(anexo.conteudo_base64),
            ))

        respostas_payload = {
            'respostas': payload.respostas,
            'respostas_personalizadas': payload.respostas_personalizadas,
            'detalhes': respostas_questao,
        }
        respostas_json = json.dumps(respostas_payload, ensure_ascii=False)
        nonce_bin, respostas_cifrado, hash_sha, key_version = criptografar_payload_json(respostas_payload)

        cursor.execute(
            "SELECT id_avaliacao FROM fornecedor_avaliacao WHERE id_usuario_fornecedor = %s",
            (payload.id_fornecedor,),
        )
        existe = cursor.fetchone()
        if existe:
            id_avaliacao = existe[0]
            cursor.execute(
                """
                UPDATE fornecedor_avaliacao
                SET score_final = %s,
                    score_ambiental = %s,
                    score_social = %s,
                    score_governanca = %s,
                    rating = %s,
                    rating_nome = %s,
                    rating_cor = %s,
                    envio_protocolo = %s,
                    avaliado_colaborador = 0,
                    data_feedback_colaborador = NULL,
                    respostas_json = %s,
                    respostas_nonce_bin = %s,
                    respostas_cifrado = %s,
                    respostas_hash_sha256 = %s,
                    respostas_key_version = %s,
                    atualizado_em = NOW()
                WHERE id_usuario_fornecedor = %s
                """,
                (
                    score_final,
                    score_e,
                    score_s,
                    score_g,
                    rating,
                    rating_nome,
                    rating_cor,
                    protocolo_envio_questionario,
                    "{}",
                    nonce_bin,
                    respostas_cifrado,
                    hash_sha,
                    key_version,
                    payload.id_fornecedor,
                ),
            )
        else:
            cursor.execute(
                """
                INSERT INTO fornecedor_avaliacao
                (id_usuario_fornecedor, score_final, score_ambiental, score_social, score_governanca, rating, rating_nome, rating_cor, envio_protocolo, avaliado_colaborador, respostas_json, respostas_nonce_bin, respostas_cifrado, respostas_hash_sha256, respostas_key_version)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    payload.id_fornecedor,
                    score_final,
                    score_e,
                    score_s,
                    score_g,
                    rating,
                    rating_nome,
                    rating_cor,
                    protocolo_envio_questionario,
                    0,
                    "{}",
                    nonce_bin,
                    respostas_cifrado,
                    hash_sha,
                    key_version,
                ),
            )
            id_avaliacao = cursor.lastrowid

        conn.commit()

        if anexos_preparados:
            detalhes = dict(respostas_payload.get('detalhes', {}))
            for codigo_resposta, nome_arquivo, mime_tipo, conteudo_bytes in anexos_preparados:
                id_anexo, hash_sha = armazenar_anexo_cofre(
                    payload.id_fornecedor,
                    id_avaliacao,
                    codigo_resposta,
                    nome_arquivo,
                    mime_tipo,
                    conteudo_bytes,
                )
                if codigo_resposta in detalhes:
                    detalhes[codigo_resposta]['arquivo_cofre_id'] = id_anexo
                    detalhes[codigo_resposta]['arquivo_hash_sha256'] = hash_sha

            respostas_payload_atualizado = {
                'respostas': payload.respostas,
                'respostas_personalizadas': payload.respostas_personalizadas,
                'detalhes': detalhes,
            }
            respostas_json_atualizado = json.dumps(respostas_payload_atualizado, ensure_ascii=False)
            nonce_upd, cifrado_upd, hash_upd, key_version_upd = criptografar_payload_json(respostas_payload_atualizado)
            cursor.execute(
                "UPDATE fornecedor_avaliacao SET respostas_json = %s, respostas_nonce_bin=%s, respostas_cifrado=%s, respostas_hash_sha256=%s, respostas_key_version=%s WHERE id_avaliacao = %s",
                ("{}", nonce_upd, cifrado_upd, hash_upd, key_version_upd, id_avaliacao),
            )
            conn.commit()

        return {"ok": True, "id_avaliacao": id_avaliacao, "protocolo_envio": protocolo_envio_questionario}
    finally:
        cursor.close()
        conn.close()


@app.post("/cofre/anexos")
def criar_anexo(payload: AnexoPayload):
    import base64

    try:
        conteudo_bytes = base64.b64decode(payload.conteudo_base64)
        id_anexo, hash_sha = armazenar_anexo_cofre(
            payload.id_usuario_fornecedor,
            payload.id_avaliacao,
            payload.codigo_resposta,
            payload.nome_arquivo,
            payload.mime_tipo,
            conteudo_bytes,
        )
        return {"id_anexo": id_anexo, "hash_sha256": hash_sha}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cofre/anexos/{id_anexo}")
def obter_anexo(id_anexo: int):
    row = obter_anexo_cofre_por_id(id_anexo)
    if not row:
        raise HTTPException(status_code=404, detail="Anexo não encontrado")

    conteudo = descriptografar_anexo(row)
    return Response(
        content=conteudo,
        media_type=row.get("mime_tipo") or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{row.get("nome_arquivo")}"'},
    )

