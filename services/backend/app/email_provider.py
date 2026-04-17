"""
Detector automático de provedor SMTP baseado no domínio do e-mail.
Suporta: Gmail, Hotmail, Outlook, Yahoo, e outros.
"""


# Mapeamento de domínios para configurações SMTP
PROVIDER_CONFIG = {
    'gmail.com': {
        'server': 'smtp.gmail.com',
        'port': 587,
        'tls': True,
        'help': 'Use "Senha de App" do Gmail (não a senha regular). Veja: https://myaccount.google.com/apppasswords'
    },
    'googlemail.com': {
        'server': 'smtp.gmail.com',
        'port': 587,
        'tls': True,
        'help': 'Use "Senha de App" do Gmail (não a senha regular). Veja: https://myaccount.google.com/apppasswords'
    },
    'hotmail.com': {
        'server': 'smtp.office365.com',
        'port': 587,
        'tls': True,
        'help': 'Use sua senha do Hotmail ou "Senha de App" se 2FA está ativado.'
    },
    'hotmail.com.br': {
        'server': 'smtp.office365.com',
        'port': 587,
        'tls': True,
        'help': 'Use sua senha do Hotmail ou "Senha de App" se 2FA está ativado.'
    },
    'live.com': {
        'server': 'smtp.office365.com',
        'port': 587,
        'tls': True,
        'help': 'Use sua senha do MSN/Live ou "Senha de App" se 2FA está ativado.'
    },
    'outlook.com': {
        'server': 'smtp.office365.com',
        'port': 587,
        'tls': True,
        'help': 'Use sua senha do Outlook ou "Senha de App" se 2FA está ativado.'
    },
    'outlook.com.br': {
        'server': 'smtp.office365.com',
        'port': 587,
        'tls': True,
        'help': 'Use sua senha do Outlook ou "Senha de App" se 2FA está ativado.'
    },
    'office365.com': {
        'server': 'smtp.office365.com',
        'port': 587,
        'tls': True,
        'help': 'Use suas credenciais corporativas do Office 365.'
    },
    'yahoo.com': {
        'server': 'smtp.mail.yahoo.com',
        'port': 587,
        'tls': True,
        'help': 'Use uma senha de app do Yahoo. Veja: https://login.yahoo.com/account/security'
    },
    'yahoo.com.br': {
        'server': 'smtp.mail.yahoo.com',
        'port': 587,
        'tls': True,
        'help': 'Use uma senha de app do Yahoo.'
    },
}


def obter_provedor_smtp(email):
    """
    Detecta o provedor SMTP baseado no domínio do e-mail.
    
    Args:
        email (str): E-mail completo (ex: usuario@gmail.com)
    
    Returns:
        dict: Configuração do provedor {'server', 'port', 'tls', 'help'}
        ou None se domínio não é reconhecido
    """
    if not email or '@' not in email:
        return None
    
    dominio = email.split('@')[1].lower().strip()
    
    # Procura correspondência exata
    if dominio in PROVIDER_CONFIG:
        return PROVIDER_CONFIG[dominio].copy()
    
    # Se não encontrar, retorna configuração genérica
    return {
        'server': f'smtp.{dominio}',
        'port': 587,
        'tls': True,
        'help': f'Configuração genérica para {dominio}. Verifique a documentação do provedor.'
    }


def obter_nome_provedor(email):
    """Retorna o nome amigável do provedor (ex: 'Gmail', 'Hotmail')."""
    if not email or '@' not in email:
        return 'Desconhecido'
    
    dominio = email.split('@')[1].lower().strip()
    
    if 'gmail' in dominio:
        return 'Gmail'
    elif 'hotmail' in dominio or 'live' in dominio:
        return 'Hotmail/Outlook'
    elif 'outlook' in dominio or 'office365' in dominio:
        return 'Outlook/Office365'
    elif 'yahoo' in dominio:
        return 'Yahoo'
    else:
        return dominio


if __name__ == '__main__':
    # Teste
    testes = [
        'usuario@gmail.com',
        'usuario@hotmail.com',
        'usuario@outlook.com',
        'usuario@yahoo.com.br',
        'usuario@empresa.com.br'
    ]
    
    for email in testes:
        config = obter_provedor_smtp(email)
        nome = obter_nome_provedor(email)
        print(f"\n{email}")
        print(f"  Provedor: {nome}")
        print(f"  Servidor: {config['server']}")
        print(f"  Porta: {config['port']}")
        print(f"  Ajuda: {config['help']}")

