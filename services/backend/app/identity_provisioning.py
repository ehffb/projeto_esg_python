import base64
import hashlib
import os
import re
import subprocess
import ssl
from urllib.parse import urlparse
from dataclasses import dataclass

from ldap3 import ALL, Connection, MODIFY_REPLACE, SIMPLE, Server, Tls
from ldap3.core.exceptions import LDAPException

from config import AUTH_CONFIG


@dataclass
class ProvisioningResult:
    ok: bool
    ldap_dn: str | None = None
    kerberos_principal: str | None = None
    detail: str = ''


def _normalizar_uid(valor: str) -> str:
    texto = (valor or '').strip().lower()
    if '@' in texto:
        texto = texto.split('@', 1)[0]
    texto = re.sub(r'[^a-z0-9._-]+', '.', texto)
    texto = re.sub(r'\.+', '.', texto).strip('.-_')
    return texto or 'usuario'


def _dominio_token(email: str) -> str:
    texto = (email or '').strip().lower()
    if '@' not in texto:
        return 'local'
    dominio = texto.split('@', 1)[1]
    return re.sub(r'[^a-z0-9]+', '.', dominio.split('.', 1)[0]).strip('.').replace('-', '_') or 'local'


def _principal_kerberos(email: str) -> str:
    template = (AUTH_CONFIG.get('kerberos_principal_template') or '{username}').strip()
    usuario = f"{_normalizar_uid(email)}.{_dominio_token(email)}"
    return template.format(username=usuario, email=email.strip().lower(), uid=_normalizar_uid(email))


def _ldap_dn(email: str, base_dn: str) -> str:
    template = (AUTH_CONFIG.get('ldap_user_dn_template') or '').strip()
    uid = _normalizar_uid(email)
    if template:
        return template.format(username=uid, uid=uid, email=email.strip().lower(), base_dn=base_dn)
    return f"uid={uid},ou=People,{base_dn}"


def _senha_ssha(senha_texto_plano: str) -> str:
    salt = os.urandom(8)
    digest = hashlib.sha1(senha_texto_plano.encode('utf-8') + salt).digest() + salt
    return '{SSHA}' + base64.b64encode(digest).decode('utf-8')


def _ldap_server():
    servidor = (AUTH_CONFIG.get('ldap_server') or '').strip()
    if not servidor:
        raise ValueError('LDAP_SERVER não configurado para provisionamento corporativo')

    parsed = urlparse(servidor if '://' in servidor else f'ldap://{servidor}')
    hostname = parsed.hostname or servidor
    port = parsed.port
    scheme = parsed.scheme.lower()
    use_ssl = scheme == 'ldaps' or bool(AUTH_CONFIG.get('ldap_use_ssl', False))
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


def _ldap_fallback_server():
    if not AUTH_CONFIG.get('ldap_allow_fallback', True):
        return None

    fallback_url = (AUTH_CONFIG.get('ldap_fallback_server') or '').strip()
    if fallback_url:
        parsed = urlparse(fallback_url if '://' in fallback_url else f'ldap://{fallback_url}')
        hostname = parsed.hostname or fallback_url
        return Server(
            hostname,
            port=parsed.port,
            get_info=ALL,
            connect_timeout=AUTH_CONFIG.get('ldap_timeout', 10),
            use_ssl=False,
        )

    primary = (AUTH_CONFIG.get('ldap_server') or '').strip()
    if not primary:
        return None

    parsed = urlparse(primary if '://' in primary else f'ldap://{primary}')
    if parsed.scheme.lower() != 'ldaps':
        return None

    hostname = parsed.hostname or 'localhost'
    return Server(
        hostname,
        port=389,
        get_info=ALL,
        connect_timeout=AUTH_CONFIG.get('ldap_timeout', 10),
        use_ssl=False,
    )


def server_use_ssl(url: str) -> bool:
    return str(url or '').lower().startswith('ldaps://') or bool(AUTH_CONFIG.get('ldap_use_ssl', False))


def _conectar_ldap_admin():
    bind_dn = (AUTH_CONFIG.get('ldap_bind_dn') or '').strip()
    bind_password = (AUTH_CONFIG.get('ldap_bind_password') or '').strip()
    base_dn = (AUTH_CONFIG.get('ldap_base_dn') or '').strip()

    if not bind_dn or not bind_password or not base_dn:
        raise ValueError('LDAP bind técnico ou base DN não configurados para provisionamento')

    servidores = [_ldap_server()]
    fallback = _ldap_fallback_server()
    if fallback:
        servidores.append(fallback)

    ultimo_erro = None
    for server in servidores:
        try:
            conn = Connection(server, user=bind_dn, password=bind_password, authentication=SIMPLE, auto_bind=True)
            return conn, base_dn
        except Exception as exc:
            ultimo_erro = exc

    raise ValueError(f'Falha ao conectar no LDAP corporativo: {ultimo_erro}')


