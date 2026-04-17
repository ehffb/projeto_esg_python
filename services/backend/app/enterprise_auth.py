import ssl
import subprocess
from urllib.parse import urlparse

from ldap3 import ALL, SIMPLE, SUBTREE, Connection, Server, Tls
from ldap3.core.exceptions import LDAPException

from config import AUTH_CONFIG


def auth_mode():
    return AUTH_CONFIG.get('mode', 'local')


def enterprise_auth_enabled():
    return auth_mode() in ('ldap', 'kerberos', 'ldap_kerberos')


def _server_from_url(url, default_use_ssl=False):
    host = (url or '').strip()
    if not host:
        raise ValueError('LDAP_SERVER não configurado')

    parsed = urlparse(host if '://' in host else f"ldap://{host}")
    hostname = parsed.hostname or host
    port = parsed.port
    scheme = parsed.scheme.lower()
    if scheme == 'ldaps':
        use_ssl = True
    elif scheme == 'ldap':
        use_ssl = False
    else:
        use_ssl = default_use_ssl or AUTH_CONFIG.get('ldap_use_ssl', False)

    tls = None
    if use_ssl:
        tls = Tls(validate=ssl.CERT_NONE if not AUTH_CONFIG.get('ldap_verify_tls', False) else ssl.CERT_REQUIRED)

    return Server(
        hostname,
        port=port,
        get_info=ALL,
        connect_timeout=AUTH_CONFIG.get('ldap_timeout', 10),
        use_ssl=use_ssl,
        tls=tls,
    )


def _get_server():
    return _server_from_url(AUTH_CONFIG.get('ldap_server', ''))


def _get_fallback_server():
    if not AUTH_CONFIG.get('ldap_allow_fallback', True):
        return None

    fallback_url = (AUTH_CONFIG.get('ldap_fallback_server') or '').strip()
    if fallback_url:
        return _server_from_url(fallback_url, default_use_ssl=False)

    primary = (AUTH_CONFIG.get('ldap_server') or '').strip()
    if not primary:
        return None

    parsed = urlparse(primary if '://' in primary else f"ldap://{primary}")
    if parsed.scheme.lower() != 'ldaps':
        return None

    hostname = parsed.hostname or 'localhost'
    fallback = f'ldap://{hostname}:389'
    return _server_from_url(fallback, default_use_ssl=False)


def _find_user_dn(service_conn, username):
    base_dn = (AUTH_CONFIG.get('ldap_base_dn') or '').strip()
    user_filter = (AUTH_CONFIG.get('ldap_user_filter') or '(mail={username})').strip()

    if not base_dn:
        raise ValueError('LDAP_BASE_DN não configurado')

    search_filter = user_filter.format(username=username)
    service_conn.search(
        search_base=base_dn,
        search_filter=search_filter,
        search_scope=SUBTREE,
        attributes=['distinguishedName', 'mail', 'displayName', 'cn'],
    )
    if not service_conn.entries:
        return None
    return service_conn.entries[0].entry_dn


def _try_direct_bind(server, username, password):
    candidates = []
    user_dn_template = (AUTH_CONFIG.get('ldap_user_dn_template') or '').strip()
    upn_suffix = (AUTH_CONFIG.get('ldap_upn_suffix') or '').strip()

    if user_dn_template:
        candidates.append(user_dn_template.format(username=username))

    if upn_suffix and '@' not in username:
        candidates.append(f"{username}@{upn_suffix}")

    candidates.append(username)

    for candidate in candidates:
        try:
            conn = Connection(server, user=candidate, password=password, authentication=SIMPLE, auto_bind=True)
            conn.unbind()
            return True
        except LDAPException:
            continue
    return False


def _authenticate_ldap(server, username, password):
    bind_dn = (AUTH_CONFIG.get('ldap_bind_dn') or '').strip()
    bind_password = (AUTH_CONFIG.get('ldap_bind_password') or '').strip()

    if bind_dn and bind_password:
        service_conn = Connection(server, user=bind_dn, password=bind_password, authentication=SIMPLE, auto_bind=True)
        user_dn = _find_user_dn(service_conn, username)
        service_conn.unbind()

        if not user_dn:
            return False, 'Usuário não encontrado no diretório corporativo.'

        user_conn = Connection(server, user=user_dn, password=password, authentication=SIMPLE, auto_bind=True)
        user_conn.unbind()
        return True, 'Autenticação LDAP concluída.'

    if _try_direct_bind(server, username, password):
        return True, 'Autenticação LDAP concluída.'

    return False, 'Credenciais corporativas inválidas.'


