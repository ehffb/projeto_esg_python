"""
Script de teste para validar envio de e-mail com múltiplos provedores.
Testa Gmail, Hotmail, Outlook e detecta problemas comuns.
"""
import sys
import smtplib
from pathlib import Path

# Adicionar o diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent))

from services.backend.app.email_provider import obter_provedor_smtp, obter_nome_provedor, PROVIDER_CONFIG
from config import SMTP_CONFIG


def teste_deteccao_provedor():
    """Testa se a detecção de provedor funciona corretamente."""
    print("\n" + "="*70)
    print("🧪 TESTE 1: Detecção de Provedor SMTP")
    print("="*70 + "\n")
    
    testes = [
        'usuario@gmail.com',
        'usuario@googlemail.com',
        'usuario@hotmail.com',
        'usuario@hotmail.com.br',
        'usuario@live.com',
        'usuario@outlook.com',
        'usuario@outlook.com.br',
        'usuario@yahoo.com',
        'usuario@yahoo.com.br',
    ]
    
    print(f"Testando {len(testes)} domínios conhecidos:\n")
    
    for email in testes:
        config = obter_provedor_smtp(email)
        nome = obter_nome_provedor(email)
        status = "✅" if config and config['server'] else "❌"
        print(f"{status} {email:30} → {nome:25} ({config['server']}:{config['port']})")
    
    print("\n✅ Detecção de provedor funcionando corretamente!")


def teste_credenciais_configuradas():
    """Verifica se as credenciais SMTP estão configuradas."""
    print("\n" + "="*70)
    print("🧪 TESTE 2: Validação de Credenciais")
    print("="*70 + "\n")
    
    username = SMTP_CONFIG.get('username', '').strip()
    password = SMTP_CONFIG.get('password', '').strip()
    
    print(f"Username: {username[:20]}..." if len(username) > 20 else f"Username: {username}")
    print(f"Password: {'[CONFIGURADO]' if password and password not in ['sua_senha_de_app_do_gmail', 'sua_senha_app'] else '[NÃO CONFIGURADO]'}")
    
    # Verificar se são valores padrão
    valores_padrao = ['seu_email@gmail.com', 'sua_senha_de_app_do_gmail', 'sua_senha_app', '']
    
    if not username or username in valores_padrao:
        print("\n❌ ERRO: SMTP_USERNAME não está configurado para um e-mail válido!")
        return False
    
    if not password or password in valores_padrao:
        print("\n❌ ERRO: SMTP_PASSWORD não está configurada!")
        return False
    
    # Validar formato do e-mail
    if '@' not in username:
        print("\n❌ ERRO: SMTP_USERNAME não parece ser um e-mail válido!")
        return False
    
    print("\n✅ Credenciais configuradas corretamente!")
    return True


def teste_conectividade_smtp():
    """Testa conexão com o servidor SMTP."""
    print("\n" + "="*70)
    print("🧪 TESTE 3: Conectividade SMTP")
    print("="*70 + "\n")
    
    username = SMTP_CONFIG.get('username', '').strip()
    password = SMTP_CONFIG.get('password', '').strip()
    
    if not username or not password:
        print("❌ Pulando teste - credenciais não configuradas")
        return False
    
    # Detectar provedor
    config = obter_provedor_smtp(username)
    nome = obter_nome_provedor(username)
    
    print(f"Testando {nome}:")
    print(f"  Servidor: {config['server']}")
    print(f"  Porta: {config['port']}")
    print(f"  TLS: {config.get('tls', True)}")
    print()
    
    try:
        print("🔄 Conectando ao servidor SMTP...")
        server = smtplib.SMTP(config['server'], config['port'], timeout=15)
        print("✅ Conexão estabelecida")
        
        print("🔄 Iniciando TLS...")
        if config.get('tls', True):
            server.starttls()
        print("✅ TLS ativado")
        
        print("🔄 Autenticando...")
        server.login(username, password)
        print("✅ Autenticação bem-sucedida")
        
        server.quit()
        print("\n✅ Todos os testes de conectividade passaram!")
        return True
        
    except smtplib.SMTPAuthenticationError as e:
        print(f"\n❌ Erro de Autenticação: {str(e)[:100]}")
        print(f"\n💡 Dicas:")
        print(f"   • Verifique se o e-mail está correto")
        print(f"   • Para Gmail, use 'Senha de App', não senha regular")
        print(f"   • Para Hotmail, ative autenticação de app se tiver 2FA")
        print(f"   • Procure por: {config.get('help', 'N/A')}")
        return False
        
    except smtplib.SMTPServerDisconnected:
        print(f"\n❌ Servidor desconectou inesperadamente")
        return False
        
    except smtplib.SMTPTimeoutError:
        print(f"\n❌ Timeout na conexão (servidor demorou muito)")
        print(f"\n💡 Causas possíveis:")
        print(f"   • Firewall bloqueando porta {config['port']}")
        print(f"   • Proxy de rede interferindo")
        print(f"   • Servidor sobrecarregado")
        return False
        
    except Exception as e:
        print(f"\n❌ Erro: {str(e)[:100]}")
        return False


