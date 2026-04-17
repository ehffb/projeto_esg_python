# 📁 Scripts - Ferramentas Utilitárias

Pasta contendo scripts utilitários para gerenciamento, setup e manutenção da plataforma ESG.

## 📂 Estrutura

```
scripts/
├── manage_users.py          # Gerenciamento de usuários (CLI)
├── setup/                   # Scripts de setup inicial
│   ├── create_schema.py     # Criar schema do banco de dados
│   └── setup_mysql_complete.py
├── database/                # Scripts para manutenção do banco
│   ├── reset_admin.cmd
│   ├── reset_mysql_admin.ps1
│   ├── reset_mysql_nuclear.py
│   ├── reset_mysql_password.py
│   ├── RESET_MYSQL_AUTO.bat
│   ├── RESET_MYSQL_ROOT.ps1
│   └── RESET_MYSQL_ROOT.vbs
└── utils/                   # Utilitários gerais
    ├── test_db_connection.py
    ├── find_mysql_password.py
    ├── restart_mysql.ps1
    └── START_MYSQL80.bat
```

## 🚀 Como Usar

### 1️⃣ Gerenciamento de Usuários
```bash
python scripts/manage_users.py
```

Menu interativo para:
- ✅ Listar todos os usuários (colaboradores e fornecedores)
- ✅ Criar novo usuário colaborador com senha temporária enviada por e-mail
- ✅ Criar novo usuário fornecedor com senha temporária enviada por e-mail
- ✅ Atualizar senha de usuário existente

### 2️⃣ Setup Inicial (First Time Only)
```bash
python scripts/setup/create_schema.py
python scripts/setup/setup_mysql_complete.py
```

Criar schema do banco e configuração inicial do MySQL.

### 3️⃣ Testes e Validação
```bash
python scripts/utils/test_db_connection.py  # Testar conexão com banco
python scripts/utils/find_mysql_password.py # Recuperar senha MySQL
```

### 4️⃣ Manutenção (Reset/Restart)
```bash
# Reset de senhas / ROOT
python scripts/database/reset_mysql_password.py

# Restart do MySQL
powershell -ExecutionPolicy Bypass scripts/utils/restart_mysql.ps1
```

### 5️⃣ Backend API

```bash
uvicorn services.backend.app.api_app:app --reload --port 8000
```

Use quando quiser rodar somente a API.

### Execução completa do projeto

Use `iniciar_plataforma_esg.bat` na raiz do projeto para iniciar backend e frontend.

## ⚠️ Notas de Segurança

- **manage_users.py** é a forma recomendada de gerenciar usuários
- Scripts em `database/` devem ser usados com cuidado em produção
- Sempre faça backup antes de executar scripts de reset
- Interface web principal roda em `frontend-react/` com `npm run dev`

## 📝 Changelog

- **v1.0**: Consolidação de scripts de usuários em manage_users.py
- **v1.0**: Organização de scripts por categoria (setup, database, utils)
