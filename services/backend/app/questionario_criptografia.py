import base64
import hashlib
import json
import os
from datetime import datetime

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# === SISTEMA DE REGISTRO DE CHAVES COM VERSIONAMENTO ===
# Mantém todas as versões de chaves para suportar rotação segura e descriptografia de dados legados

_KEY_REGISTRY = {}
_CURRENT_KEY_VERSION = None


def _inicializar_registro_chaves():
    """Carrega ou inicializa o registro de chaves de criptografia com versionamento.
    
    A primeira chave (v1) é carregada da env/fallback. Versões subsequentes são
    registradas via registrar_nova_chave_versao() para rotação.
    """
    global _KEY_REGISTRY, _CURRENT_KEY_VERSION
    
    if _KEY_REGISTRY:
        return
    
    # Versão 1: chave inicial (sempre existe)
    chave_v1 = _carregar_chave_questionario()
    _KEY_REGISTRY[1] = {
        'chave_bytes': chave_v1,
        'criada_em': datetime.now().isoformat(),
        'status': 'ACTIVE',
        'hash_chave': hashlib.sha256(chave_v1).hexdigest()[:16]
    }
    
    _CURRENT_KEY_VERSION = 1


def _carregar_chave_questionario():
    """Retorna uma chave AES-256 para criptografia dos payloads de questionario.

    Prioridade:
    1) QUESTIONARIO_CRYPTO_KEY em base64-urlsafe (32 bytes apos decode)
    2) Derivacao deterministica de SECRET_KEY via SHA-256 (fallback)
    """
    key_b64 = (os.getenv("QUESTIONARIO_CRYPTO_KEY") or "").strip()
    if key_b64:
        padded = key_b64 + "=" * ((4 - len(key_b64) % 4) % 4)
        key = base64.urlsafe_b64decode(padded.encode("utf-8"))
        if len(key) != 32:
            raise ValueError("QUESTIONARIO_CRYPTO_KEY deve representar 32 bytes")
        return key

    secret = (os.getenv("SECRET_KEY") or "chave_fallback_insegura").encode("utf-8")
    return hashlib.sha256(secret).digest()


def _obter_chave_versao(key_version=None):
    """Obtém a chave para uma versão específica ou versão atual."""
    _inicializar_registro_chaves()
    
    if key_version is None:
        key_version = _CURRENT_KEY_VERSION
    
    if key_version not in _KEY_REGISTRY:
        raise ValueError(f"Versao de chave {key_version} nao registrada no sistema")
    
    return _KEY_REGISTRY[key_version]['chave_bytes']


def criptografar_payload_json(payload_dict):
    """Criptografa payload JSON com versao de chave atual.
    
    Retorna tupla:
    - nonce (bytes): 12-byte nonce AES-GCM
    - cifrado (bytes): ciphertext AES-GCM
    - hash_sha (str): SHA-256 hexdigest do plaintext para integridade
    - key_version (int): versao da chave usada (para armazenar no BD)
    """
    _inicializar_registro_chaves()
    
    payload_bytes = json.dumps(payload_dict, ensure_ascii=False).encode("utf-8")
    nonce = os.urandom(12)
    chave = _obter_chave_versao(_CURRENT_KEY_VERSION)
    aesgcm = AESGCM(chave)
    cifrado = aesgcm.encrypt(nonce, payload_bytes, None)
    hash_sha = hashlib.sha256(payload_bytes).hexdigest()
    
    return nonce, cifrado, hash_sha, _CURRENT_KEY_VERSION


def descriptografar_payload_json(nonce_bin, conteudo_cifrado, key_version=None, hash_sha256=None):
    """Descriptografa payload JSON usando versao de chave apropriada.
    
    Parametros:
    - nonce_bin (bytes): 12-byte nonce
    - conteudo_cifrado (bytes): ciphertext AES-GCM
    - key_version (int): versao da chave (se None, usa versao atual)
    - hash_sha256 (str): SHA-256 para validacao de integridade (opcional)
    
    Retorna dict com payload original.
    Levanta ValueError se integridade falhar ou versao nao existir.
    """
    _inicializar_registro_chaves()
    
    if key_version is None:
        key_version = _CURRENT_KEY_VERSION
    
    chave = _obter_chave_versao(key_version)
    aesgcm = AESGCM(chave)
    payload_bytes = aesgcm.decrypt(nonce_bin, conteudo_cifrado, None)
    
    if hash_sha256:
        atual = hashlib.sha256(payload_bytes).hexdigest()
        if atual != hash_sha256:
            raise ValueError("Integridade do payload de questionario invalida")
    
    payload = json.loads(payload_bytes.decode("utf-8"))
    return payload if isinstance(payload, dict) else {}


def obter_versao_chave_atual():
    """Retorna a versao atual da chave de criptografia para novos registros."""
    _inicializar_registro_chaves()
    return _CURRENT_KEY_VERSION


def obter_status_chaves():
    """Retorna snapshot do registro de chaves (para audit/logs)."""
    _inicializar_registro_chaves()
    return {
        'versao_atual': _CURRENT_KEY_VERSION,
        'total_versoes': len(_KEY_REGISTRY),
        'chaves': {
            v: {
                'criada_em': info['criada_em'],
                'status': info['status'],
                'hash_chave': info['hash_chave'],
                'retirada_em': info.get('retirada_em', None)
            }
            for v, info in _KEY_REGISTRY.items()
        }
    }


def registrar_nova_chave_versao(nova_chave_base64=None):
    """Registra uma nova versao de chave para rotacao.
    
    Marca a versao anterior como RETIRED e ativa a nova versao.
    Para dados antigos criptografados com versoes retiradas, a descriptografia
    ainda funciona (lookup da versao apropriada).
    
    Parametro nova_chave_base64: chave em base64. Se None, gera aleatoriamente.
    
    Retorna: numero da versao registrada
    """
    global _CURRENT_KEY_VERSION
    _inicializar_registro_chaves()
    
    # Proxima versao sequencial
    proxima_versao = max(_KEY_REGISTRY.keys()) + 1
    
    # Derivar ou carregar a nova chave
    if nova_chave_base64:
        padded = nova_chave_base64 + "=" * ((4 - len(nova_chave_base64) % 4) % 4)
        chave_bytes = base64.urlsafe_b64decode(padded.encode("utf-8"))
        if len(chave_bytes) != 32:
            raise ValueError("Chave deve representar 32 bytes apos decode")
    else:
        # Gerar nova chave aleatoria
        chave_bytes = os.urandom(32)
    
    # Marcar versao anterior como RETIRED
    for ver, info in _KEY_REGISTRY.items():
        if info['status'] == 'ACTIVE':
            info['status'] = 'RETIRED'
            info['retirada_em'] = datetime.now().isoformat()
    
    # Registrar nova versao como ACTIVE
    _KEY_REGISTRY[proxima_versao] = {
        'chave_bytes': chave_bytes,
        'criada_em': datetime.now().isoformat(),
        'status': 'ACTIVE',
        'hash_chave': hashlib.sha256(chave_bytes).hexdigest()[:16]
    }
    
    _CURRENT_KEY_VERSION = proxima_versao
    return proxima_versao