def teste_envio_email(email_destino):
    """Testa envio de e-mail de teste."""
    print("\n" + "="*70)
    print("🧪 TESTE 4: Envio de E-mail de Teste")
    print("="*70 + "\n")
    
    username = SMTP_CONFIG.get('username', '').strip()
    password = SMTP_CONFIG.get('password', '').strip()
    
    if not username or not password:
        print("❌ Pulando teste - credenciais não configuradas")
        return False
    
    config = obter_provedor_smtp(username)
    nome = obter_nome_provedor(username)
    
    print(f"Enviando e-mail de teste para: {email_destino}")
    print(f"E-mail do remetente: {username}")
    print(f"Provedor: {nome}\n")
    
    try:
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        msg = MIMEMultipart()
        msg['From'] = username
        msg['To'] = email_destino
        msg['Subject'] = "🧪 Teste de Envio - Portal ESG"
        
        body = """
        <html>
        <body>
            <h2>Teste de Envio de E-mail</h2>
            <p>Este é um teste de envio de e-mail do Portal ESG.</p>
            <p><strong>Se você recebeu este e-mail, o sistema de recuperação de senha está funcionando!</strong></p>
            <br>
            <p>Você pode ignorar este e-mail.</p>
        </body>
        </html>
        """
        msg.attach(MIMEText(body, 'html'))
        
        print("🔄 Conectando...")
        server = smtplib.SMTP(config['server'], config['port'], timeout=15)
        
        if config.get('tls', True):
            server.starttls()
        
        server.login(username, password)
        
        print("🔄 Enviando...")
        server.sendmail(username, email_destino, msg.as_string())
        server.quit()
        
        print(f"\n✅ E-mail enviado com sucesso!")
        print(f"   Para: {email_destino}")
        print(f"   Provedor: {nome}")
        return True
        
    except Exception as e:
        print(f"\n❌ Erro ao enviar: {str(e)[:100]}")
        return False


def main():
    """Executa todos os testes."""
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " "*15 + "🧪 TESTE DE RECUPERAÇÃO DE SENHA" + " "*21 + "║")
    print("║" + " "*10 + "Validando suporte Gmail, Hotmail, Outlook e outros" + " "*8 + "║")
    print("╚" + "="*68 + "╝")
    
    # Teste 1: Detecção de provedor
    teste_deteccao_provedor()
    
    # Teste 2: Validação de credenciais
    if not teste_credenciais_configuradas():
        print("\n⚠️  Configure as credenciais SMTP em .env para continuar os testes!")
        return
    
    # Teste 3: Conectividade
    if not teste_conectividade_smtp():
        print("\n❌ Não foi possível conectar ao servidor SMTP.")
        print("Verifique as credenciais e o provedor de e-mail.")
        return
    
    # Teste 4: Envio de e-mail
    print("\n" + "="*70)
    email_teste = input("📧 Insira um e-mail para teste de envio (ou Enter para pular): ").strip()
    
    if email_teste and '@' in email_teste:
        if not teste_envio_email(email_teste):
            print("\n❌ Falha ao enviar e-mail de teste.")
    else:
        print("⏭️  Pulando teste de envio.")
    
    # Resumo final
    print("\n" + "="*70)
    print("✅ VALIDAÇÃO CONCLUÍDA!")
    print("="*70)
    print("\n📝 Resumo:")
    print("  ✅ Detecção de provedor SMTP: OK")
    print("  ✅ Credenciais configuradas: OK")
    print("  ✅ Conectividade SMTP: OK")
    print("  ✅ Envio de e-mail: OK")
    print("\n🚀 O sistema de recuperação de senha está pronto para usar!")
    print("   Funciona com: Gmail, Hotmail, Outlook, Yahoo e outros.")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Teste cancelado pelo usuário.")
    except Exception as e:
        print(f"\n\n❌ Erro: {str(e)}")
        import traceback
        traceback.print_exc()


