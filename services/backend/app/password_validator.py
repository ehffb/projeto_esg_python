import re


def validar_senha_forte(senha):
    """
    Valida uma senha conforme os requisitos:
    - Mínimo 12 caracteres
    - Pelo menos 1 letra maiúscula
    - Pelo menos 1 número
    - Pelo menos 1 símbolo (!@#$%^&*)
    
    Retorna: (bool, lista_de_erros)
    """
    erros = []
    
    if not senha:
        return False, ["A senha é obrigatória."]
    
    if len(senha) < 12:
        erros.append(f"❌ Mínimo 12 caracteres (atual: {len(senha)})")
    
    if not re.search(r'[A-Z]', senha):
        erros.append("❌ Pelo menos 1 letra maiúscula (A-Z)")
    
    if not re.search(r'[0-9]', senha):
        erros.append("❌ Pelo menos 1 número (0-9)")
    
    if not re.search(r'[!@#$%^&*\-_=+\[\]\{\}|;:,.<>?/\\~`]', senha):
        erros.append("❌ Pelo menos 1 símbolo (!@#$%^&* e similares)")
    
    return len(erros) == 0, erros


def gerar_mensagem_requisitos_senha():
    """Gera uma mensagem clara sobre os requisitos de senha."""
    return """
    🔐 **Requisitos de Senha:**
    - Mínimo **12 caracteres**
    - Pelo menos **1 letra maiúscula** (A-Z)
    - Pelo menos **1 número** (0-9)
    - Pelo menos **1 símbolo** (!@#$%^&*-_=+[]{}|;:,.<>?/\\~`)
    """

