from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

PROJECT_ROOT = Path(r"C:\Users\eduardoecamila\Desktop\projeto_esg_python")
CERT_DIR = PROJECT_ROOT / "certs"
CRT_PATH = CERT_DIR / "frontend.crt"
KEY_PATH = CERT_DIR / "frontend.key"
LDAP_CA_CRT_PATH = CERT_DIR / "ldap-ca.crt"
LDAP_CA_KEY_PATH = CERT_DIR / "ldap-ca.key"
LDAP_CRT_PATH = CERT_DIR / "ldap.crt"
LDAP_KEY_PATH = CERT_DIR / "ldap.key"


def _build_ca_certificate(common_name: str) -> tuple[bytes, bytes]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "BR"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "SP"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "Sao Paulo"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Edenred ESG CA"),
            x509.NameAttribute(NameOID.COMMON_NAME, common_name),
        ]
    )

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc) - timedelta(days=1))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True, key_cert_sign=True, key_agreement=False, content_commitment=False, data_encipherment=False, encipher_only=False, decipher_only=False, crl_sign=True), critical=True)
        .sign(key, hashes.SHA256())
    )

    private_key = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    certificate = cert.public_bytes(serialization.Encoding.PEM)
    return certificate, private_key


def _build_certificate(
    common_name: str,
    san_names: list[str],
    issuer_cert: x509.Certificate | None = None,
    issuer_key=None,
) -> tuple[bytes, bytes]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "BR"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "SP"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "Sao Paulo"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Edenred ESG"),
            x509.NameAttribute(NameOID.COMMON_NAME, common_name),
        ]
    )

    cert_builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc) - timedelta(days=1))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=825))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName(name) if not name.replace('.', '').isdigit() else x509.IPAddress(__import__('ipaddress').ip_address(name))
                    for name in san_names
                ]
            ),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
    )

    issuer_name = issuer_cert.subject if issuer_cert else subject
    signing_key = issuer_key if issuer_key is not None else key
    cert = cert_builder.issuer_name(issuer_name).sign(signing_key, hashes.SHA256())

    private_key = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    certificate = cert.public_bytes(serialization.Encoding.PEM)
    return certificate, private_key


def main() -> None:
    CERT_DIR.mkdir(parents=True, exist_ok=True)

    ca_certificate, ca_private_key = _build_ca_certificate("Edenred Local CA")
    LDAP_CA_CRT_PATH.write_bytes(ca_certificate)
    LDAP_CA_KEY_PATH.write_bytes(ca_private_key)
    (CERT_DIR / "ca.crt").write_bytes(ca_certificate)

    issuer_cert = x509.load_pem_x509_certificate(ca_certificate)
    issuer_key = serialization.load_pem_private_key(ca_private_key, password=None)

    certificate, private_key = _build_certificate(
        "localhost",
        ["localhost", "127.0.0.1"],
        issuer_cert,
        issuer_key,
    )
    CRT_PATH.write_bytes(certificate)
    KEY_PATH.write_bytes(private_key)
    print(f"Certificado HTTPS gerado em: {CRT_PATH}")
    print(f"Chave privada gerada em: {KEY_PATH}")

    certificate, private_key = _build_certificate(
        "ldap.suaempresa.local",
        ["ldap.suaempresa.local", "localhost", "127.0.0.1"],
        issuer_cert,
        issuer_key,
    )
    LDAP_CRT_PATH.write_bytes(certificate)
    LDAP_KEY_PATH.write_bytes(private_key)
    print(f"Certificado LDAP gerado em: {LDAP_CRT_PATH}")
    print(f"Chave privada LDAP gerada em: {LDAP_KEY_PATH}")


if __name__ == "__main__":
    main()
