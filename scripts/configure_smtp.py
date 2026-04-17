"""
Script interativo para configurar credenciais SMTP no projeto.
Valida as credenciais e testa a conexão antes de salvar.
"""
import os
import sys
import smtplib
from pathlib import Path


def validar_email(email):
    """Valida formato básico de e-mail."""
    return '@' in email and '.' in email.split('@')[-1]


def testar_conexao_smtp(server, port, username, password):
    """Testa conexão SMTP com as credenciais fornecidas."""
    try:
        print("🔄 Testando conexão SMTP...")
        smtp = smtplib.SMTP(server, port, timeout=10)
        smtp.starttls()
        smtp.login(username, password)
        smtp.quit()
        return True, "✅ Conexão SMTP validada com sucesso!"
    except smtplib.SMTPAuthenticationError:
        return False, "❌ Erro de autenticação. Verifique o e-mail e senha/senha de app."
    except smtplib.SMTPException as e:
        return False, f"❌ Erro SMTP: {str(e)}"
    except Exception as e:
        return False, f"❌ Erro de conexão: {str(e)}"


def configurar_smtp():
    """Guia interativo para configurar SMTP."""
    print("\n" + "="*70)
    print("🔐 CONFIGURADOR SMTP - Portal ESG")
    print("="*70 + "\n")
    
    # Verificar servidor SMTP
    print("📧 Qual provedor você usa?")
    print("  1 - Gmail (padrão)")
    print("  2 - Microsoft 365 / Outlook")
    print("  3 - Outro provedor SMTP\n")
    
    escolha = input("Opção (1-3, padrão: 1): ").strip() or "1"
    
    if escolha == "1":
        server = "smtp.gmail.com"
        port = 587
        provider = "Gmail"
    elif escolha == "2":
        server = "smtp.office365.com"
        port = 587
        provider = "Microsoft 365"
    else:
        server = input("  Servidor SMTP (ex: smtp.seuservidor.com): ").strip()
        port_input = input("  Porta (padrão: 587): ").strip() or "587"
        try:
            port = int(port_input)
        except ValueError:
            print("❌ Porta inválida. Usando 587.")
            port = 587
        provider = "Personalizado"
    
    print(f"\n✅ Provedor selecionado: {provider}")
    print(f"   Servidor: {server}")
    print(f"   Porta: {port}\n")
    
    # Coletar credenciais
    print("📝 Insira suas credenciais:\n")
    
    email = ""
    while not email:
        email = input("E-mail SMTP: ").strip()
        if not validar_email(email):
            print("❌ E-mail inválido. Tente novamente.")
            email = ""
        else:
            print(f"✅ E-mail validado: {email}\n")
    
    if provider == "Gmail":
        print("🔑 Para Gmail, use uma 'Senha de App':")
        print("   1. Acesse: https://myaccount.google.com/")
        print("   2. Vá para Segurança > Senhas de app")
        print("   3. Copie a senha gerada (16 caracteres, sem espaços)")
        print("   4. Cole aqui:\n")
    else:
        print("🔑 Insira sua senha/token de aplicação:\n")
    
    senha = ""
    while not senha:
        senha = input("Senha/Token: ").strip()
        if len(senha) < 8:
            print("⚠️  A senha parece muito curta. Verifique se copiou corretamente.")
            print("    (Senhas de app do Gmail têm ~16 caracteres)\n")
            senha = ""
        else:
            break
    
    print("\n" + "="*70)
    print("🔍 TESTANDO CREDENCIAIS...")
    print("="*70 + "\n")
    
    sucesso, mensagem = testar_conexao_smtp(server, port, email, senha)
    print(mensagem)
    
    if not sucesso:
        print("\n❌ As credenciais não funcionaram.")
        print("   Verifique:")
        print("   • E-mail correto")
        print("   • Senha de app (não senha regular, para Gmail)")
        print("   • Firewall/proxy bloqueando conexão")
        salvar = input("\nDeseja salvar mesmo assim? (s/N): ").strip().lower()
        if salvar != 's':
            print("\n❌ Configuração cancelada.")
            return False
    
    # Salvar no .env
    print("\n" + "="*70)
    print("💾 SALVANDO CREDENCIAIS...")
    print("="*70 + "\n")
    
    env_path = Path(__file__).parent.parent / '.env'
    
    try:
        # Ler .env atual
        env_content = ""
        if env_path.exists():
            with open(env_path, 'r', encoding='utf-8') as f:
                env_content = f.read()
        
        # Atualizar ou adicionar variáveis SMTP
        linhas = env_content.split('\n')
        novo_conteudo = []
        smtp_username_encontrado = False
        smtp_password_encontrado = False
        
        for linha in linhas:
            if linha.startswith('SMTP_USERNAME='):
                novo_conteudo.append(f'SMTP_USERNAME={email}')
                smtp_username_encontrado = True
            elif linha.startswith('SMTP_PASSWORD='):
                novo_conteudo.append(f'SMTP_PASSWORD={senha}')
                smtp_password_encontrado = True
            else:
                novo_conteudo.append(linha)
        
        # Adicionar se não existem
        if not smtp_username_encontrado:
            novo_conteudo.append(f'SMTP_USERNAME={email}')
        if not smtp_password_encontrado:
            novo_conteudo.append(f'SMTP_PASSWORD={senha}')
        
        # Salvar
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(novo_conteudo))
        
        print(f"✅ Credenciais salvas em: {env_path}\n")
        
        # Atualizar config.py também
        config_path = Path(__file__).parent.parent / 'config.py'
        if config_path.exists():
            print("ℹ️  config.py será atualizado automaticamente na próxima execução.")
        
        print("\n" + "="*70)
        print("✅ CONFIGURAÇÃO CONCLUÍDA!")
        print("="*70)
        print("\n🚀 Próximos passos:")
        print("   1. Reinicie backend e frontend (FastAPI + Next.js)")
        print("   2. Teste o fluxo de 'Esqueci minha senha'")
        print("   3. Você deve receber o e-mail com o código de recuperação\n")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao salvar credenciais: {str(e)}")
        return False


def main():
    """Função principal."""
    try:
        sucesso = configurar_smtp()
        sys.exit(0 if sucesso else 1)
    except KeyboardInterrupt:
        print("\n\n❌ Configuração cancelada pelo usuário.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erro inesperado: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()