def _build_ldap_attributes(nome: str, email: str, senha: str, tipo_usuario: str):
    nome = (nome or '').strip()
    email = (email or '').strip().lower()
    uid = _normalizar_uid(email)
    sn = nome.split()[-1] if nome.split() else uid
    return {
        'objectClass': ['inetOrgPerson', 'organizationalPerson', 'person', 'top'],
        'uid': uid,
        'cn': nome or uid,
        'sn': sn,
        'mail': email,
        'userPassword': _senha_ssha(senha),
        'description': f'Provisionado pela plataforma ESG ({tipo_usuario})',
    }


def _executar_kadmin(principal: str, senha: str, comando: str):
    container = (AUTH_CONFIG.get('kerberos_admin_container') or 'esg_kdc').strip()
    if not container:
        raise ValueError('KERBEROS_ADMIN_CONTAINER não configurado')

    env = [
        'docker', 'exec',
        '-e', f'KRB_PRINCIPAL={principal}',
        '-e', f'KRB_PASSWORD={senha}',
        container,
        'sh', '-lc',
        comando,
    ]
    result = subprocess.run(env, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or 'Falha no kadmin.local').strip())


def _provisionar_principal_kerberos(principal: str, senha: str):
    lookup = subprocess.run(
        ['docker', 'exec', (AUTH_CONFIG.get('kerberos_admin_container') or 'esg_kdc').strip(), 'sh', '-lc', f'kadmin.local -q "getprinc {principal}" >/dev/null 2>&1'],
        capture_output=True,
        text=True,
    )
    exists = lookup.returncode == 0

    if exists:
        comando = 'printf "cpw -pw %s %s\nquit\n" "$KRB_PASSWORD" "$KRB_PRINCIPAL" | kadmin.local'
    else:
        comando = 'printf "addprinc -pw %s %s\nquit\n" "$KRB_PASSWORD" "$KRB_PRINCIPAL" | kadmin.local'

    _executar_kadmin(principal, senha, comando)


def _remover_principal_kerberos(principal: str):
    container = (AUTH_CONFIG.get('kerberos_admin_container') or 'esg_kdc').strip()
    if not container:
        return
    subprocess.run(
        ['docker', 'exec', container, 'sh', '-lc', f'printf "delprinc -force {principal}\nquit\n" | kadmin.local >/dev/null 2>&1 || true'],
        capture_output=True,
        text=True,
    )


def provisionar_identidade_corporativa(nome: str, email: str, senha_temporaria: str, tipo_usuario: str) -> ProvisioningResult:
    if AUTH_CONFIG.get('mode', 'local').strip().lower() == 'local':
        return ProvisioningResult(ok=True, detail='Provisionamento corporativo desativado no modo local.')

    conn = None
    try:
        conn, base_dn = _conectar_ldap_admin()
        email = (email or '').strip().lower()
        dn = _ldap_dn(email, base_dn)
        principal = _principal_kerberos(email)
        attrs = _build_ldap_attributes(nome, email, senha_temporaria, tipo_usuario)

        ldap_ok = conn.add(dn, attributes=attrs)
        if not ldap_ok:
            resultado = conn.result or {}
            if int(resultado.get('result', 1)) == 68:
                ldap_ok = conn.modify(dn, {
                    'cn': [(MODIFY_REPLACE, [attrs['cn']])],
                    'sn': [(MODIFY_REPLACE, [attrs['sn']])],
                    'mail': [(MODIFY_REPLACE, [attrs['mail']])],
                    'userPassword': [(MODIFY_REPLACE, [attrs['userPassword']])],
                    'description': [(MODIFY_REPLACE, [attrs['description']])],
                })
            if not ldap_ok:
                raise RuntimeError((conn.result or {}).get('message') or 'Falha ao gravar entrada LDAP')

        _provisionar_principal_kerberos(principal, senha_temporaria)

        return ProvisioningResult(ok=True, ldap_dn=dn, kerberos_principal=principal, detail='Identidade corporativa provisionada com sucesso.')
    except Exception as exc:
        try:
            if conn:
                conn.unbind()
        except Exception:
            pass
        try:
            if 'dn' in locals() and locals().get('dn'):
                remover_entrada_ldap(locals().get('dn'))
        except Exception:
            pass
        try:
            if 'principal' in locals() and locals().get('principal'):
                _remover_principal_kerberos(locals().get('principal'))
        except Exception:
            pass
        return ProvisioningResult(ok=False, detail=str(exc))
    finally:
        if conn:
            try:
                conn.unbind()
            except Exception:
                pass


def remover_entrada_ldap(dn: str):
    conn, _ = _conectar_ldap_admin()
    try:
        if not conn.delete(dn):
            resultado = conn.result or {}
            if int(resultado.get('result', 1)) not in (0, 32):
                raise RuntimeError((resultado.get('message') or 'Falha ao remover entrada LDAP'))
    finally:
        conn.unbind()


def revogar_identidade_corporativa(email: str, ldap_dn: str | None = None, kerberos_principal: str | None = None):
    try:
        if ldap_dn:
            remover_entrada_ldap(ldap_dn)
    except Exception:
        pass
    try:
        principal = kerberos_principal or _principal_kerberos(email)
        _remover_principal_kerberos(principal)
    except Exception:
        pass