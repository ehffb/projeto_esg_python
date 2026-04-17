import bcrypt
import hashlib
import os
import jwt
from datetime import datetime, timedelta


def _env_bool(nome: str, padrao: bool = False) -> bool:
    valor = os.getenv(nome)
    if valor is None:
        return padrao
    return valor.strip().lower() in ('1', 'true', 'yes', 'sim', 'on')


def _obter_secret_key_segura() -> str:
    secret = (os.getenv("SECRET_KEY") or '').strip()
    permitir_fallback_inseguro = _env_bool('AUTH_ALLOW_INSECURE_SECRET_FALLBACK', False)
    permitir_secret_fraco = _env_bool('AUTH_ALLOW_WEAK_SECRET_KEY', False)

    if not secret:
        if permitir_fallback_inseguro:
            return 'chave_fallback_insegura'
        raise RuntimeError('SECRET_KEY nao configurada. Defina SECRET_KEY no ambiente para habilitar autenticacao segura.')

    if len(secret) < 32 and not permitir_secret_fraco:
        raise RuntimeError('SECRET_KEY muito curta. Use no minimo 32 caracteres para reduzir risco criptografico.')

    return secret

def gerar_hash_senha(senha_texto_plano):
    """Usa o BCRYPT: É lento de propósito para evitar ataques de força bruta."""
    salt = bcrypt.gensalt()
    senha_hash = bcrypt.hashpw(senha_texto_plano.encode('utf-8'), salt)
    return senha_hash.decode('utf-8')

def verificar_senha(senha_texto_plano, senha_hash_banco):
    """Compara a senha digitada com o hash salvo."""
    return bcrypt.checkpw(senha_texto_plano.encode('utf-8'), senha_hash_banco.encode('utf-8'))

def gerar_assinatura_digital(id_usuario, acao, dados):
    """
    Gera um Hash SHA-256 combinando os dados da ação com a Chave Secreta do Servidor.
    Isso prova a AUTENTICIDADE e INTEGRIDADE do Log ou do Documento.
    """
    secret = _obter_secret_key_segura()
    # Concatena tudo para criar uma string única
    conteudo = f"{id_usuario}|{acao}|{dados}|{secret}|{datetime.now().isoformat()}"
    
    # Gera o Hash SHA-256
    assinatura = hashlib.sha256(conteudo.encode('utf-8')).hexdigest()
    return assinatura


def gerar_token_jwt(id_usuario: int, email: str, tipo: str, expira_em_horas: int = 24) -> str:
    """
    Gera um JWT token para autenticação do usuário.
    
    Args:
        id_usuario: ID do usuário
        email: Email do usuário
        tipo: Tipo de usuário ('COLAB' ou 'FORNECEDOR')
        expira_em_horas: Tempo de expiração em horas (padrão 24)
    
    Returns:
        Token JWT codificado
    """
    secret = _obter_secret_key_segura()
    payload = {
        "id_usuario": id_usuario,
        "email": email,
        "tipo": tipo,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=expira_em_horas),
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token


def decodificar_token_jwt(token: str):
    secret = _obter_secret_key_segura()
    return jwt.decode(token, secret, algorithms=["HS256"])
