import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode

import jwt
import requests

from config import OAUTH_CONFIG


def oauth_enabled():
    return OAUTH_CONFIG.get('enabled', False)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip('=')


def _code_verifier() -> str:
    return _b64url(secrets.token_bytes(48))


def _code_challenge(verifier: str) -> str:
    return _b64url(hashlib.sha256(verifier.encode('ascii')).digest())


def _fetch_metadata():
    metadata_url = OAUTH_CONFIG.get('metadata_url')
    issuer = OAUTH_CONFIG.get('issuer')

    if metadata_url:
        url = metadata_url
    elif issuer:
        url = issuer.rstrip('/') + '/.well-known/openid-configuration'
    else:
        raise ValueError('OAUTH_ISSUER ou OAUTH_METADATA_URL não configurado.')

    response = requests.get(url, timeout=10, verify=OAUTH_CONFIG.get('validate_tls', True))
    response.raise_for_status()
    return response.json()


def begin_oauth_login(session_state, login_type):
    if not oauth_enabled():
        raise ValueError('OAuth desabilitado.')

    metadata = _fetch_metadata()
    auth_endpoint = metadata.get('authorization_endpoint')
    if not auth_endpoint:
        raise ValueError('authorization_endpoint não encontrado no metadata OIDC.')

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = _code_verifier() if OAUTH_CONFIG.get('require_pkce', True) else None

    session_state['oauth_state'] = state
    session_state['oauth_nonce'] = nonce
    session_state['oauth_login_type'] = login_type
    session_state['oauth_code_verifier'] = verifier
    session_state['oauth_started_at'] = int(time.time())

    params = {
        'response_type': OAUTH_CONFIG.get('response_type', 'code'),
        'client_id': OAUTH_CONFIG.get('client_id'),
        'redirect_uri': OAUTH_CONFIG.get('redirect_uri'),
        'scope': OAUTH_CONFIG.get('scope', 'openid profile email'),
        'state': state,
        'nonce': nonce,
    }

    if verifier:
        params['code_challenge'] = _code_challenge(verifier)
        params['code_challenge_method'] = 'S256'

    return f"{auth_endpoint}?{urlencode(params)}"


def _exchange_code_for_tokens(code, verifier):
    metadata = _fetch_metadata()
    token_endpoint = metadata.get('token_endpoint')
    if not token_endpoint:
        raise ValueError('token_endpoint não encontrado no metadata OIDC.')

    payload = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': OAUTH_CONFIG.get('redirect_uri'),
        'client_id': OAUTH_CONFIG.get('client_id'),
    }

    client_secret = OAUTH_CONFIG.get('client_secret')
    if client_secret:
        payload['client_secret'] = client_secret

    if verifier:
        payload['code_verifier'] = verifier

    response = requests.post(
        token_endpoint,
        data=payload,
        timeout=10,
        verify=OAUTH_CONFIG.get('validate_tls', True),
    )
    response.raise_for_status()
    return response.json(), metadata


def _validate_id_token(id_token, metadata, expected_nonce):
    jwks_uri = metadata.get('jwks_uri')
    if not jwks_uri:
        raise ValueError('jwks_uri não encontrado no metadata OIDC.')

    jwk_client = jwt.PyJWKClient(jwks_uri)
    signing_key = jwk_client.get_signing_key_from_jwt(id_token)

    expected_aud = OAUTH_CONFIG.get('expected_audience') or OAUTH_CONFIG.get('client_id')
    issuer = metadata.get('issuer') or OAUTH_CONFIG.get('issuer')

    payload = jwt.decode(
        id_token,
        signing_key.key,
        algorithms=['RS256', 'RS384', 'RS512', 'ES256', 'ES384', 'ES512'],
        audience=expected_aud,
        issuer=issuer,
        options={'require': ['exp', 'iat', 'iss', 'aud']},
    )

    if payload.get('nonce') != expected_nonce:
        raise ValueError('Nonce inválido no ID Token.')

    if OAUTH_CONFIG.get('force_email_verified', True):
        if payload.get('email_verified') is False:
            raise ValueError('E-mail não verificado no provedor OAuth.')

    email = (payload.get('email') or '').strip().lower()
    if not email:
        raise ValueError('Claim email ausente no ID Token.')

    return {
        'email': email,
        'claims': payload,
    }


def finish_oauth_login(session_state, code, state):
    saved_state = session_state.get('oauth_state')
    if not saved_state or saved_state != state:
        raise ValueError('State inválido no retorno OAuth.')

    started_at = int(session_state.get('oauth_started_at') or 0)
    if started_at and int(time.time()) - started_at > 300:
        raise ValueError('Fluxo OAuth expirado. Inicie o login novamente.')

    verifier = session_state.get('oauth_code_verifier')
    nonce = session_state.get('oauth_nonce')

    token_response, metadata = _exchange_code_for_tokens(code, verifier)
    id_token = token_response.get('id_token')
    if not id_token:
        raise ValueError('id_token ausente na resposta OAuth.')

    identity = _validate_id_token(id_token, metadata, nonce)

    # Limpeza de segredos temporários da sessão
    for key in ['oauth_state', 'oauth_nonce', 'oauth_code_verifier', 'oauth_started_at']:
        session_state.pop(key, None)

    return identity

