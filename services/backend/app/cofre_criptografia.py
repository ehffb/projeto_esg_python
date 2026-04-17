import hashlib
import os
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from services.backend.app.db import get_db_connection


ROOT_DIR = Path(__file__).resolve().parent.parent
COFRE_DIR = ROOT_DIR / "certs"
PRIVATE_KEY_PATH = COFRE_DIR / "cofre_private_key.pem"
PUBLIC_KEY_PATH = COFRE_DIR / "cofre_public_key.pem"


def _garantir_diretorio_cofre():
    COFRE_DIR.mkdir(parents=True, exist_ok=True)


def garantir_chaves_cofre():
    """Gera ou carrega o par de chaves RSA usado para proteger os anexos."""
    _garantir_diretorio_cofre()

    if PRIVATE_KEY_PATH.exists() and PUBLIC_KEY_PATH.exists():
        return carregar_chave_privada_cofre(), carregar_chave_publica_cofre()

    chave_privada = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    chave_publica = chave_privada.public_key()

    PRIVATE_KEY_PATH.write_bytes(
        chave_privada.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    PUBLIC_KEY_PATH.write_bytes(
        chave_publica.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )

    return chave_privada, chave_publica


def carregar_chave_privada_cofre():
    _garantir_diretorio_cofre()
    if not PRIVATE_KEY_PATH.exists():
        garantir_chaves_cofre()

    return serialization.load_pem_private_key(PRIVATE_KEY_PATH.read_bytes(), password=None)


def carregar_chave_publica_cofre():
    _garantir_diretorio_cofre()
    if not PUBLIC_KEY_PATH.exists():
        garantir_chaves_cofre()

    return serialization.load_pem_public_key(PUBLIC_KEY_PATH.read_bytes())


def _criptografar_bytes(conteudo_bytes):
    chave_publica = carregar_chave_publica_cofre()
    chave_simetrica = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)

    aesgcm = AESGCM(chave_simetrica)
    conteudo_cifrado = aesgcm.encrypt(nonce, conteudo_bytes, None)
    chave_cifrada = chave_publica.encrypt(
        chave_simetrica,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    assinatura_hash = hashlib.sha256(conteudo_bytes).hexdigest()
    return nonce, chave_cifrada, conteudo_cifrado, assinatura_hash


def descriptografar_anexo(cofre_row):
    """Recupera o anexo criptografado armazenado no cofre."""
    chave_privada = carregar_chave_privada_cofre()
    chave_simetrica = chave_privada.decrypt(
        cofre_row['chave_cifrada'],
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    aesgcm = AESGCM(chave_simetrica)
    return aesgcm.decrypt(cofre_row['nonce_bin'], cofre_row['conteudo_cifrado'], None)


def garantir_tabela_cofre(cursor):
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS Cofre_Anexo_Fornecedor (
            id_anexo INT AUTO_INCREMENT PRIMARY KEY,
            id_usuario_fornecedor INT NOT NULL,
            id_avaliacao INT NULL,
            codigo_resposta VARCHAR(10) NOT NULL,
            nome_arquivo VARCHAR(255) NOT NULL,
            mime_tipo VARCHAR(120) NOT NULL,
            hash_sha256 CHAR(64) NOT NULL,
            nonce_bin VARBINARY(12) NOT NULL,
            chave_cifrada LONGBLOB NOT NULL,
            conteudo_cifrado LONGBLOB NOT NULL,
            criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_usuario_fornecedor) REFERENCES Usuario_Fornecedor(id_usuario),
            FOREIGN KEY (id_avaliacao) REFERENCES Fornecedor_Avaliacao(id_avaliacao) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """
    )


def armazenar_anexo_cofre(id_usuario_fornecedor, id_avaliacao, codigo_resposta, nome_arquivo, mime_tipo, conteudo_bytes):
    """Salva o anexo no cofre com criptografia híbrida."""
    conn = get_db_connection()
    if not conn:
        raise RuntimeError("Não foi possível conectar ao banco de dados.")

    cursor = conn.cursor()
    try:
        garantir_tabela_cofre(cursor)
        nonce, chave_cifrada, conteudo_cifrado, hash_sha = _criptografar_bytes(conteudo_bytes)
        cursor.execute(
            """
            INSERT INTO Cofre_Anexo_Fornecedor
                (id_usuario_fornecedor, id_avaliacao, codigo_resposta, nome_arquivo, mime_tipo, hash_sha256, nonce_bin, chave_cifrada, conteudo_cifrado)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                id_usuario_fornecedor,
                id_avaliacao,
                codigo_resposta,
                nome_arquivo,
                mime_tipo or 'application/octet-stream',
                hash_sha,
                nonce,
                chave_cifrada,
                conteudo_cifrado,
            ),
        )
        conn.commit()
        return cursor.lastrowid, hash_sha
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def obter_anexo_cofre_por_id(id_anexo):
    """Busca os dados criptografados de um anexo armazenado no cofre."""
    conn = get_db_connection()
    if not conn:
        return None

    cursor = conn.cursor(dictionary=True)
    try:
        garantir_tabela_cofre(cursor)
        conn.commit()
        cursor.execute(
            """
            SELECT id_anexo, id_usuario_fornecedor, id_avaliacao, codigo_resposta, nome_arquivo, mime_tipo,
                   hash_sha256, nonce_bin, chave_cifrada, conteudo_cifrado, criado_em
            FROM Cofre_Anexo_Fornecedor
            WHERE id_anexo = %s
            LIMIT 1
            """,
            (id_anexo,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

