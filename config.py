# config.py - Configurações do sistema ESG
import os
from dotenv import load_dotenv

# Carregar variáveis do arquivo .env
load_dotenv()

# Configurações de Email para MFA
SMTP_CONFIG = {
    'server': 'smtp.gmail.com',
    'port': 587,
    'username': os.getenv('SMTP_USERNAME', 'seu_email@gmail.com'),  # Substitua pelo seu email
    'password': os.getenv('SMTP_PASSWORD', 'sua_senha_app')  # Substitua pela senha do app
}

# Configurações do Banco de Dados
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),  # Ajuste para o usuário MySQL correto
    'password': os.getenv('DB_PASSWORD', ''),  # Defina DB_PASSWORD no .env (nunca comitar senha real)
    'database': os.getenv('DB_DATABASE', os.getenv('DB_NAME', 'esg_platform')),
    'ssl_mode': os.getenv('DB_SSL_MODE', 'disabled').strip().lower(),
    'ssl_ca': os.getenv('DB_SSL_CA', '').strip(),
    'ssl_cert': os.getenv('DB_SSL_CERT', '').strip(),
    'ssl_key': os.getenv('DB_SSL_KEY', '').strip(),
    'ssl_verify_cert': os.getenv('DB_SSL_VERIFY_CERT', 'false').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'ssl_verify_identity': os.getenv('DB_SSL_VERIFY_IDENTITY', 'false').strip().lower() in ('1', 'true', 'yes', 'sim'),
}

# Configurações de autenticação corporativa
# AUTH_MODE: local | ldap | kerberos | ldap_kerberos
AUTH_CONFIG = {
    'mode': os.getenv('AUTH_MODE', 'local').strip().lower(),
    'ldap_server': os.getenv('LDAP_SERVER', ''),
    'ldap_fallback_server': os.getenv('LDAP_FALLBACK_SERVER', ''),
    'ldap_allow_fallback': os.getenv('LDAP_ALLOW_FALLBACK', 'true').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'ldap_use_ssl': os.getenv('LDAP_USE_SSL', 'false').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'ldap_verify_tls': os.getenv('LDAP_VERIFY_TLS', 'false').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'ldap_base_dn': os.getenv('LDAP_BASE_DN', ''),
    'ldap_user_filter': os.getenv('LDAP_USER_FILTER', '(mail={username})'),
    'ldap_bind_dn': os.getenv('LDAP_BIND_DN', ''),
    'ldap_bind_password': os.getenv('LDAP_BIND_PASSWORD', ''),
    'ldap_user_dn_template': os.getenv('LDAP_USER_DN_TEMPLATE', ''),
    'ldap_upn_suffix': os.getenv('LDAP_UPN_SUFFIX', ''),
    'ldap_timeout': int(os.getenv('LDAP_TIMEOUT', '10')),
    'kerberos_principal_template': os.getenv('KERBEROS_PRINCIPAL_TEMPLATE', '{username}'),
    'kerberos_client_container': os.getenv('KERBEROS_CLIENT_CONTAINER', 'esg_kerberos_client').strip(),
    'kerberos_admin_container': os.getenv('KERBEROS_ADMIN_CONTAINER', 'esg_kdc').strip(),
}

# Configurações OAuth/OIDC (SSO corporativo)
OAUTH_CONFIG = {
    'enabled': os.getenv('OAUTH_ENABLED', 'false').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'issuer': os.getenv('OAUTH_ISSUER', '').strip(),
    'client_id': os.getenv('OAUTH_CLIENT_ID', '').strip(),
    'client_secret': os.getenv('OAUTH_CLIENT_SECRET', '').strip(),
    'redirect_uri': os.getenv('OAUTH_REDIRECT_URI', 'https://localhost:8501').strip(),
    'scope': os.getenv('OAUTH_SCOPE', 'openid profile email').strip(),
    'response_type': os.getenv('OAUTH_RESPONSE_TYPE', 'code').strip(),
    'require_pkce': os.getenv('OAUTH_REQUIRE_PKCE', 'true').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'validate_tls': os.getenv('OAUTH_VALIDATE_TLS', 'true').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'expected_audience': os.getenv('OAUTH_EXPECTED_AUDIENCE', '').strip(),
    'force_email_verified': os.getenv('OAUTH_FORCE_EMAIL_VERIFIED', 'true').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'require_local_user': os.getenv('OAUTH_REQUIRE_LOCAL_USER', 'true').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'trust_idp_mfa': os.getenv('OAUTH_TRUST_IDP_MFA', 'true').strip().lower() in ('1', 'true', 'yes', 'sim'),
    'metadata_url': os.getenv('OAUTH_METADATA_URL', '').strip(),
}

# Configurações Gerais
APP_CONFIG = {
    'name': 'Edenred - Portal ESG',
    'version': '1.0.0',
    'company': 'Edenred Brasil',
    'api_base_url': os.getenv('API_BASE_URL', 'http://127.0.0.1:8000').rstrip('/'),
}

# =====================================================================
# POLÍTICA DE ROTAÇÃO DE CHAVES PARA CRIPTOGRAFIA
# =====================================================================
# Suporta versionamento de chaves com rastreamento completo.
# Todas as chaves são mantidas para descriptografia de dados legados.
# Apenas a versão ATUAL é usada para novas criptografias.
# =====================================================================
KEY_ROTATION_POLICY = {
    # Frequência de rotação de chaves (em dias)
    # Recomendado: 90 dias para PROD, 30 dias para HIGH-RISK
    'rotation_interval_days': int(os.getenv('KEY_ROTATION_INTERVAL_DAYS', '90')),
    
    # Período de retenção de chaves retiradas (em dias)
    # Mínimo legal: 2080 dias (7 anos para compliance GDPR/SOC2)
    # Após este período, chaves RETIRED podem ser deletadas com auditoria
    'retired_key_retention_days': int(os.getenv('KEY_RETIRED_RETENTION_DAYS', '2080')),
    
    # Alertar quando faltam N dias para próxima rotação
    'alert_threshold_days': int(os.getenv('KEY_ROTATION_ALERT_THRESHOLD_DAYS', '14')),
    
    # Aplicações que usam key versioning (todas suportam versionamento automático)
    'versioned_crypto_modules': [
        'questionario_criptografia',  # Respostas de questionários ESG
    ],
    
    # Nota: cofre_criptografia (anexos) usa RSA-3072 + AES-GCM sem versionamento por hora
    # Será adicionado em futuro upgrade se necessário para compliance adicional
}

# =====================================================================
# CHAVES DE CRIPTOGRAFIA
# =====================================================================
# QUESTIONARIO_CRYPTO_KEY: Chave ROOT para questiosários (base64-urlsafe, 32 bytes = 44 chars)
# Se não definida, usa derivação determinística de SECRET_KEY (MENOS SEGURO - apenas fallback)
# 
# Para gerar chave segura em Python:
#   import secrets, base64
#   chave = secrets.token_bytes(32)
#   print(base64.urlsafe_b64encode(chave).decode())
#
# Exportar: export QUESTIONARIO_CRYPTO_KEY="<valor_base64_aqui>"
# =====================================================================
QUESTIONARIO_CRYPTO_KEY = os.getenv('QUESTIONARIO_CRYPTO_KEY', '').strip()

# =====================================================================
# SEGURANÇA GERAL
# =====================================================================
SECRET_KEY = os.getenv('SECRET_KEY', 'sua_chave_secreta_muito_longa_e_aleatoria_aqui')
