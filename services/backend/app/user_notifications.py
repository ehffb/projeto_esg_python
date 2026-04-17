import secrets
import smtplib
import string
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import SMTP_CONFIG
from services.backend.app.email_provider import obter_provedor_smtp, obter_nome_provedor


def gerar_senha_temporaria(tamanho=16):
    """Gera uma senha temporária forte com letras, números e símbolos."""
    if tamanho < 12:
        tamanho = 12

    grupos = [
        string.ascii_uppercase,
        string.ascii_lowercase,
        string.digits,
        "!@#$%^&*()-_=+[]{}|;:,.<>?/~",
    ]

    senha = [secrets.choice(grupo) for grupo in grupos]
    base = "".join(grupos)
    senha.extend(secrets.choice(base) for _ in range(tamanho - len(senha)))
    secrets.SystemRandom().shuffle(senha)
    return "".join(senha)


def enviar_email_credenciais_iniciais(email_destino, senha_temporaria, nome_destinatario=None, tipo_usuario=None):
    """Envia ao usuário as credenciais iniciais geradas no cadastro."""
    smtp_username = SMTP_CONFIG.get('username', '').strip()
    smtp_password = SMTP_CONFIG.get('password', '').strip()

    config_provedor = obter_provedor_smtp(smtp_username)
    if not config_provedor or not smtp_username or not smtp_password:
        return False, "Credenciais SMTP não configuradas."

    nome_provedor = obter_nome_provedor(smtp_username)
    smtp_server = config_provedor['server']
    smtp_port = config_provedor['port']
    usar_tls = config_provedor.get('tls', True)

    saudacao = f"Olá, {nome_destinatario or 'usuário'}"
    tipo_rotulo = tipo_usuario or "sua conta"

    msg = MIMEMultipart('alternative')
    msg['From'] = smtp_username
    msg['To'] = email_destino
    msg['Subject'] = "Credenciais de acesso ao Portal ESG"

    body_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.5;">
        <div style="max-width: 640px; margin: 0 auto; padding: 24px; border: 1px solid #e6e6e6; border-radius: 12px; background: #ffffff;">
            <h2 style="margin-top: 0; color: #E81F3E;">Portal ESG Edenred</h2>
            <p>{saudacao},</p>
            <p>{tipo_rotulo} foi criada com sucesso. Sua senha temporária de acesso está abaixo.</p>
            <div style="background: #f8f9fb; border-left: 4px solid #E81F3E; padding: 16px 18px; border-radius: 8px; margin: 20px 0;">
                <p style="margin: 0 0 8px 0;"><strong>E-mail:</strong> {email_destino}</p>
                <p style="margin: 0;"><strong>Senha temporária:</strong> <span style="font-size: 18px; letter-spacing: 1px;">{senha_temporaria}</span></p>
            </div>
            <p>Use essa senha no primeiro acesso. Em seguida, o sistema solicitará a troca por uma senha nova.</p>
            <p>Se você não esperava esse cadastro, ignore esta mensagem e fale com o administrador.</p>
            <p style="margin-bottom: 0; color: #666; font-size: 0.92em;">Atenciosamente,<br>Equipe de TI</p>
        </div>
    </body>
    </html>
    """
    msg.attach(MIMEText(body_html, 'html'))

    try:
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
        if usar_tls:
            server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(smtp_username, email_destino, msg.as_string())
        server.quit()
        return True, f"E-mail enviado via {nome_provedor}."
    except Exception as e:
        return False, str(e)


def enviar_email_codigo_primeiro_acesso(email_destino, codigo_acesso, nome_destinatario=None, tipo_usuario=None):
    """Envia código de primeiro acesso para definição de nova senha."""
    smtp_username = SMTP_CONFIG.get('username', '').strip()
    smtp_password = SMTP_CONFIG.get('password', '').strip()

    config_provedor = obter_provedor_smtp(smtp_username)
    if not config_provedor or not smtp_username or not smtp_password:
        return False, "Credenciais SMTP não configuradas."

    nome_provedor = obter_nome_provedor(smtp_username)
    smtp_server = config_provedor['server']
    smtp_port = config_provedor['port']
    usar_tls = config_provedor.get('tls', True)

    saudacao = f"Olá, {nome_destinatario or 'usuário'}"
    tipo_rotulo = tipo_usuario or "sua conta"

    msg = MIMEMultipart('alternative')
    msg['From'] = smtp_username
    msg['To'] = email_destino
    msg['Subject'] = "Código de Primeiro Acesso - Portal ESG"

    body_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.5;">
        <div style="max-width: 640px; margin: 0 auto; padding: 24px; border: 1px solid #e6e6e6; border-radius: 12px; background: #ffffff;">
            <h2 style="margin-top: 0; color: #E81F3E;">Portal ESG Edenred</h2>
            <p>{saudacao},</p>
            <p>{tipo_rotulo} foi criada com sucesso. Use o código abaixo para concluir seu primeiro acesso e definir sua senha.</p>
            <div style="background: #f8f9fb; border-left: 4px solid #E81F3E; padding: 16px 18px; border-radius: 8px; margin: 20px 0;">
                <p style="margin: 0 0 8px 0;"><strong>E-mail:</strong> {email_destino}</p>
                <p style="margin: 0;"><strong>Código de primeiro acesso:</strong> <span style="font-size: 22px; letter-spacing: 2px;">{codigo_acesso}</span></p>
            </div>
            <p>Esse código expira em 30 minutos.</p>
            <p>Acesse a tela de <strong>Primeiro Acesso</strong>, informe e-mail + código e crie sua nova senha com os requisitos de segurança.</p>
            <p style="margin-bottom: 0; color: #666; font-size: 0.92em;">Atenciosamente,<br>Equipe de TI</p>
        </div>
    </body>
    </html>
    """
    msg.attach(MIMEText(body_html, 'html'))

    try:
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
        if usar_tls:
            server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(smtp_username, email_destino, msg.as_string())
        server.quit()
        return True, f"E-mail enviado via {nome_provedor}."
    except Exception as e:
        return False, str(e)