def _authenticate_kerberos(username, password):
    principal_template = AUTH_CONFIG.get('kerberos_principal_template', '{username}')
    kerberos_username = _build_kerberos_username(username)
    principal = principal_template.format(username=kerberos_username)
    container = (AUTH_CONFIG.get('kerberos_client_container') or 'esg_kerberos_client').strip()
    return _kinit_and_validate_tgt(container, principal, password)


def _build_kerberos_username(username):
    user = (username or '').strip().lower()
    if '@' in user:
        local, domain = user.split('@', 1)
        domain_token = domain.split('.', 1)[0]
        return f'{local}.{domain_token}'.replace('-', '_')
    return user.replace('-', '_')


def _kinit_and_validate_tgt(container, principal, password):
    cmd = [
        'docker',
        'exec',
        container,
        'sh',
        '-lc',
        'kdestroy >/dev/null 2>&1 || true',
    ]
    subprocess.run(cmd, capture_output=True, text=True)

    if not password:
        return False, 'Senha Kerberos não informada para autenticação.'

    kinit_cmd = [
        'docker',
        'exec',
        '-e',
        f'KRB_PASSWORD={password}',
        container,
        'sh',
        '-lc',
        f"printf '%s\\n' \"$KRB_PASSWORD\" | kinit {principal} >/dev/null 2>&1 && klist",
    ]
    result = subprocess.run(kinit_cmd, capture_output=True, text=True)
    if result.returncode != 0 or 'krbtgt/' not in result.stdout:
        return False, 'Falha na autenticação Kerberos.'
    return True, 'Autenticação Kerberos concluída com TGT válido.'


def _load_ldap_profile(server, username):
    bind_dn = (AUTH_CONFIG.get('ldap_bind_dn') or '').strip()
    bind_password = (AUTH_CONFIG.get('ldap_bind_password') or '').strip()

    if not bind_dn or not bind_password:
        return False, 'LDAP bind técnico não configurado para consulta de perfil.'

    service_conn = Connection(server, user=bind_dn, password=bind_password, authentication=SIMPLE, auto_bind=True)
    user_dn = _find_user_dn(service_conn, username)
    service_conn.unbind()
    if not user_dn:
        return False, 'Usuário não encontrado no LDAP após autenticação Kerberos.'
    return True, 'Perfil LDAP carregado.'


def authenticate_enterprise_user(username, password):
    """Autentica identidade no LDAP/Kerberos.

    Retorna (ok, mensagem).
    """
    username = (username or '').strip()
    password = (password or '').strip()

    if not username or not password:
        return False, 'Informe usuário e senha.'

    mode = auth_mode()
    if mode == 'local':
        return False, 'Autenticação corporativa desabilitada.'

    def _authenticate_with_server(server):
        if mode == 'kerberos':
            return _authenticate_kerberos(username, password)

        if mode == 'ldap':
            return _authenticate_ldap(server, username, password)

        if mode == 'ldap_kerberos':
            kerberos_ok, kerberos_msg = _authenticate_kerberos(username, password)
            if not kerberos_ok:
                return False, kerberos_msg
            ldap_ok, ldap_msg = _load_ldap_profile(server, username)
            if not ldap_ok:
                return False, ldap_msg
            return True, 'Kerberos + LDAP concluídos com sucesso.'

        return False, 'Modo de autenticação corporativa inválido.'

    try:
        server = _get_server()
        return _authenticate_with_server(server)
    except LDAPException as primary_error:
        fallback_server = _get_fallback_server()
        if not fallback_server:
            return False, 'Falha na autenticação corporativa. Verifique suas credenciais ou contate o administrador.'

        try:
            return _authenticate_with_server(fallback_server)
        except LDAPException:
            return False, 'Falha na autenticação corporativa. Verifique suas credenciais ou contate o administrador.'

    except ValueError as conf_err:
        return False, f'Configuração LDAP inválida: {conf_err}'
    except Exception as e:
        return False, f'Erro de autenticação corporativa: {e}'

